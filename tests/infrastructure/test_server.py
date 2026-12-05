"""Testes de API HTTP, REST e SSE (game/infrastructure/server.py).

Sugestões do que testar aqui:
- Subir o servidor em porta efêmera com create_server(host='127.0.0.1', port=0, database_path=...)
  dentro de um TemporaryDirectory.
- Rotas estáticas: GET / (200), GET /assets/... (200) e proteção contra path traversal (404).
- Endpoints REST:
  * GET /api/health (200)
  * GET /api/rooms (200) e GET /api/rooms/{id} (200 e 404)
  * POST /visit (200, cookie HttpOnly e gravação automática no banco)
  * POST /api/interactions (201 para payload válido, 400 para campos inválidos)
  * GET /api/interactions e GET /api/interactions/export.csv (200 e 400)
  * GET /api/sessions e GET /api/analytics/summary (200)
  * GET /api/analytics/stream (SSE recebendo eventos em tempo real)
  * Métodos não permitidos (DELETE/PUT) retornando 405 Method Not Allowed.
"""

import unittest

from game.infrastructure.server import create_server


class ServerApiTestCase(unittest.TestCase):
    # TODO: adicione seus métodos test_* aqui.
    pass


if __name__ == "__main__":
    unittest.main()
