"""Entidade de domínio VisitSession encapsulada com transições funcionais e migração."""

from copy import deepcopy

from .base import Exhibit, RoomSpec
from .catalog import ERA_THEMES, ROOM_ORDER, ROOMS
from .exhibits import EniacExhibit, ExhibitRegistry, LoomExhibit, create_default_registry


def _is_unlocked(stamps: list[int], room_number: int) -> bool:
    return all(i in stamps for i in range(1, room_number))


def migrate_visit_data(raw_data: dict, registry: ExhibitRegistry) -> dict:
    """Migra saves de versões anteriores de forma pura (retorna uma nova cópia válida)."""
    data = deepcopy(raw_data)
    initial = lambda kind: registry.for_kind(kind).initial_state()

    if len(data["states"]) == 6:
        old_ballot = data["states"][5]
        had_ballot = "votes" in old_ballot
        ballot = initial(5)
        if had_ballot:
            ballot["votes"] = ["99", "98"][: len(old_ballot["votes"])]
        data["states"][4:] = [ballot, initial(6), initial(7)]
        for key in ("finished", "stamps"):
            old = data[key]
            data[key] = sorted(
                [i for i in old if i < 5]
                + ([5] if had_ballot and 6 in old else [])
                + ([6] if 5 in old else [])
            )
        if data["room"] >= 5:
            data.update(room=5, page="map", focus="room/4", hint="")

    if len(data["states"]) == 7:
        if "turns" not in data["states"][5]:
            data["states"][5] = initial(6)
        old_states = data["states"]
        data["states"] = [old_states[k - 1] if k <= 7 else initial(k) for k in ROOM_ORDER]
        for key in ("finished", "stamps"):
            data[key] = sorted(ROOM_ORDER.index(i) + 1 for i in data[key] if i in range(1, 8))
        data["room"] = ROOM_ORDER.index(data["room"]) + 1
        if data["page"] == "map":
            data["focus"] = f"room/{data['room'] - 1}"

    if len(data["states"]) == 9 and "votes" in data["states"][6] and "turns" in data["states"][7]:
        data["states"][6], data["states"][7] = data["states"][7], data["states"][6]
        swap = {7: 8, 8: 7}
        for key in ("finished", "stamps"):
            data[key] = sorted(swap.get(i, i) for i in data[key])
        data["room"] = swap.get(data["room"], data["room"])
        if data["page"] == "map":
            data["focus"] = f"room/{data['room'] - 1}"

    if len(data["states"]) == 9 and "mem" not in data["states"][4]:
        data["states"][4] = initial(9)
        if 5 in data["finished"] and 5 not in data["stamps"]:
            data["finished"].remove(5)

    if len(data["states"]) == 9:
        data["states"].append(initial(10))

    if len(data["states"]) == 10 and "queue" not in data["states"][9]:
        data["states"][9] = initial(10)
        if 10 in data["finished"] and 10 not in data["stamps"]:
            data["finished"].remove(10)

    if data["page"] == "guide" and "guide_from" not in data:
        data.update(page="intro", hint="")

    if (
        data["page"] == "passport"
        or (data["page"] == "complete" and len(data["stamps"]) < len(ROOMS))
        or not _is_unlocked(data["stamps"], data["room"])
    ):
        next_room = next((i for i in range(1, len(ROOMS) + 1) if i not in data["stamps"]), len(ROOMS))
        data.update(page="map", room=next_room, hint="", focus=f"room/{next_room - 1}")

    if data["page"] == "settings" and data.get("source") not in ("home", "map", "intro", "learn", "complete"):
        data["source"] = "map"

    data.pop("notes", None)
    data.setdefault("mistake", False)
    return data


