"""Servidor local do museu, apenas com a biblioteca padrão."""

import argparse
from functools import partial
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import re
import secrets
import sqlite3
import threading
import webbrowser

from .gallery import render
from .model import Storage
from .visit import action, migrate, new_visit


ASSETS = Path(__file__).resolve().parent.parent / "assets"


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, kind, cookie=None):
        if isinstance(body, str):
            body = body.encode()

        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        cache_control = "no-store" if kind.startswith("application/json") else "no-cache"
        self.send_header("Cache-Control", cache_control)
        self.send_header("X-Content-Type-Options", "nosniff")

        if cookie:
            self.send_header(
                "Set-Cookie",
                f"museu={cookie}; Path=/; SameSite=Strict; HttpOnly; Max-Age=31536000",
            )

        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/":
            asset_path = ASSETS / "web" / "index.html"
        elif path.startswith("/assets/"):
            asset_path = (ASSETS / path[8:]).resolve()
            if ASSETS not in asset_path.parents or not asset_path.is_file():
                return self.send_error(404)
        else:
            return self.send_error(404)

        content_type = (
            mimetypes.guess_type(asset_path.name)[0] or "application/octet-stream"
        )
        self.reply(200, asset_path.read_bytes(), content_type)

    def do_POST(self):
        if (
            self.path != "/visit"
            or self.headers.get_content_type() != "application/json"
        ):
            return self.send_error(400)

        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 512:
                raise ValueError

            command = json.loads(self.rfile.read(size))
            if not isinstance(command, str):
                raise ValueError

            cookies = SimpleCookie(self.headers.get("Cookie", ""))
            token = cookies["museu"].value if "museu" in cookies else ""
        except (ValueError, CookieError):
            return self.send_error(400)

        with sqlite3.connect(self.server.database, timeout=10) as connection:
            connection.execute("BEGIN IMMEDIATE")
            stored_visit = (
                connection.execute(
                    "SELECT state FROM visits WHERE token = ?",
                    (token,),
                ).fetchone()
                if re.fullmatch(r"[a-f0-9]{48}", token)
                else None
            )

            if stored_visit:
                visit = json.loads(stored_visit[0])
                migrate(visit)
            else:
                token = secrets.token_hex(24)
                legacy = (
                    self.server.legacy
                    if not connection.execute(
                        "SELECT 1 FROM visits LIMIT 1"
                    ).fetchone()
                    else {}
                )
                visit = new_visit(legacy)

            if command:
                action(visit, command)

            connection.execute(
                "INSERT OR REPLACE INTO visits VALUES (?, ?)",
                (token, json.dumps(visit)),
            )

        payload = {
            key: visit[key]
            for key in ("page", "focus", "large", "contrast", "quiet")
        }
        era = next(
            (
                index
                for index in range(1, len(visit["states"]) + 1)
                if index not in visit["stamps"]
            ),
            len(visit["states"]),
        )
        payload["era"] = ("mono", "mono", "dmg", "dmg", "color", "color", "rede", "urna", "mobile", "robot")[
            era - 1
        ]
        payload["html"] = render(visit)
        self.reply(
            200,
            json.dumps(payload),
            "application/json; charset=utf-8",
            token,
        )


def run():
    parser = argparse.ArgumentParser(
        description="Museu Bit a Bit · Exposição interativa"
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    storage = Storage()
    storage.directory.mkdir(parents=True, exist_ok=True)
    database = storage.directory / "museu.sqlite3"

    with sqlite3.connect(database) as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS visits "
            "(token TEXT PRIMARY KEY, state TEXT NOT NULL)"
        )

    with ThreadingHTTPServer((args.host, args.port), Handler) as server:
        server.database = database
        server.legacy = (
            storage.load() if args.host in ("localhost", "127.0.0.1") else {}
        )
        host = "127.0.0.1" if args.host == "0.0.0.0" else args.host
        url = f"http://{host}:{server.server_port}/"
        print(
            "Museu Bit a Bit |",
            url,
            "| Para encerrar, pressione Ctrl+C.",
            flush=True,
        )

        if not args.no_browser:
            threading.Timer(0.35, partial(webbrowser.open, url)).start()

        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
