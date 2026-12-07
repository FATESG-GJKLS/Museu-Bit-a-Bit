"""Testes para persistência SQLite e barramento de eventos."""

import csv
import io
from pathlib import Path
import queue
import sqlite3
import tempfile
import unittest

from game.domain.catalog import ROOM_SUBTHEMES, ROOMS, THEME_AXIS
from game.infrastructure.event_stream import EventBus
from game.infrastructure.sqlite_store import SQLiteMuseumStore, detect_device, room_context


class DeviceAndRoomContextTestCase(unittest.TestCase):
    """Testa funções puras de classificação de dispositivo e contexto de sala."""

    def test_detect_device_classifies_common_user_agents(self) -> None:
        """Classifica user agents de desktop, celular e tablet."""
        self.assertEqual(detect_device("Mozilla/5.0 (Windows NT 10.0)"), "desktop")
        self.assertEqual(detect_device("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) Mobile"), "mobile")
        self.assertEqual(detect_device("Mozilla/5.0 (iPad; CPU OS 17_0)"), "tablet")
        self.assertEqual(detect_device("Android 13; Tablet"), "tablet")

    def test_room_context_resolves_known_rooms_and_ignores_invalid_ids(self) -> None:
        """Resolve época e subtema de cada sala e trata identificadores inválidos."""
        for room_id, room in enumerate(ROOMS, 1):
            with self.subTest(room_id=room_id):
                self.assertEqual(
                    room_context(room_id),
                    (room.era, THEME_AXIS, ROOM_SUBTHEMES[room_id - 1]),
                )

        self.assertEqual(room_context(None), (None, THEME_AXIS, None))
        self.assertEqual(room_context(0), (None, THEME_AXIS, None))
        self.assertEqual(room_context(len(ROOMS) + 1), (None, THEME_AXIS, None))


