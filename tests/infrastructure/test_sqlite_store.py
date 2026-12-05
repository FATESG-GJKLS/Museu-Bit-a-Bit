"""Testes do SQLiteMuseumStore e EventBus (game/infrastructure/sqlite_store.py e event_stream.py).

Sugestões do que testar aqui:
- Funções puras: detect_device (desktop, mobile, tablet) e room_context (Hardware + subtheme).
- SQLiteMuseumStore usando tempfile.TemporaryDirectory() para isolar o banco de teste:
  * save_visit_with_events / load_visit / has_any_visit
  * record_interaction / list_interactions com filtros (session_id, event_type, room_id, subtheme)
  * list_sessions e summary (totais, funil, by_theme_axis, by_subtheme, by_room)
  * export_interactions_csv e check_health
  * migração automática de banco legado sem a coluna `subtheme`
- EventBus: subscribe, publish para múltiplos assinantes e descarte ao sair do contexto.
"""

from pathlib import Path
import tempfile
import unittest

from game.infrastructure.event_stream import EventBus
from game.infrastructure.sqlite_store import SQLiteMuseumStore, detect_device, room_context


class SQLiteStoreTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmpdir.name) / "test_museu.sqlite3"
        self.store = SQLiteMuseumStore(self.db_path)

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    # TODO: adicione seus métodos test_* aqui.


if __name__ == "__main__":
    unittest.main()
