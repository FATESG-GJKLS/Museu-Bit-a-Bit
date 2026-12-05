"""Testes unitários das 10 oficinas polimórficas (game/domain/exhibits.py).

Sugestões do que testar aqui:
- Regras de cada subclasse de Exhibit (LoomExhibit, EniacExhibit, ShrinkExhibit,
  ZezinhoExhibit, PatinhoFeioExhibit, MicroExhibit, NetworkExhibit, UrnaExhibit,
  SmartphoneExhibit, RobotExhibit): jogadas válidas, jogadas erradas (is_mistake=True)
  e conclusão (completed=True).
- Imutabilidade / pureza: garantir que apply_move(state, idx) não altera o dicionário
  `state` original passado como entrada.
- Funções puras auxiliares: binary_value, network_ports, network_trace, network_is_complete.
- ExhibitRegistry e create_default_registry().
"""

import unittest

from game.domain.exhibits import create_default_registry


class ExhibitsTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = create_default_registry()

    # TODO: adicione seus métodos test_* aqui.


if __name__ == "__main__":
    unittest.main()