class SQLiteStoreTestCase(unittest.TestCase):
    """Exercita a persistência analítica em um banco SQLite temporário."""

    def setUp(self) -> None:
        """Cria um banco isolado para cada teste."""
        self._tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmpdir.name) / "test_museu.sqlite3"
        self.store = SQLiteMuseumStore(self.db_path)

    def tearDown(self) -> None:
        """Remove o diretório e o banco temporários."""
        self._tmpdir.cleanup()

    def test_save_and_load_visit_with_events(self) -> None:
        """Persiste estado de visita e eventos, incluindo contexto temático."""
        visit = {"page": "map", "stamps": [1]}
        events = [
            {
                "event_type": "room_enter",
                "screen": "intro",
                "previous_screen": "map",
                "room_id": 1,
                "action_command": "room/0",
                "success": True,
                "stamps_count": 1,
                "metadata": {"source": "corridor"},
            }
        ]

        saved = self.store.save_visit_with_events(
            "session-0001", visit, events, user_agent="iPhone Mobile"
        )

        self.assertEqual(self.store.load_visit("session-0001"), visit)
        self.assertIsNone(self.store.load_visit(""))
        self.assertTrue(self.store.has_any_visit())
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["event_type"], "room_enter")
        self.assertEqual(saved[0]["previous_screen"], "map")
        self.assertEqual(saved[0]["metadata"], {"source": "corridor"})
        self.assertEqual(saved[0]["theme_axis"], THEME_AXIS)
        self.assertEqual(saved[0]["subtheme"], ROOM_SUBTHEMES[0])

    def test_record_interaction_queries_filters_and_captures_visit_progress(self) -> None:
        """Grava interações e valida filtros, metadados e progresso da visita."""
        self.store.save_visit_with_events(
            "session-0001", {"stamps": [1, 2]}, [], user_agent="iPad"
        )
        recorded = self.store.record_interaction(
            session_id="session-0001",
            event_type="challenge_attempt",
            screen="game",
            previous_screen="intro",
            room_id=2,
            action_command="pick/3",
            success=False,
            metadata={"choice": "wrong"},
        )
        second = self.store.record_interaction(
            session_id="session-0002",
            event_type="room_enter",
            screen="intro",
            room_id=1,
            action_command="room/0",
            user_agent="Android Mobile",
        )

        self.assertEqual(recorded["stamps_count"], 2)
        self.assertIs(recorded["success"], False)
        self.assertEqual(recorded["metadata"], {"choice": "wrong"})
        filtered = self.store.list_interactions(
            session_id="session-0001",
            event_type="challenge_attempt",
            room_id=2,
            theme_axis=THEME_AXIS,
            subtheme=ROOM_SUBTHEMES[1],
        )
        self.assertEqual([item["id"] for item in filtered], [recorded["id"]])
        self.assertEqual(self.store.list_interactions(limit=0)[0]["id"], second["id"])
        self.assertEqual(
            [item["session_id"] for item in self.store.list_interactions(limit=1)],
            ["session-0002"],
        )

    def test_sessions_summary_csv_and_health_report_persisted_data(self) -> None:
        """Confere sessões, métricas agregadas, CSV e estado de saúde do banco."""
        self.store.save_visit_with_events(
            "session-0001",
            {"stamps": [1]},
            [
                {
                    "event_type": "challenge_attempt",
                    "screen": "game",
                    "room_id": 1,
                    "action_command": "pick/1",
                    "success": True,
                    "stamps_count": 1,
                    "metadata": {"answer": "sim"},
                },
                {
                    "event_type": "stamp_earned",
                    "screen": "learn",
                    "room_id": 1,
                    "action_command": "stamp",
                    "stamps_count": 1,
                },
            ],
            user_agent="iPhone Mobile",
        )

        sessions = self.store.list_sessions()
        self.assertEqual(len(sessions), 1)
        self.assertEqual(sessions[0]["device_type"], "mobile")
        self.assertEqual(sessions[0]["total_interactions"], 2)
        self.assertEqual(sessions[0]["stamps_count"], 1)
        self.assertEqual(sessions[0]["progress_pct"], 10.0)

        summary = self.store.summary()
        self.assertEqual(summary["totals"], {"sessions": 1, "interactions": 2})
        self.assertEqual(summary["devices"], {"mobile": 1})
        self.assertEqual(summary["progress_funnel"]["at_least_1_stamp"], 1)
        self.assertEqual(summary["by_room"][0]["accuracy_pct"], 100.0)
        self.assertEqual(summary["by_room"][0]["stamps"], 1)

        exported = list(
            csv.DictReader(
                io.StringIO(
                    self.store.export_interactions_csv(event_type="challenge_attempt")
                )
            )
        )
        self.assertEqual(len(exported), 1)
        self.assertIn("subtheme", exported[0])
        self.assertEqual(exported[0]["metadata"], '{"answer": "sim"}')

        health = self.store.check_health()
        self.assertEqual(health["status"], "ok")
        self.assertEqual(health["database"], "connected")
        self.assertEqual(health["sessions"], 1)
        self.assertEqual(health["interactions"], 2)

    def test_csv_export_neutralizes_formula_injection(self) -> None:
        """Prefixa apóstrofo em valores CSV iniciados por caracteres de fórmula."""
        self.store.record_interaction(
            session_id="=SUM(A1:A2)",
            event_type="client_event",
            screen="home",
            action_command="+cmd",
        )
        exported = list(csv.DictReader(io.StringIO(self.store.export_interactions_csv())))
        self.assertEqual(exported[0]["session_id"], "'=SUM(A1:A2)")
        self.assertEqual(exported[0]["action_command"], "'+cmd")

    def test_initialization_migrates_legacy_interaction_subtheme_column(self) -> None:
        """Migra dados antigos de subtema para a coluna apropriada."""
        legacy_db_path = Path(self._tmpdir.name) / "legacy.sqlite3"
        connection = sqlite3.connect(legacy_db_path)
        try:
            connection.executescript(
                """
                CREATE TABLE interactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    occurred_at TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    screen TEXT NOT NULL,
                    previous_screen TEXT,
                    room_id INTEGER,
                    period TEXT,
                    theme_axis TEXT NOT NULL DEFAULT 'Hardware',
                    action_command TEXT NOT NULL,
                    success INTEGER,
                    stamps_count INTEGER NOT NULL DEFAULT 0,
                    metadata TEXT NOT NULL DEFAULT '{}'
                );
                INSERT INTO interactions (
                    session_id, occurred_at, event_type, screen, room_id,
                    period, theme_axis, action_command
                ) VALUES (
                    'legacy-0001', '2020-01-01T00:00:00.000Z', 'room_enter',
                    'intro', 1, '1804', 'Cartões perfurados', 'room/0'
                );
                """
            )
        finally:
            connection.close()

        migrated_store = SQLiteMuseumStore(legacy_db_path)
        item = migrated_store.list_interactions()[0]

        self.assertEqual(item["theme_axis"], THEME_AXIS)
        self.assertEqual(item["subtheme"], "Cartões perfurados")


class EventBusTestCase(unittest.TestCase):
    """Verifica broadcast, ciclo de vida e limite de fila do EventBus."""

    def test_publish_broadcasts_and_subscription_is_removed_on_exit(self) -> None:
        """Entrega eventos a todos os assinantes e os remove ao sair do contexto."""
        bus = EventBus()
        with bus.subscribe() as first, bus.subscribe() as second:
            self.assertEqual(bus.subscriber_count, 2)
            event = {"event_type": "room_enter"}
            bus.publish(event)
            self.assertIs(first.get_nowait(), event)
            self.assertIs(second.get_nowait(), event)

        self.assertEqual(bus.subscriber_count, 0)

    def test_full_subscriber_queue_keeps_the_most_recent_event(self) -> None:
        """Descarta o evento mais antigo quando a fila de um assinante está cheia."""
        bus = EventBus(max_buffer=1)
        with bus.subscribe() as subscriber:
            bus.publish({"number": 1})
            bus.publish({"number": 2})

            self.assertEqual(subscriber.qsize(), 1)
            self.assertEqual(subscriber.get_nowait(), {"number": 2})
            with self.assertRaises(queue.Empty):
                subscriber.get_nowait()


if __name__ == "__main__":
    unittest.main()
