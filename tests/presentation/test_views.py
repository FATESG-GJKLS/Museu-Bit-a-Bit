"""Testes unitários de widgets declarativos e vistas HTML (game/presentation/).

Sugestões do que testar aqui:
- Widgets em game/presentation/widgets.py: escape de HTML em Text/ActionButton,
  ProgressBar (aria-valuenow e porcentagem), PhotoFigure (URL local/Wikimedia e fallback).
- BoardRendererRegistry em game/presentation/boards.py: render_stage e render_result
  para todas as 10 oficinas.
- MuseumView.render(session) em game/presentation/views.py: renderização das páginas
  home, map, intro, game, result, learn, guide, settings, reset e complete.
- Regra de barra única na página `game`: quando `session.hint` está preenchido,
  `.readout` não é exibido junto com `.hint`.
"""

import unittest

from game.domain.visit import VisitSession
from game.presentation.views import MuseumView


class PresentationViewsTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.view = MuseumView()

    # TODO: adicione seus métodos test_* aqui.


if __name__ == "__main__":
    unittest.main()
