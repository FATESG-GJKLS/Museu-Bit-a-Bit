"""Testes de integração da API HTTP do museu."""

from http.client import HTTPConnection
import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from game.infrastructure.server import create_server


class ServerApiTestCase(unittest.TestCase):
    """Valida as rotas HTTP com servidor e banco isolados por teste."""

    def setUp(self) -> None:
        """Inicia o servidor em uma porta efêmera e prepara o banco temporário."""
        self._tmpdir = tempfile.TemporaryDirectory()
        self.server = create_server(
            host="127.0.0.1",
            port=0,
            database_path=Path(self._tmpdir.name) / "server.sqlite3",
        )
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self._thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self) -> None:
        """Encerra o servidor e remove os arquivos temporários do teste."""
        self.server.stop_event.set()
        self.server.shutdown()
        self.server.server_close()
        self._thread.join(timeout=2)
        self._tmpdir.cleanup()

    def request(
        self,
        path: str,
        *,
        method: str = "GET",
        body: bytes | None = None,
        headers: dict[str, str] | None = None,
    ):
        """Executa uma requisição HTTP e retorna status, cabeçalhos e corpo."""
        request = Request(
            self.base_url + path,
            data=body,
            headers=headers or {},
            method=method,
        )
        try:
            response = urlopen(request, timeout=3)
        except HTTPError as error:
            response = error
        with response:
            return response.status, response.headers, response.read()

    def json_request(self, path: str, *, method: str = "GET", data=None):
        """Serializa dados JSON e delega o envio ao helper HTTP."""
        body = None if data is None else json.dumps(data).encode("utf-8")
        return self.request(
            path,
            method=method,
            body=body,
            headers={"Content-Type": "application/json"} if body is not None else None,
        )

    def test_health_room_catalog_and_unknown_routes(self) -> None:
        """Confere health check, catálogo de salas e respostas para rotas inválidas."""
        status, _, body = self.request("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["status"], "ok")

        status, _, body = self.request("/api/rooms")
        rooms = json.loads(body)["rooms"]
        self.assertEqual(status, 200)
        self.assertEqual(len(rooms), 10)

        status, _, body = self.request("/api/rooms/1")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["id"], 1)

        self.assertEqual(self.request("/api/rooms/not-a-room")[0], 404)
        self.assertEqual(self.request("/api/rooms/99")[0], 404)
        self.assertEqual(self.request("/api/missing")[0], 404)

    def test_static_pages_and_asset_path_traversal_protection(self) -> None:
        """Serve páginas e assets válidos, mas bloqueia caminhos fora da pasta de assets."""
        for path in ("/", "/analytics", "/favicon.ico", "/assets/web/index.html", "/assets/web/images/favicon.svg"):
            with self.subTest(path=path):
                status, headers, body = self.request(path)
                self.assertEqual(status, 200)
                self.assertTrue(body)
                self.assertIn("X-Content-Type-Options", headers)

        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
        try:
            connection.request("GET", "/assets/../../README.md")
            response = connection.getresponse()
            self.assertEqual(response.status, 404)
            response.read()
        finally:
            connection.close()

    def test_post_visit_returns_rendered_page_and_http_only_cookie(self) -> None:
        """Verifica a transição da visita e os atributos de segurança do cookie."""
        status, headers, body = self.json_request("/visit", method="POST", data="map")

        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["page"], "map")
        cookie = headers["Set-Cookie"]
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Strict", cookie)

    def test_interaction_post_persists_event_and_returns_session_cookie(self) -> None:
        """Registra uma interação válida e verifica sua persistência e cookie de sessão."""
        status, headers, body = self.json_request(
            "/api/interactions",
            method="POST",
            data={
                "event_type": "room_enter",
                "screen": "intro",
                "previous_screen": "map",
                "room_id": 1,
                "action_command": "room/0",
                "metadata": {"source": "test"},
            },
        )

        self.assertEqual(status, 201)
        result = json.loads(body)
        self.assertEqual(result["event_type"], "room_enter")
        self.assertEqual(result["metadata"], {"source": "test"})
        self.assertRegex(headers["Set-Cookie"], r"museu=[a-f0-9]{48}")
        self.assertEqual(
            self.server.service.list_interactions(session_id=result["session_id"])[0]["id"],
            result["id"],
        )

    def test_interaction_validation_filters_and_csv_export(self) -> None:
        """Rejeita filtros e eventos inválidos e confere o formato da exportação CSV."""
        invalid_status, _, invalid_body = self.json_request(
            "/api/interactions",
            method="POST",
            data={"event_type": "not-allowed", "screen": "home"},
        )
        self.assertEqual(invalid_status, 400)
        self.assertIn("event_type", json.loads(invalid_body)["error"])

        status, _, body = self.request("/api/interactions?room_id=abc")
        self.assertEqual(status, 400)
        self.assertIn("inválidos", json.loads(body)["error"])

        status, _, body = self.request("/api/interactions?event_type=unknown")
        self.assertEqual(status, 400)
        self.assertIn("event_type", json.loads(body)["error"])

        status, headers, body = self.request("/api/interactions/export.csv")
        self.assertEqual(status, 200)
        self.assertIn("text/csv", headers["Content-Type"])
        self.assertTrue(body.startswith(b"\xef\xbb\xbf"))

    def test_sessions_and_analytics_endpoints(self) -> None:
        """Confere listagem de sessões, validação do limite e resumo analítico."""
        self.json_request(
            "/api/interactions",
            method="POST",
            data={
                "event_type": "session_start",
                "screen": "home",
                "session_id": "test-session-01",
                "action_command": "start",
            },
        )

        status, _, body = self.request("/api/sessions")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["count"], 1)

        status, _, body = self.request("/api/sessions?limit=invalid")
        self.assertEqual(status, 400)

        status, _, body = self.request("/api/analytics/summary")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["totals"]["interactions"], 1)

    def test_malformed_json_payloads_return_400(self) -> None:
        """Rejeita JSON malformado ou tipo incompatível em /visit e /api/interactions."""
        status, _, _ = self.request(
            "/visit",
            method="POST",
            body=b"{json-invalido",
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(status, 400)

        status, _, body = self.request(
            "/api/interactions",
            method="POST",
            body=b"{json-invalido",
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(status, 400)
        self.assertIn("error", json.loads(body))

    def test_analytics_sse_stream_delivers_connected_and_live_interaction(self) -> None:
        """Valida o stream SSE /api/analytics/stream com evento inicial e evento ao vivo."""
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
        try:
            connection.request("GET", "/api/analytics/stream")
            response = connection.getresponse()
            self.assertEqual(response.status, 200)
            self.assertIn("text/event-stream", response.getheader("Content-Type", ""))

            def read_sse_event() -> list[str]:
                lines: list[str] = []
                while True:
                    line = response.readline().decode("utf-8").strip()
                    if not line:
                        if lines:
                            return lines
                        continue
                    lines.append(line)

            connected = read_sse_event()
            self.assertEqual(connected[0], "event: connected")
            self.assertEqual(json.loads(connected[1].removeprefix("data: "))["status"], "connected")

            status, _, _ = self.json_request(
                "/api/interactions",
                method="POST",
                data={
                    "event_type": "room_enter",
                    "screen": "intro",
                    "room_id": 1,
                    "action_command": "room/0",
                },
            )
            self.assertEqual(status, 201)

            live = read_sse_event()
            self.assertEqual(live[0], "event: interaction")
            payload = json.loads(live[1].removeprefix("data: "))
            self.assertEqual(payload["event_type"], "room_enter")
            self.assertEqual(payload["room_id"], 1)
        finally:
            connection.close()

    def test_disallowed_methods_return_405_and_allow_header(self) -> None:
        """Retorna 405 e cabeçalho Allow para verbos HTTP não suportados pela API."""
        status, headers, body = self.request("/api/rooms", method="DELETE")
        self.assertEqual(status, 405)
        self.assertEqual(headers["Allow"], "GET, POST")
        self.assertIn("Método não permitido", json.loads(body)["error"])

        status, headers, _ = self.request("/api/rooms/1", method="PUT")
        self.assertEqual(status, 405)
        self.assertEqual(headers["Allow"], "GET, POST")

    def test_erase_rotates_session_cookie_and_starts_fresh_analytics_session(self) -> None:
        """Reiniciar a visita gera novo token de sessão para não herdar selos antigos no Analytics."""
        status, headers, _ = self.json_request("/visit", method="POST", data="map")
        self.assertEqual(status, 200)
        old_cookie = headers["Set-Cookie"].split(";", 1)[0]
        old_token = old_cookie.split("=", 1)[1]

        for cmd in ("settings", "reset"):
            st, _, _ = self.request(
                "/visit",
                method="POST",
                body=json.dumps(cmd).encode("utf-8"),
                headers={"Content-Type": "application/json", "Cookie": old_cookie},
            )
            self.assertEqual(st, 200)

        st, new_headers, body = self.request(
            "/visit",
            method="POST",
            body=json.dumps("erase").encode("utf-8"),
            headers={"Content-Type": "application/json", "Cookie": old_cookie},
        )
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(body)["page"], "home")
        new_token = new_headers["Set-Cookie"].split(";", 1)[0].split("=", 1)[1]
        self.assertNotEqual(new_token, old_token)

        sessions = self.server.service.list_sessions()
        self.assertEqual(len(sessions), 2)

    def test_is_loopback_helper_distinguishes_local_and_lan_clients(self) -> None:
        """Identifica corretamente endereços locais (loopback) versus clientes externos da LAN."""
        from game.infrastructure.server import is_loopback_address

        self.assertTrue(is_loopback_address("127.0.0.1"))
        self.assertTrue(is_loopback_address("::1"))
        self.assertTrue(is_loopback_address("::ffff:127.0.0.1"))
        self.assertFalse(is_loopback_address("192.168.1.50"))
        self.assertFalse(is_loopback_address("10.0.0.12"))


if __name__ == "__main__":
    unittest.main()
