"""Servidor HTTP + API REST + Stream SSE (Server-Sent Events) usando apenas stdlib."""

import argparse
from functools import partial
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import mimetypes
from pathlib import Path
import queue
import re
import secrets
import threading
from urllib.parse import parse_qs, urlsplit
import webbrowser

from game.application.museum_service import MuseumService
from game.domain.catalog import ROOMS
from game.domain.exhibits import create_default_registry
from game.presentation.views import MuseumView
from .event_stream import EventBus
from .sqlite_store import (
    ALLOWED_EVENT_TYPES,
    ALLOWED_SCREENS,
    LegacyStorage,
    SQLiteMuseumStore,
)


ASSETS_DIR = Path(__file__).resolve().parent.parent.parent / "assets"


class MuseumHTTPServer(ThreadingHTTPServer):
    """Servidor HTTP com injeção de dependências (serviço de aplicação e camada de visão)."""

    daemon_threads = True

    def __init__(
        self,
        server_address: tuple[str, int],
        service: MuseumService,
        view: MuseumView,
        assets_dir: Path = ASSETS_DIR,
        public_analytics: bool = False,
    ):
        super().__init__(server_address, MuseumHandler)
        self.service = service
        self.view = view
        self.assets_dir = assets_dir
        self.public_analytics = public_analytics
        self.stop_event = threading.Event()


def is_loopback_address(host: str) -> bool:
    """Retorna True quando o endereço IP do cliente é local (loopback IPv4/IPv6)."""
    if not host:
        return False
    try:
        addr = ipaddress.ip_address(host)
        if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
            return addr.ipv4_mapped.is_loopback
        return addr.is_loopback
    except ValueError:
        return host == "localhost"


