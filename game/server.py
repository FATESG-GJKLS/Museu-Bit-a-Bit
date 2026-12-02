"""Servidor local do museu, apenas com a biblioteca padrão."""
import argparse
from functools import partial
from http.cookies import SimpleCookie, CookieError
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import re
import secrets
import sqlite3
import threading
import webbrowser

from .model import Storage
from .visit import new_visit, action, migrate
from .gallery import render

ASSETS=Path(__file__).resolve().parent.parent/"assets"

class Handler(BaseHTTPRequestHandler):
    def reply(self,status,body,kind,cookie=None):
        if isinstance(body,str):body=body.encode()
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store" if kind.startswith("application/json") else "no-cache")
        self.send_header("X-Content-Type-Options","nosniff")
        if cookie:self.send_header("Set-Cookie",f"museu={cookie}; Path=/; SameSite=Strict; HttpOnly; Max-Age=31536000")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path=="/":
            file=ASSETS/"web"/"index.html"
        elif self.path.startswith("/assets/"):
            file=(ASSETS/self.path[8:]).resolve()
            if ASSETS not in file.parents or not file.is_file():
                return self.send_error(404)
        else:return self.send_error(404)
        self.reply(200,file.read_bytes(),mimetypes.guess_type(file.name)[0] or "application/octet-stream")

    def do_POST(self):
        if self.path!="/visit" or self.headers.get("Content-Type")!="application/json":
            return self.send_error(400)
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=512:raise ValueError
            cmd=json.loads(self.rfile.read(size))
            if not isinstance(cmd,str):raise ValueError
            cookies=SimpleCookie(self.headers.get("Cookie",""))
            token=cookies["museu"].value if "museu" in cookies else ""
        except (ValueError,CookieError):return self.send_error(400)
        with sqlite3.connect(self.server.database,timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT state FROM visits WHERE token=?",(token,)).fetchone() if re.fullmatch(r"[a-f0-9]{48}",token) else None
            if row:
                visit=json.loads(row[0])
                migrate(visit)
            else:
                token=secrets.token_hex(24)
                legacy=self.server.legacy if not db.execute("SELECT 1 FROM visits LIMIT 1").fetchone() else {}
                visit=new_visit(legacy)
            if cmd:action(visit,cmd)
            db.execute("INSERT OR REPLACE INTO visits VALUES (?,?)",(token,json.dumps(visit)))
        payload={k:visit[k] for k in ("page","focus","large","contrast","quiet")}
        era=next((i for i in range(1,len(visit["states"])+1) if i not in visit["stamps"]),len(visit["states"]))
        payload["era"]=("mono","mono","dmg","color","urna","rede","mobile")[era-1]
        payload["html"]=render(visit)
        self.reply(200,json.dumps(payload),"application/json; charset=utf-8",token)

def run():
    parser=argparse.ArgumentParser(description="Museu Bit a Bit · Exposição interativa")
    parser.add_argument("--host",default="127.0.0.1")
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--no-browser",action="store_true")
    args=parser.parse_args()
    storage=Storage()
    storage.directory.mkdir(parents=True,exist_ok=True)
    database=storage.directory/"museu.sqlite3"
    with sqlite3.connect(database) as db:db.execute("CREATE TABLE IF NOT EXISTS visits(token TEXT PRIMARY KEY,state TEXT NOT NULL)")
    with ThreadingHTTPServer((args.host,args.port),Handler) as server:
        server.database=database
        server.legacy=storage.load() if args.host in ("localhost","127.0.0.1") else {}
        url=f"http://{'127.0.0.1' if args.host=='0.0.0.0' else args.host}:{server.server_port}/"
        print("Museu Bit a Bit |",url,"| Para encerrar, pressione Ctrl+C.",flush=True)
        if not args.no_browser:threading.Timer(.35,partial(webbrowser.open,url)).start()
        try:server.serve_forever()
        except KeyboardInterrupt:pass
