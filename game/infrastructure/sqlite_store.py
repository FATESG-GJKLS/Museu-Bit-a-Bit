"""Repositórios abstratos e implementação SQLite para visitas e Analytics."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from contextlib import closing
import csv
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import re
import sqlite3

from ..domain.catalog import ROOM_SUBTHEMES, ROOMS, THEME_AXIS

ALLOWED_EVENT_TYPES: frozenset[str] = frozenset({
    "session_start",
    "navigation",
    "room_enter",
    "room_locked",
    "challenge_start",
    "challenge_replay",
    "challenge_attempt",
    "challenge_complete",
    "content_open",
    "stamp_earned",
    "passport_complete",
    "setting_toggle",
    "visit_reset",
    "voice_toggle",
    "certificate_print",
    "client_event",
})

ALLOWED_SCREENS: frozenset[str] = frozenset({
    "home",
    "map",
    "intro",
    "game",
    "result",
    "learn",
    "guide",
    "settings",
    "reset",
    "complete",
})

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS visits (
    token TEXT PRIMARY KEY,
    state TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    user_agent TEXT NOT NULL DEFAULT '',
    device_type TEXT NOT NULL DEFAULT 'desktop'
);

CREATE TABLE IF NOT EXISTS interactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    event_type TEXT NOT NULL,
    screen TEXT NOT NULL,
    previous_screen TEXT,
    room_id INTEGER,
    period TEXT,
    theme_axis TEXT NOT NULL DEFAULT 'Hardware',
    subtheme TEXT,
    action_command TEXT NOT NULL,
    success INTEGER,
    stamps_count INTEGER NOT NULL DEFAULT 0,
    metadata TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY (session_id) REFERENCES sessions(session_id)
);

CREATE INDEX IF NOT EXISTS idx_interactions_session
    ON interactions(session_id);
CREATE INDEX IF NOT EXISTS idx_interactions_occurred_at
    ON interactions(occurred_at);
CREATE INDEX IF NOT EXISTS idx_interactions_event_type
    ON interactions(event_type);
CREATE INDEX IF NOT EXISTS idx_interactions_room_id
    ON interactions(room_id);
CREATE INDEX IF NOT EXISTS idx_interactions_theme_axis
    ON interactions(theme_axis);
"""