class VisitSession:
    """Entidade encapsulada que controla navegação, progresso e oficinas da visita."""

    def __init__(self, data: dict, registry: ExhibitRegistry | None = None):
        self._registry = registry or create_default_registry()
        self._data = deepcopy(data)

    @classmethod
    def create(cls, legacy: dict | None = None, registry: ExhibitRegistry | None = None) -> "VisitSession":
        reg = registry or create_default_registry()
        legacy = legacy or {}
        loom: LoomExhibit = reg.for_kind(1)  # type: ignore[assignment]
        eniac: EniacExhibit = reg.for_kind(2)  # type: ignore[assignment]
        loom_state = loom.normalize_state(legacy.get("loom"))
        eniac_state = eniac.normalize_state(legacy.get("eniac"))
        legacy_stamps = legacy.get("stamps", [])

        completed_flags = (loom.is_complete(loom_state), eniac.is_complete(eniac_state))
        stamps = [
            index
            for index, done in enumerate(completed_flags, 1)
            if done or (isinstance(legacy_stamps, list) and index in legacy_stamps)
        ]
        finished = [index for index, done in enumerate(completed_flags, 1) if done]

        states = [loom_state, eniac_state] + [
            reg.initial_state_for_room(room_num) for room_num in range(3, len(ROOMS) + 1)
        ]
        data = {
            "page": "home",
            "room": 1,
            "states": states,
            "stamps": stamps,
            "finished": finished,
            "large": legacy.get("large_text") is True,
            "contrast": False,
            "quiet": False,
            "hint": "",
            "mistake": False,
            "focus": "map",
            "source": "home",
        }
        return cls(data, reg)

    @classmethod
    def from_dict(cls, raw_data: dict, registry: ExhibitRegistry | None = None) -> "VisitSession":
        reg = registry or create_default_registry()
        return cls(migrate_visit_data(raw_data, reg), reg)

    def to_dict(self) -> dict:
        """Exporta uma cópia defensiva do estado serializável."""
        return deepcopy(self._data)

    # --- Propriedades encapsuladas (somente leitura) ---

    @property
    def page(self) -> str:
        return self._data["page"]

    @property
    def room(self) -> int:
        return self._data["room"]

    @property
    def stamps(self) -> tuple[int, ...]:
        return tuple(self._data["stamps"])

    @property
    def finished(self) -> tuple[int, ...]:
        return tuple(self._data["finished"])

    @property
    def large(self) -> bool:
        return bool(self._data["large"])

    @property
    def contrast(self) -> bool:
        return bool(self._data["contrast"])

    @property
    def quiet(self) -> bool:
        return bool(self._data["quiet"])

    @property
    def hint(self) -> str:
        return self._data.get("hint", "")

    @property
    def focus(self) -> str:
        return self._data.get("focus", "")

    @property
    def mistake(self) -> bool:
        return bool(self._data.get("mistake", False))

    @property
    def guide_from(self) -> str:
        return self._data.get("guide_from", "intro")

    @property
    def current_room_spec(self) -> RoomSpec:
        return ROOMS[self.room - 1]

    @property
    def current_exhibit(self) -> Exhibit:
        return self._registry.for_room(self.room)

    @property
    def era(self) -> str:
        first_open = next(
            (i for i in range(1, len(ROOMS) + 1) if i not in self._data["stamps"]),
            len(ROOMS),
        )
        return ERA_THEMES[first_open - 1]

    def room_state(self, room_number: int | None = None) -> dict:
        idx = (room_number or self.room) - 1
        return deepcopy(self._data["states"][idx])

    def is_unlocked(self, room_number: int) -> bool:
        return _is_unlocked(self._data["stamps"], room_number)

    def client_preferences(self) -> dict:
        return {
            "page": self.page,
            "focus": self.focus,
            "large": self.large,
            "contrast": self.contrast,
            "quiet": self.quiet,
            "era": self.era,
        }

    # --- Transição de estado funcional (retorna nova instância de VisitSession) ---

    def apply(self, command: str) -> "VisitSession":
        """Aplica um comando sem mutar a instância atual, retornando o novo VisitSession."""
        data = deepcopy(self._data)
        page = data["page"]
        room = data["room"]
        key, _, arg = command.partition("/")
        idx = int(arg) if arg.isascii() and arg.isdigit() and len(arg) < 3 else -1

        data["focus"] = ""
        data["mistake"] = False

        if key == "talk" and page in ("game", "intro"):
            data.update(page="guide", guide_from=page, hint="")
        elif key == "resume" and page == "guide":
            data.update(page=data["guide_from"], hint="", focus="talk")
        elif key == "map":
            data.update(page="map", hint="", focus=f"room/{room - 1}")
        elif key == "complete" and len(data["stamps"]) == len(ROOMS):
            data.update(page="complete", hint="", focus="map")
        elif key == "settings" and page in ("home", "map", "intro", "learn", "complete"):
            data.update(page="settings", source=page, hint="")
        elif key == "reset" and page in ("settings", "complete"):
            data.update(page="reset", reset_from=page, focus="cancel", hint="")
        elif key == "cancel" and page == "reset":
            back = data.get("reset_from", "settings")
            if back == "complete" and len(data["stamps"]) < len(ROOMS):
                back = "map"
            data.update(page=back, focus="reset")
        elif key == "erase" and page == "reset":
            fresh = VisitSession.create(registry=self._registry).to_dict()
            fresh["hint"] = "Visita reiniciada."
            return VisitSession(fresh, self._registry)
        elif key == "return" and page == "settings":
            data.update(page=data["source"], hint="")
        elif page == "settings" and key in ("large", "contrast", "quiet"):
            data[key] = not data[key]
            data["focus"] = key
        elif page == "map" and key == "room" and 0 <= idx < len(ROOMS):
            if _is_unlocked(data["stamps"], idx + 1):
                data.update(room=idx + 1, page="intro", hint="")
            else:
                data.update(hint="Para abrir esta porta, carimbe as salas anteriores.", focus=command)
        elif page == "intro" and key == "start":
            data["page"] = "result" if room in data["finished"] else "game"
        elif page == "intro" and key == "replay" and room in data["stamps"]:
            data["states"][room - 1] = self._registry.initial_state_for_room(room)
            if room in data["finished"]:
                data["finished"].remove(room)
            data.update(page="game", hint="")
        elif page == "result" and key == "learn":
            data.update(page="learn", hint="")
        elif page == "learn" and key == "stamp":
            newly_stamped = room not in data["stamps"]
            if newly_stamped:
                data["stamps"].append(room)
            if newly_stamped and len(data["stamps"]) == len(ROOMS):
                data.update(page="complete", focus="map", hint="")
            else:
                focus_idx = min(room, len(ROOMS) - 1) if newly_stamped else room - 1
                data.update(page="map", focus=f"room/{focus_idx}", hint="")
        elif page == "game" and key == "pick":
            exhibit = self._registry.for_room(room)
            room_state = data["states"][room - 1]
            valid_choices = exhibit.choices(room_state)
            if not 0 <= idx < len(valid_choices):
                return VisitSession(data, self._registry)

            outcome = exhibit.apply_move(room_state, idx)
            data["states"][room - 1] = outcome.state
            data["mistake"] = outcome.is_mistake

            next_choices = exhibit.choices(outcome.state)
            if outcome.next_focus is not None:
                next_focus_idx = outcome.next_focus
            else:
                next_focus_idx = 0 if outcome.completed else min(idx, max(0, len(next_choices) - 1))

            data.update(hint=outcome.message, focus=f"pick/{next_focus_idx}")
            if outcome.completed:
                if room not in data["finished"]:
                    data["finished"].append(room)
                data.update(page="result", focus="learn", hint="")

        return VisitSession(data, self._registry)
