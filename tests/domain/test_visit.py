"""Testes unitários da entidade VisitSession e migrações (game/domain/visit.py).

Sugestões do que testar aqui:
- Criação de nova sessão (VisitSession.create) e propriedades somente leitura.
- Imutabilidade de VisitSession.apply(command): o objeto original não muda.
- Bloqueio e desbloqueio progressivo das salas (is_unlocked, tentativa em porta trancada).
- Transições de telas (home -> map -> intro -> game -> result -> learn -> stamp -> complete).
- Configurações (large, contrast, quiet) e reinício de visita (reset -> erase).
- Migrações de saves antigos em migrate_visit_data (6, 7 e 9 salas -> 10 salas).
"""

import unittest

from game.domain.visit import VisitSession, migrate_visit_data


class VisitSessionTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.session = VisitSession.create()

    # TODO: adicione seus métodos test_* aqui.


if __name__ == "__main__":
    unittest.main()