def utc_now() -> str:
    """Retorna o timestamp UTC atual em ISO-8601 com milissegundos."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def detect_device(user_agent: str) -> str:
    """Classifica o dispositivo a partir do User-Agent (função pura)."""
    ua = (user_agent or "").lower()
    if re.search(r"ipad|tablet|playbook|silk|(android(?!.*mobi))", ua):
        return "tablet"
    if re.search(r"mobi|iphone|ipod|android|blackberry|iemobile|opera mini", ua):
        return "mobile"
    return "desktop"


def room_context(room_id: int | None) -> tuple[str | None, str, str | None]:
    """Resolve período, eixo temático ('Hardware') e subtema da sala (função pura)."""
    if isinstance(room_id, int) and 1 <= room_id <= len(ROOMS):
        return ROOMS[room_id - 1].era, THEME_AXIS, ROOM_SUBTHEMES[room_id - 1]
    return None, THEME_AXIS, None


def sanitize_csv_cell(value: object) -> object:
    """Neutraliza valores textuais que iniciam com caracteres de fórmula em planilhas."""
    if not isinstance(value, str) or not value:
        return value
    stripped = value.lstrip(" ")
    if stripped and stripped[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


class LegacyStorage:
    """Localização do diretório de dados e leitura de visitas herdadas (visita.json)."""

    def __init__(self, directory: str | Path | None = None):
        self._directory = Path(
            directory
            or os.environ.get("MUSEU_BIT_A_BIT_DATA")
            or Path.home() / ".museu_bit_a_bit"
        )
        self._legacy_path = self._directory / "visita.json"

    @property
    def directory(self) -> Path:
        return self._directory

    @property
    def database_path(self) -> Path:
        return self._directory / "museu.sqlite3"

    def load_legacy_visit(self) -> dict:
        try:
            data = json.loads(self._legacy_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}


class VisitRepository(ABC):
    """Contrato abstrato de persistência de visitas."""

    @abstractmethod
    def load_visit(self, token: str) -> dict | None:
        """Carrega o estado serializado de uma visita pelo token."""

    @abstractmethod
    def has_any_visit(self) -> bool:
        """Indica se já existe alguma visita persistida."""

    @abstractmethod
    def save_visit_with_events(
        self,
        token: str,
        visit_data: dict,
        events: list[dict],
        user_agent: str = "",
    ) -> list[dict]:
        """Persiste visita e eventos analíticos atomicamente."""

    def execute_visit_transaction(
        self,
        token: str,
        transform: Callable[[dict | None, bool], tuple[str, dict, list[dict], list[dict]]],
        user_agent: str = "",
    ) -> tuple[str, list[dict]]:
        """Executa leitura, transformação e gravação de uma visita de forma atômica."""
        stored = self.load_visit(token) if token else None
        has_any = True if stored is not None else self.has_any_visit()
        next_token, visit_data, old_events, new_events = transform(stored, has_any)
        saved_events: list[dict] = []
        if old_events and token and token != next_token:
            saved_events.extend(self.save_visit_with_events(token, visit_data, old_events, user_agent=user_agent))
        saved_events.extend(self.save_visit_with_events(next_token, visit_data, new_events, user_agent=user_agent))
        return next_token, saved_events


class AnalyticsRepository(ABC):
    """Contrato abstrato de gravação e consulta de interações analíticas."""

    @abstractmethod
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
        """Grava uma interação avulsa e retorna o registro salvo."""

    @abstractmethod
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
        """Consulta interações filtradas para análise."""

    @abstractmethod
    def list_sessions(self, *, limit: int = 100) -> list[dict]:
        """Lista sessões registradas com dispositivo, atividade e progresso."""

    @abstractmethod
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
        """Exporta interações em formato CSV para ferramentas de BI e Analytics."""

    @abstractmethod
    def summary(self) -> dict:
        """Retorna métricas analíticas agregadas."""

    @abstractmethod
    def check_health(self) -> dict:
        """Verifica conectividade com o banco SQLite e estatísticas básicas."""


class SQLiteMuseumStore(VisitRepository, AnalyticsRepository):
    """Implementação SQLite encapsulada para visitas, sessões e interações."""

    def __init__(self, database_path: Path):
        self._database = Path(database_path)
        self._database.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @property
    def database_path(self) -> Path:
        return self._database

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._database, timeout=10)

    def _init_schema(self) -> None:
        with closing(self._connect()) as conn:
            with conn:
                conn.executescript(SCHEMA_SQL)
                cols = {row[1] for row in conn.execute("PRAGMA table_info(interactions)").fetchall()}
                if "subtheme" not in cols:
                    conn.execute("ALTER TABLE interactions ADD COLUMN subtheme TEXT")
                    # Migra registros antigos que armazenavam o subtema na coluna theme_axis.
                    conn.execute(
                        """
                        UPDATE interactions
                        SET subtheme = theme_axis, theme_axis = ?
                        WHERE theme_axis IS NOT NULL AND theme_axis != ?
                        """,
                        (THEME_AXIS, THEME_AXIS),
                    )
                    conn.execute(
                        "UPDATE interactions SET theme_axis = ? WHERE theme_axis IS NULL",
                        (THEME_AXIS,),
                    )
                conn.execute("CREATE INDEX IF NOT EXISTS idx_interactions_subtheme ON interactions(subtheme)")

    def _touch_session(
        self,
        conn: sqlite3.Connection,
        session_id: str,
        user_agent: str,
        timestamp: str,
    ) -> None:
        ua = (user_agent or "")[:240]
        device = detect_device(ua)
        conn.execute(
            """
            INSERT INTO sessions (session_id, created_at, last_seen_at, user_agent, device_type)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(session_id) DO UPDATE SET
                last_seen_at = excluded.last_seen_at,
                user_agent = CASE WHEN excluded.user_agent != '' THEN excluded.user_agent ELSE sessions.user_agent END,
                device_type = CASE WHEN excluded.user_agent != '' THEN excluded.device_type ELSE sessions.device_type END
            """,
            (session_id, timestamp, timestamp, ua, device),
        )

    def _insert_row(self, conn: sqlite3.Connection, session_id: str, event: dict, timestamp: str) -> dict:
        room_id = event.get("room_id")
        period, theme_axis, subtheme = room_context(room_id)
        metadata = event.get("metadata") or {}
        success = event.get("success")
        stamps_count = int(event.get("stamps_count", 0))
        cursor = conn.execute(
            """
            INSERT INTO interactions (
                session_id, occurred_at, event_type, screen, previous_screen,
                room_id, period, theme_axis, subtheme, action_command, success,
                stamps_count, metadata
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                timestamp,
                event["event_type"],
                event["screen"],
                event.get("previous_screen"),
                room_id,
                period,
                theme_axis,
                subtheme,
                event["action_command"],
                None if success is None else int(bool(success)),
                stamps_count,
                json.dumps(metadata, ensure_ascii=False),
            ),
        )
        return {
            "id": cursor.lastrowid,
            "session_id": session_id,
            "occurred_at": timestamp,
            "event_type": event["event_type"],
            "screen": event["screen"],
            "previous_screen": event.get("previous_screen"),
            "room_id": room_id,
            "period": period,
            "theme_axis": theme_axis,
            "subtheme": subtheme,
            "action_command": event["action_command"],
            "success": None if success is None else bool(success),
            "stamps_count": stamps_count,
            "metadata": metadata,
        }

    def load_visit(self, token: str) -> dict | None:
        if not token:
            return None
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT state FROM visits WHERE token = ?", (token,)).fetchone()
            return json.loads(row[0]) if row else None

    def has_any_visit(self) -> bool:
        with closing(self._connect()) as conn:
            return conn.execute("SELECT 1 FROM visits LIMIT 1").fetchone() is not None

    def save_visit_with_events(
        self,
        token: str,
        visit_data: dict,
        events: list[dict],
        user_agent: str = "",
    ) -> list[dict]:
        now = utc_now()
        saved_events: list[dict] = []
        with closing(self._connect()) as conn:
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute(
                    "INSERT OR REPLACE INTO visits VALUES (?, ?)",
                    (token, json.dumps(visit_data)),
                )
                self._touch_session(conn, token, user_agent, now)
                for event in events:
                    saved_events.append(self._insert_row(conn, token, event, now))
        return saved_events

    def execute_visit_transaction(
        self,
        token: str,
        transform: Callable[[dict | None, bool], tuple[str, dict, list[dict], list[dict]]],
        user_agent: str = "",
    ) -> tuple[str, list[dict]]:
        """Executa leitura + transformação + persistência dentro da mesma transação BEGIN IMMEDIATE."""
        now = utc_now()
        saved_events: list[dict] = []
        with closing(self._connect()) as conn:
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                row = (
                    conn.execute("SELECT state FROM visits WHERE token = ?", (token,)).fetchone()
                    if token
                    else None
                )
                stored = json.loads(row[0]) if row else None
                has_any = (
                    True
                    if stored is not None
                    else conn.execute("SELECT 1 FROM visits LIMIT 1").fetchone() is not None
                )
                next_token, visit_data, old_events, new_events = transform(stored, has_any)

                if token and next_token != token:
                    if old_events:
                        self._touch_session(conn, token, user_agent, now)
                        for event in old_events:
                            saved_events.append(self._insert_row(conn, token, event, now))
                    conn.execute("DELETE FROM visits WHERE token = ?", (token,))

                conn.execute(
                    "INSERT OR REPLACE INTO visits VALUES (?, ?)",
                    (next_token, json.dumps(visit_data)),
                )
                self._touch_session(conn, next_token, user_agent, now)
                for event in new_events:
                    saved_events.append(self._insert_row(conn, next_token, event, now))
        return next_token, saved_events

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
        now = utc_now()
        with closing(self._connect()) as conn:
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                self._touch_session(conn, session_id, user_agent, now)
                stored = conn.execute("SELECT state FROM visits WHERE token = ?", (session_id,)).fetchone()
                stamps_count = len(json.loads(stored[0]).get("stamps", [])) if stored else 0
                return self._insert_row(
                    conn,
                    session_id,
                    {
                        "event_type": event_type,
                        "screen": screen,
                        "previous_screen": previous_screen,
                        "room_id": room_id,
                        "action_command": action_command,
                        "success": success,
                        "stamps_count": stamps_count,
                        "metadata": metadata or {},
                    },
                    now,
                )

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
        clauses: list[str] = []
        params: list[object] = []
        if session_id:
            clauses.append("session_id = ?")
            params.append(session_id)
        if event_type:
            clauses.append("event_type = ?")
            params.append(event_type)
        if room_id is not None:
            clauses.append("room_id = ?")
            params.append(room_id)
        if theme_axis:
            clauses.append("theme_axis = ?")
            params.append(theme_axis)
        if subtheme:
            clauses.append("subtheme = ?")
            params.append(subtheme)

        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        safe_limit = max(1, min(int(limit), 5000))
        with closing(self._connect()) as conn:
            rows = conn.execute(
                f"""
                SELECT id, session_id, occurred_at, event_type, screen, previous_screen,
                       room_id, period, theme_axis, subtheme, action_command, success,
                       stamps_count, metadata
                FROM interactions
                {where}
                ORDER BY id DESC
                LIMIT ?
                """,
                (*params, safe_limit),
            ).fetchall()

        return [
            {
                "id": row[0],
                "session_id": row[1],
                "occurred_at": row[2],
                "event_type": row[3],
                "screen": row[4],
                "previous_screen": row[5],
                "room_id": row[6],
                "period": row[7],
                "theme_axis": row[8],
                "subtheme": row[9],
                "action_command": row[10],
                "success": None if row[11] is None else bool(row[11]),
                "stamps_count": row[12],
                "metadata": json.loads(row[13] or "{}"),
            }
            for row in rows
        ]

    def list_sessions(self, *, limit: int = 100) -> list[dict]:
        safe_limit = max(1, min(int(limit), 500))
        with closing(self._connect()) as conn:
            rows = conn.execute(
                """
                SELECT s.session_id,
                       s.created_at,
                       s.last_seen_at,
                       s.device_type,
                       COUNT(i.id) AS total_interactions,
                       COALESCE(MAX(i.stamps_count), 0) AS max_stamps
                FROM sessions s
                LEFT JOIN interactions i ON i.session_id = s.session_id
                GROUP BY s.session_id, s.created_at, s.last_seen_at, s.device_type
                ORDER BY s.last_seen_at DESC
                LIMIT ?
                """,
                (safe_limit,),
            ).fetchall()
        return [
            {
                "session_id": row[0],
                "created_at": row[1],
                "last_seen_at": row[2],
                "device_type": row[3],
                "total_interactions": row[4],
                "stamps_count": row[5],
                "progress_pct": round(100.0 * row[5] / len(ROOMS), 1),
            }
            for row in rows
        ]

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
        items = self.list_interactions(
            session_id=session_id,
            event_type=event_type,
            room_id=room_id,
            theme_axis=theme_axis,
            subtheme=subtheme,
            limit=limit,
        )
        columns = (
            "id",
            "session_id",
            "occurred_at",
            "event_type",
            "screen",
            "previous_screen",
            "room_id",
            "period",
            "theme_axis",
            "subtheme",
            "action_command",
            "success",
            "stamps_count",
            "metadata",
        )
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(columns)
        for item in items:
            writer.writerow(
                [
                    item["id"],
                    sanitize_csv_cell(item["session_id"]),
                    item["occurred_at"],
                    item["event_type"],
                    item["screen"],
                    item["previous_screen"] or "",
                    "" if item["room_id"] is None else item["room_id"],
                    sanitize_csv_cell(item["period"] or ""),
                    sanitize_csv_cell(item["theme_axis"] or ""),
                    sanitize_csv_cell(item["subtheme"] or ""),
                    sanitize_csv_cell(item["action_command"]),
                    "" if item["success"] is None else int(item["success"]),
                    item["stamps_count"],
                    sanitize_csv_cell(json.dumps(item["metadata"], ensure_ascii=False)),
                ]
            )
        return buffer.getvalue()

    def summary(self) -> dict:
        with closing(self._connect()) as conn:
            total_sessions = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
            total_interactions = conn.execute("SELECT COUNT(*) FROM interactions").fetchone()[0]
            by_device = {
                row[0]: row[1]
                for row in conn.execute(
                    "SELECT device_type, COUNT(*) FROM sessions GROUP BY device_type ORDER BY COUNT(*) DESC"
                ).fetchall()
            }
            by_event = {
                row[0]: row[1]
                for row in conn.execute(
                    "SELECT event_type, COUNT(*) FROM interactions GROUP BY event_type ORDER BY COUNT(*) DESC"
                ).fetchall()
            }
            by_axis = [
                {"theme_axis": row[0], "interactions": row[1], "unique_sessions": row[2]}
                for row in conn.execute(
                    """
                    SELECT theme_axis, COUNT(*), COUNT(DISTINCT session_id)
                    FROM interactions
                    WHERE theme_axis IS NOT NULL
                    GROUP BY theme_axis
                    ORDER BY COUNT(*) DESC
                    """
                ).fetchall()
            ]
            by_subtheme = [
                {"subtheme": row[0], "interactions": row[1], "unique_sessions": row[2]}
                for row in conn.execute(
                    """
                    SELECT subtheme, COUNT(*), COUNT(DISTINCT session_id)
                    FROM interactions
                    WHERE subtheme IS NOT NULL
                    GROUP BY subtheme
                    ORDER BY COUNT(*) DESC
                    """
                ).fetchall()
            ]
            by_room = []
            for row in conn.execute(
                """
                SELECT room_id, period, theme_axis, subtheme,
                       SUM(CASE WHEN event_type = 'room_enter' THEN 1 ELSE 0 END),
                       SUM(CASE WHEN event_type = 'challenge_attempt' THEN 1 ELSE 0 END),
                       SUM(CASE WHEN event_type = 'challenge_attempt' AND success = 1 THEN 1 ELSE 0 END),
                       SUM(CASE WHEN event_type = 'challenge_complete' THEN 1 ELSE 0 END),
                       SUM(CASE WHEN event_type = 'stamp_earned' THEN 1 ELSE 0 END)
                FROM interactions
                WHERE room_id IS NOT NULL
                GROUP BY room_id, period, theme_axis, subtheme
                ORDER BY room_id
                """
            ).fetchall():
                rid, period, axis, sub, enters, attempts, hits, completions, stamps = row
                by_room.append(
                    {
                        "room_id": rid,
                        "period": period,
                        "theme_axis": axis,
                        "subtheme": sub,
                        "game": ROOMS[rid - 1].game if 1 <= rid <= len(ROOMS) else "",
                        "enters": enters,
                        "attempts": attempts,
                        "hits": hits,
                        "accuracy_pct": round(100.0 * hits / attempts, 1) if attempts else None,
                        "completions": completions,
                        "stamps": stamps,
                    }
                )
            funnel = conn.execute(
                """
                SELECT
                    COUNT(*),
                    SUM(CASE WHEN max_stamps >= 1 THEN 1 ELSE 0 END),
                    SUM(CASE WHEN max_stamps >= 5 THEN 1 ELSE 0 END),
                    SUM(CASE WHEN max_stamps >= 10 THEN 1 ELSE 0 END)
                FROM (
                    SELECT s.session_id, COALESCE(MAX(i.stamps_count), 0) AS max_stamps
                    FROM sessions s
                    LEFT JOIN interactions i ON i.session_id = s.session_id
                    GROUP BY s.session_id
                )
                """
            ).fetchone()

        return {
            "theme_axis": THEME_AXIS,
            "totals": {"sessions": total_sessions, "interactions": total_interactions},
            "devices": by_device,
            "events_by_type": by_event,
            "by_theme_axis": by_axis,
            "by_subtheme": by_subtheme,
            "by_room": by_room,
            "progress_funnel": {
                "sessions_started": funnel[0] or 0,
                "at_least_1_stamp": funnel[1] or 0,
                "at_least_5_stamps": funnel[2] or 0,
                "completed_all_10": funnel[3] or 0,
            },
        }

    def check_health(self) -> dict:
        with closing(self._connect()) as conn:
            sessions_count = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
            interactions_count = conn.execute("SELECT COUNT(*) FROM interactions").fetchone()[0]
        return {
            "status": "ok",
            "theme_axis": THEME_AXIS,
            "database": "connected",
            "timestamp": utc_now(),
            "sessions": sessions_count,
            "interactions": interactions_count,
        }
