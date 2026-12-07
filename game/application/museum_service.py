"""Serviço de aplicação que orquestra visitas, Analytics e stream reativo de eventos."""

from dataclasses import dataclass
import secrets

from ..domain import ExhibitRegistry, HISTORY, ROOMS, VisitSession, create_default_registry
from ..infrastructure import AnalyticsRepository, EventBus, VisitRepository


@dataclass(frozen=True)
class CommandExecution:
    """Resultado imutável da execução de um comando do visitante."""

    token: str
    session: VisitSession
    recorded_events: tuple[dict, ...]


def classify_visit_events(
    command: str,
    before: VisitSession,
    after: VisitSession,
    is_new_session: bool,
) -> list[dict]:
    """Deriva a lista de eventos analíticos a partir da transição de estado (função pura)."""
    prev_page = before.page
    curr_page = after.page
    curr_room = after.room
    stamps_count = len(after.stamps)
    key, _, arg = (command or "").partition("/")
    room_screens = {"intro", "game", "result", "learn", "guide"}
    events: list[dict] = []

    def add(event_type: str, *, room_id: int | None = None, success: bool | None = None, meta: dict | None = None):
        enriched_meta = dict(meta or {})
        enriched_meta["progress_pct"] = round(100.0 * stamps_count / len(ROOMS), 1)
        if room_id is not None and 1 <= room_id <= len(ROOMS):
            enriched_meta.setdefault("subtheme", ROOMS[room_id - 1].subtheme)
        events.append(
            {
                "event_type": event_type,
                "screen": curr_page,
                "previous_screen": prev_page if command else None,
                "room_id": room_id,
                "action_command": command or "init",
                "success": success,
                "stamps_count": stamps_count,
                "metadata": enriched_meta,
            }
        )

    if is_new_session and not command:
        add("session_start", meta={"restored_stamps": stamps_count})
        return events

    if not command:
        return events

    if key == "room":
        target_room = int(arg) + 1 if arg.isdigit() else curr_room
        if curr_page == "intro":
            add("room_enter", room_id=curr_room, success=True, meta={"game": ROOMS[curr_room - 1].game})
        else:
            valid_target = target_room if 1 <= target_room <= len(ROOMS) else None
            add("room_locked", room_id=valid_target, success=False, meta={"hint": after.hint})
    elif key == "start" and prev_page == "intro":
        add("challenge_start", room_id=curr_room, meta={"game": ROOMS[curr_room - 1].game})
    elif key == "replay" and prev_page == "intro":
        add("challenge_replay", room_id=curr_room, meta={"game": ROOMS[curr_room - 1].game})
    elif key == "pick" and prev_page == "game":
        attempt_meta: dict = {"game": ROOMS[curr_room - 1].game, "hint": after.hint}
        if arg.isdigit():
            choice_idx = int(arg)
            before_choices = before.current_exhibit.choices(before.room_state())
            if 0 <= choice_idx < len(before_choices):
                attempt_meta["choice_index"] = choice_idx
                attempt_meta["choice_label"] = before_choices[choice_idx]
        add(
            "challenge_attempt",
            room_id=curr_room,
            success=not after.mistake,
            meta=attempt_meta,
        )
        if curr_page == "result":
            add(
                "challenge_complete",
                room_id=curr_room,
                success=True,
                meta={"game": ROOMS[curr_room - 1].game, "first_completion": curr_room not in before.finished},
            )
    elif key == "learn" and curr_page == "learn":
        add(
            "content_open",
            room_id=curr_room,
            meta={"content": "historical_sheet", "title": ROOMS[curr_room - 1].title},
        )
    elif key == "talk" and curr_page == "guide":
        add(
            "content_open",
            room_id=curr_room,
            meta={"content": "guide_dialog", "title": ROOMS[curr_room - 1].title},
        )
    elif key == "stamp" and prev_page == "learn":
        earned_new = curr_room not in before.stamps and curr_room in after.stamps
        add(
            "stamp_earned",
            room_id=curr_room,
            success=True,
            meta={"new_stamp": earned_new, "game": ROOMS[curr_room - 1].game},
        )
        if len(after.stamps) == len(ROOMS) and len(before.stamps) < len(ROOMS):
            add("passport_complete", success=True, meta={"total_rooms": len(ROOMS)})
    elif prev_page == "settings" and key in ("large", "contrast", "quiet"):
        add("setting_toggle", meta={"setting": key, "enabled": getattr(after, key)})
    elif key == "erase" and prev_page == "reset":
        add("visit_reset", meta={"previous_stamps": len(before.stamps)})
    else:
        add("navigation", room_id=curr_room if curr_page in room_screens else None)

    return events