class MuseumHandler(BaseHTTPRequestHandler):
    """Adaptador HTTP que traduz requisições em chamadas ao MuseumService."""

    server: MuseumHTTPServer

    def _reply(self, status: int, body: bytes | str, content_type: str, cookie: str | None = None) -> None:
        raw = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        cache_control = "no-store" if content_type.startswith("application/json") else "no-cache"
        self.send_header("Cache-Control", cache_control)
        self.send_header("X-Content-Type-Options", "nosniff")
        if cookie:
            self.send_header(
                "Set-Cookie",
                f"museu={cookie}; Path=/; SameSite=Strict; HttpOnly; Max-Age=31536000",
            )
        self.end_headers()
        self.wfile.write(raw)

    def _reply_json(self, status: int, data: dict, cookie: str | None = None) -> None:
        self._reply(
            status,
            json.dumps(data, ensure_ascii=False),
            "application/json; charset=utf-8",
            cookie,
        )

    def _read_cookie_token(self) -> str:
        cookies = SimpleCookie(self.headers.get("Cookie", ""))
        token = cookies["museu"].value if "museu" in cookies else ""
        return token if re.fullmatch(r"[a-f0-9]{48}", token) else ""

    def _is_analytics_allowed(self) -> bool:
        """Restringe painel e leitura de Analytics ao computador anfitrião por padrão."""
        if self.server.public_analytics:
            return True
        client_ip = self.client_address[0] if self.client_address else ""
        return is_loopback_address(client_ip)

    def _reply_analytics_forbidden(self, *, as_json: bool = True) -> None:
        message = (
            "Acesso ao Analytics restrito ao computador anfitrião. "
            "Para liberar na rede local, inicie o servidor com --public-analytics."
        )
        if as_json:
            self._reply_json(403, {"error": message})
        else:
            self._reply(403, message, "text/plain; charset=utf-8")

    def _handle_analytics_stream(self) -> None:
        """Stream reativo em tempo real (SSE) das interações registradas no EventBus."""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()

        bus = self.server.service.event_bus
        idle_ticks = 0
        try:
            with bus.subscribe() as subscriber:
                hello = json.dumps(
                    {"status": "connected", "subscribers": bus.subscriber_count},
                    ensure_ascii=False,
                )
                self.wfile.write(f"event: connected\ndata: {hello}\n\n".encode("utf-8"))
                self.wfile.flush()

                while not self.server.stop_event.is_set():
                    try:
                        event = subscriber.get(timeout=1.0)
                        idle_ticks = 0
                        payload = json.dumps(event, ensure_ascii=False)
                        self.wfile.write(f"event: interaction\ndata: {payload}\n\n".encode("utf-8"))
                        self.wfile.flush()
                    except queue.Empty:
                        idle_ticks += 1
                        if idle_ticks >= 15:
                            idle_ticks = 0
                            self.wfile.write(b": keepalive\n\n")
                            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass

    def _parse_interaction_filters(self, query_string: str, default_limit: int = 100) -> dict | None:
        qs = parse_qs(query_string)
        session_id = qs.get("session_id", [None])[0]
        event_type = qs.get("event_type", [None])[0]
        theme_axis = qs.get("theme_axis", [None])[0]
        subtheme = qs.get("subtheme", [None])[0]
        raw_room = qs.get("room_id", [None])[0]
        raw_limit = qs.get("limit", [str(default_limit)])[0]

        try:
            room_id = int(raw_room) if raw_room is not None else None
            limit = int(raw_limit)
        except ValueError:
            self._reply_json(400, {"error": "Parâmetros numéricos inválidos."})
            return None

        if event_type and event_type not in ALLOWED_EVENT_TYPES:
            self._reply_json(400, {"error": "event_type inválido."})
            return None
        if room_id is not None and not 1 <= room_id <= len(ROOMS):
            self._reply_json(400, {"error": "room_id deve estar entre 1 e 10."})
            return None

        return {
            "session_id": session_id,
            "event_type": event_type,
            "room_id": room_id,
            "theme_axis": theme_axis,
            "subtheme": subtheme,
            "limit": limit,
        }

    def _handle_get_interactions(self, query_string: str) -> None:
        filters = self._parse_interaction_filters(query_string, default_limit=100)
        if filters is None:
            return
        items = self.server.service.list_interactions(**filters)
        self._reply_json(200, {"count": len(items), "interactions": items})

    def _handle_export_csv(self, query_string: str) -> None:
        filters = self._parse_interaction_filters(query_string, default_limit=1000)
        if filters is None:
            return
        csv_body = self.server.service.export_interactions_csv(**filters).encode("utf-8-sig")
        self.send_response(200)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header("Content-Disposition", 'attachment; filename="museu_interactions.csv"')
        self.send_header("Content-Length", str(len(csv_body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(csv_body)

    def _handle_get_sessions(self, query_string: str) -> None:
        qs = parse_qs(query_string)
        raw_limit = qs.get("limit", ["100"])[0]
        try:
            limit = int(raw_limit)
        except ValueError:
            self._reply_json(400, {"error": "limit deve ser inteiro."})
            return
        sessions = self.server.service.list_sessions(limit=limit)
        self._reply_json(200, {"count": len(sessions), "sessions": sessions})

    def _method_not_allowed(self, allowed: str) -> None:
        raw = json.dumps({"error": f"Método não permitido. Use: {allowed}."}, ensure_ascii=False).encode("utf-8")
        self.send_response(405)
        self.send_header("Allow", allowed)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(raw)

    def do_PUT(self) -> None:
        self._method_not_allowed("GET, POST")

    def do_PATCH(self) -> None:
        self._method_not_allowed("GET, POST")

    def do_DELETE(self) -> None:
        self._method_not_allowed("GET, POST")

    def do_GET(self) -> None:
        parsed = urlsplit(self.path)
        path = parsed.path

        if path == "/api/health":
            self._reply_json(200, self.server.service.health_check())
            return

        if path == "/api/rooms":
            self._reply_json(200, {"rooms": self.server.service.list_rooms()})
            return

        if path.startswith("/api/rooms/"):
            raw_id = path[len("/api/rooms/") :]
            if not raw_id.isdigit():
                self._reply_json(404, {"error": "Sala não encontrada."})
                return
            room = self.server.service.get_room(int(raw_id))
            if room is None:
                self._reply_json(404, {"error": "Sala não encontrada."})
                return
            self._reply_json(200, room)
            return

        if path == "/api/sessions":
            if not self._is_analytics_allowed():
                self._reply_analytics_forbidden()
                return
            self._handle_get_sessions(parsed.query)
            return

        if path == "/api/interactions":
            if not self._is_analytics_allowed():
                self._reply_analytics_forbidden()
                return
            self._handle_get_interactions(parsed.query)
            return

        if path == "/api/interactions/export.csv":
            if not self._is_analytics_allowed():
                self._reply_analytics_forbidden()
                return
            self._handle_export_csv(parsed.query)
            return

        if path == "/api/analytics/summary":
            if not self._is_analytics_allowed():
                self._reply_analytics_forbidden()
                return
            self._reply_json(200, self.server.service.analytics_summary())
            return

        if path == "/api/analytics/stream":
            if not self._is_analytics_allowed():
                self._reply_analytics_forbidden()
                return
            self._handle_analytics_stream()
            return

        if path.startswith("/api/"):
            self._reply_json(404, {"error": "Endpoint não encontrado."})
            return

        assets_dir = self.server.assets_dir
        if path == "/":
            asset_path = assets_dir / "web" / "index.html"
        elif path == "/analytics":
            if not self._is_analytics_allowed():
                self._reply_analytics_forbidden(as_json=False)
                return
            asset_path = assets_dir / "web" / "analytics.html"
        elif path == "/favicon.ico":
            asset_path = assets_dir / "web" / "images" / "favicon.svg"
        elif path.startswith("/assets/"):
            asset_path = (assets_dir / path[8:]).resolve()
            if assets_dir not in asset_path.parents or not asset_path.is_file():
                self.send_error(404)
                return
        else:
            self.send_error(404)
            return

        content_type = mimetypes.guess_type(asset_path.name)[0] or "application/octet-stream"
        self._reply(200, asset_path.read_bytes(), content_type)

    def _handle_post_interaction(self) -> None:
        if self.headers.get_content_type() != "application/json":
            self._reply_json(400, {"error": "Content-Type deve ser application/json."})
            return

        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 2048:
                raise ValueError("Payload fora do limite permitido.")
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict):
                raise ValueError("Corpo deve ser um objeto JSON.")
            cookie_token = self._read_cookie_token()
        except (ValueError, CookieError):
            self._reply_json(400, {"error": "JSON ou cabeçalho inválido."})
            return

        event_type = body.get("event_type")
        screen = body.get("screen")
        previous_screen = body.get("previous_screen")
        action_command = body.get("action_command", event_type or "")
        room_id = body.get("room_id")
        success = body.get("success")
        metadata = body.get("metadata", {})
        body_session = body.get("session_id")

        if event_type not in ALLOWED_EVENT_TYPES:
            self._reply_json(400, {"error": "event_type obrigatório ou inválido."})
            return
        if screen not in ALLOWED_SCREENS:
            self._reply_json(400, {"error": "screen obrigatória ou inválida."})
            return
        if previous_screen is not None and previous_screen not in ALLOWED_SCREENS:
            self._reply_json(400, {"error": "previous_screen inválida."})
            return
        if not isinstance(action_command, str) or not 1 <= len(action_command) <= 64:
            self._reply_json(400, {"error": "action_command inválido."})
            return
        if room_id is not None and (type(room_id) is not int or not 1 <= room_id <= len(ROOMS)):
            self._reply_json(400, {"error": "room_id deve ser inteiro entre 1 e 10."})
            return
        if success is not None and not isinstance(success, bool):
            self._reply_json(400, {"error": "success deve ser booleano ou nulo."})
            return
        if not isinstance(metadata, dict) or len(json.dumps(metadata, ensure_ascii=False)) > 1024:
            self._reply_json(400, {"error": "metadata deve ser objeto JSON de até 1024 bytes."})
            return
        if body_session is not None and (
            not isinstance(body_session, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{8,64}", body_session)
        ):
            self._reply_json(400, {"error": "session_id inválido."})
            return
        if body_session is not None and not self._is_analytics_allowed():
            if not cookie_token or body_session != cookie_token:
                self._reply_analytics_forbidden()
                return

        token = body_session or cookie_token or secrets.token_hex(24)
        user_agent = self.headers.get("User-Agent", "")
        saved = self.server.service.record_interaction(
            session_id=token,
            event_type=event_type,
            screen=screen,
            previous_screen=previous_screen,
            room_id=room_id,
            action_command=action_command,
            success=success,
            metadata=metadata,
            user_agent=user_agent,
        )
        self._reply_json(201, saved, token if not body_session else None)

    def do_POST(self) -> None:
        path = urlsplit(self.path).path
        if path == "/api/interactions":
            self._handle_post_interaction()
            return

        if path in ("/api/health", "/api/rooms", "/api/sessions", "/api/analytics/summary", "/api/analytics/stream", "/api/interactions/export.csv") or path.startswith("/api/rooms/"):
            self._method_not_allowed("GET")
            return

        if path.startswith("/api/"):
            self._reply_json(404, {"error": "Endpoint não encontrado."})
            return

        if path != "/visit" or self.headers.get_content_type() != "application/json":
            self.send_error(400)
            return

        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 512:
                raise ValueError
            command = json.loads(self.rfile.read(size))
            if not isinstance(command, str):
                raise ValueError
            token = self._read_cookie_token()
        except (ValueError, CookieError):
            self.send_error(400)
            return

        user_agent = self.headers.get("User-Agent", "")
        execution = self.server.service.handle_command(token, command, user_agent=user_agent)
        payload = execution.session.client_preferences()
        payload["html"] = self.server.view.render(execution.session)
        self._reply_json(200, payload, execution.token)


def create_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    database_path: Path | None = None,
    legacy_visit: dict | None = None,
    public_analytics: bool = False,
) -> MuseumHTTPServer:
    """Raiz de composição: conecta domínio, repositórios, stream SSE e apresentação."""
    if database_path is None:
        storage = LegacyStorage()
        database_path = storage.database_path
        if legacy_visit is None and host in ("localhost", "127.0.0.1"):
            legacy_visit = storage.load_legacy_visit()

    store = SQLiteMuseumStore(database_path)
    bus = EventBus()
    service = MuseumService(
        visits=store,
        analytics=store,
        event_bus=bus,
        registry=create_default_registry(),
        legacy_visit=legacy_visit or {},
    )
    view = MuseumView()
    return MuseumHTTPServer(
        (host, port),
        service=service,
        view=view,
        public_analytics=public_analytics,
    )


def run() -> None:
    parser = argparse.ArgumentParser(description="Museu Bit a Bit · Exposição interativa")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument(
        "--public-analytics",
        action="store_true",
        help="Libera o painel /analytics e os endpoints de leitura de Analytics na rede local.",
    )
    args = parser.parse_args()

    with create_server(
        host=args.host,
        port=args.port,
        public_analytics=args.public_analytics,
    ) as server:
        host = "127.0.0.1" if args.host == "0.0.0.0" else args.host
        url = f"http://{host}:{server.server_port}/"
        print("Museu Bit a Bit |", url, "| Para encerrar, pressione Ctrl+C.", flush=True)

        if not args.no_browser:
            threading.Timer(0.35, partial(webbrowser.open, url)).start()

        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.stop_event.set()
