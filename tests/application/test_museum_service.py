"""Testes unitários do MuseumService e classify_visit_events (game/application/museum_service.py).

Sugestões do que testar aqui:
- classify_visit_events: validar os tipos de eventos gerados (session_start, room_enter,
  room_locked, challenge_start, challenge_attempt com choice_label e progress_pct,
  challenge_complete, content_open, stamp_earned, passport_complete, setting_toggle,
  visit_reset).
- MuseumService com repositórios fake/mock (VisitRepository e AnalyticsRepository)
  para testar a orquestração sem depender de disco/SQLite.
- Publicação de eventos no EventBus ao executar handle_command e record_interaction.
- Catálogo list_rooms() e get_room() verificando theme_axis == 'Hardware' e subtheme.
"""

import unittest

from game.application.museum_service import MuseumService, classify_visit_events


class MuseumServiceTestCase(unittest.TestCase):
    # TODO: adicione seus métodos test_* aqui.
    pass


if __name__ == "__main__":
    unittest.main()