class MuseumService:
    """Caso de uso central que coordena domínio, repositório, Analytics e stream SSE."""

    def __init__(
        self,
        visits: VisitRepository,
        analytics: AnalyticsRepository,
        event_bus: EventBus,
        registry: ExhibitRegistry | None = None,
        legacy_visit: dict | None = None,
    ):
        self._visits = visits
        self._analytics = analytics
        self._event_bus = event_bus
        self._registry = registry or create_default_registry()
        self._legacy_visit = legacy_visit or {}

    @property
    def event_bus(self) -> EventBus:
        return self._event_bus

    @property
    def registry(self) -> ExhibitRegistry:
        return self._registry

    def handle_command(self, token: str, command: str, user_agent: str = "") -> CommandExecution:
        """Executa um comando da visita atomicamente, persiste estado + eventos e publica no stream."""
        resulting_session: list[VisitSession] = []

        def transform(stored: dict | None, has_any: bool) -> tuple[str, dict, list[dict], list[dict]]:
            is_new_session = stored is None
            if stored is not None:
                active_token = token
                before = VisitSession.from_dict(stored, self._registry)
            else:
                active_token = secrets.token_hex(24)
                legacy = self._legacy_visit if not has_any else {}
                before = VisitSession.create(legacy, self._registry)

            after = before.apply(command) if command else before
            resulting_session.append(after)
            events = classify_visit_events(command, before, after, is_new_session)

            # Ao reiniciar a visita (erase), registra o reset na sessão anterior e inicia
            # uma nova sessão limpa no Analytics (evitando herdar o max_stamps antigo).
            if command == "erase" and before.page == "reset":
                new_token = secrets.token_hex(24)
                start_event = {
                    "event_type": "session_start",
                    "screen": after.page,
                    "previous_screen": None,
                    "room_id": None,
                    "action_command": "init",
                    "success": None,
                    "stamps_count": 0,
                    "metadata": {"restored_stamps": 0, "from_reset": True, "progress_pct": 0.0},
                }
                return new_token, after.to_dict(), events, [start_event]

            return active_token, after.to_dict(), [], events

        final_token, saved_events = self._visits.execute_visit_transaction(
            token,
            transform,
            user_agent=user_agent,
        )
        for saved in saved_events:
            self._event_bus.publish(saved)

        return CommandExecution(
            token=final_token,
            session=resulting_session[-1],
            recorded_events=tuple(saved_events),
        )

    def record_interaction(
        self,
        *,
        session_id: str,
        event_type: str,
        screen: str,
        action_command: str,
        previous_screen: str | None = None,
        room_id: int | None = None,
        success: bool | None = None,
        metadata: dict | None = None,
        user_agent: str = "",
    ) -> dict:
        """Registra uma interação avulsa via API REST e transmite no stream reativo."""
        saved = self._analytics.record_interaction(
            session_id=session_id,
            event_type=event_type,
            screen=screen,
            action_command=action_command,
            previous_screen=previous_screen,
            room_id=room_id,
            success=success,
            metadata=metadata,
            user_agent=user_agent,
        )
        self._event_bus.publish(saved)
        return saved

    def list_interactions(
        self,
        *,
        session_id: str | None = None,
        event_type: str | None = None,
        room_id: int | None = None,
        theme_axis: str | None = None,
        subtheme: str | None = None,
        limit: int = 100,
    ) -> list[dict]:
        return self._analytics.list_interactions(
            session_id=session_id,
            event_type=event_type,
            room_id=room_id,
            theme_axis=theme_axis,
            subtheme=subtheme,
            limit=limit,
        )

    def list_sessions(self, *, limit: int = 100) -> list[dict]:
        return self._analytics.list_sessions(limit=limit)

    def export_interactions_csv(
        self,
        *,
        session_id: str | None = None,
        event_type: str | None = None,
        room_id: int | None = None,
        theme_axis: str | None = None,
        subtheme: str | None = None,
        limit: int = 1000,
    ) -> str:
        return self._analytics.export_interactions_csv(
            session_id=session_id,
            event_type=event_type,
            room_id=room_id,
            theme_axis=theme_axis,
            subtheme=subtheme,
            limit=limit,
        )

    def analytics_summary(self) -> dict:
        return self._analytics.summary()

    def health_check(self) -> dict:
        return self._analytics.check_health()

    def list_rooms(self) -> list[dict]:
        catalog = []
        for spec in ROOMS:
            heading, importance, brazil = HISTORY[spec.number - 1]
            catalog.append(
                {
                    "id": spec.number,
                    "period": spec.era,
                    "theme_axis": spec.theme_axis,
                    "subtheme": spec.subtheme,
                    "title": spec.title,
                    "game": spec.game,
                    "mission": spec.mission,
                    "lesson": spec.lesson,
                    "history_heading": heading,
                    "summary": importance,
                    "brazilian_highlight": brazil,
                    "events": [{"year": y, "description": d} for y, d in spec.events],
                }
            )
        return catalog

    def get_room(self, room_id: int) -> dict | None:
        if 1 <= room_id <= len(ROOMS):
            return self.list_rooms()[room_id - 1]
        return None
