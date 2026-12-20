"""Cloud administrator UI. Independent identities, HTTPS listener and audit trail."""
import argparse
import getpass
import hmac
import sqlite3
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

import uvicorn
from fastapi import Request
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response
from jinja2 import Environment, FileSystemLoader, select_autoescape
from starlette.concurrency import run_in_threadpool

import storage
from cloud.__main__ import check_lab
from cloud.main import shadow_lifespan
from cloud.overview import KINDS, Reader, parse_filters
from edge.main import InvalidForm, auth_app, logout_csrf, read_form, same_origin
from edge.store import Store, digest, valid_token

HOST = "127.0.0.2"
PORT = 9446
SESSION = "__Host-cloud-session"
CSRF = "__Host-cloud-csrf"
ASSETS = Path(__file__).parent / "templates"
VIEWS = Environment(loader=FileSystemLoader(ASSETS), autoescape=select_autoescape(default=True))


class PanelStore(Store):
    """Reuse the local identity controls, never export panel logins as Edge decisions."""

    def __init__(self, path):
        super().__init__(path)
        with self.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS panel_audit (
                at TEXT NOT NULL, actor TEXT, action TEXT NOT NULL, status INTEGER NOT NULL
            )""")

    def record(self, db, actor, action, status):
        key = self.pseudonym("audit", actor) if actor else None
        db.execute("INSERT INTO panel_audit VALUES (?,?,?,?)",
                   (datetime.now(timezone.utc).isoformat(), key, action, status))

    def emit(self, db, kind, subject, request_id=None, peer=None):
        self.record(db, subject, kind, {"login_success": 303, "login_failure": 401,
                                        "login_throttled": 429}[kind])

    def revoke(self, token):
        if valid_token(token):
            with self.connect() as db:
                row = db.execute("DELETE FROM sessions WHERE token_hash=? RETURNING user_id",
                                 (digest(token),)).fetchone()
                if row:
                    self.record(db, row[0], "logout", 303)

    def audit(self, user, action, status):
        with self.connect() as db:
            self.record(db, user["id"] if user else None, action, status)


def report_csrf(token):
    return digest("cloud-report:" + token)


def create_panel(identity, events, *, shadow=False):
    if Path(identity).resolve() == Path(events).resolve():
        raise ValueError("Separate databases required")
    store = PanelStore(identity)
    app = auth_app(store, (HOST,), session_cookie=SESSION, csrf_cookie=CSRF, templates=VIEWS,
                   lifespan=shadow_lifespan if shadow else None, redirect_slashes=False)
    app.state.ledger = Reader(events)
    budget = deque()
    css = (ASSETS / "panel.css").read_text("utf8")

    @app.middleware("http")
    async def boundary(request, call_next):
        if request.headers.getlist("host") != [f"{HOST}:{PORT}"]:
            return Response(status_code=400)
        now = time.monotonic()
        while budget and budget[0] <= now - 60:
            budget.popleft()
        if request.url.path != "/logout":
            if len(budget) >= 120:
                return Response(status_code=429, headers={"Retry-After": "60"})
            budget.append(now)
        if len(request.scope["query_string"]) > 256:
            return Response(status_code=400)
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; style-src 'self'; form-action 'self'; "
            "frame-ancestors 'none'; base-uri 'none'"
        )
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        return response

    @app.get("/panel.css")
    async def styles():
        return Response(css, media_type="text/css")

    async def serve(request, export):
        action = "export" if export else "view"
        token = request.cookies.get(SESSION)
        user = await run_in_threadpool(store.session_user, token)

        async def finish(status, response):
            await run_in_threadpool(store.audit, user, action, status)
            return response

        if not user:
            if not export:
                return await finish(303, RedirectResponse("/login", status_code=303))
            return await finish(401, Response(status_code=401))
        if user["role"] != "admin":
            return await finish(403, PlainTextResponse("Brak uprawnień", status_code=403))
        if export:
            if not same_origin(request):
                return await finish(403, Response(status_code=403))
            try:
                proof = (await read_form(request, ("csrf",)))["csrf"]
            except InvalidForm:
                return await finish(400, Response(status_code=400))
            if not proof.isascii() or not hmac.compare_digest(proof, report_csrf(token)):
                return await finish(403, Response(status_code=403))
        try:
            filters = parse_filters(request.query_params)
        except ValueError:
            return await finish(400, Response(status_code=400))
        try:
            data = await run_in_threadpool(app.state.ledger.snapshot,
                                           datetime.now(timezone.utc), *filters)
        except OverflowError:
            return await finish(422, PlainTextResponse("Za dużo danych. Wybierz krótszy okres.",
                                                       status_code=422))
        except (sqlite3.Error, OSError, ValueError):
            return await finish(503, PlainTextResponse("Dane niedostępne", status_code=503))
        if any(data[k]["page"] > data[k]["pages"] for k in ("events", "alerts")):
            return await finish(400, Response(status_code=400))
        if await run_in_threadpool(store.session_user, token) != user:
            return await finish(401, Response(status_code=401))
        if export:
            return await finish(200, JSONResponse(data["report"], headers={
                "Content-Disposition": 'attachment; filename="ai-guard-report.json"'}))
        page = VIEWS.get_template("panel.html").render(
            **data, kinds=KINDS, csrf=logout_csrf(token), export_csrf=report_csrf(token),
            shadow=getattr(app.state, "shadow", None))
        return await finish(200, HTMLResponse(page))

    @app.get("/")
    async def dashboard(request: Request):
        return await serve(request, False)

    @app.post("/report")
    async def download(request: Request):
        return await serve(request, True)

    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", required=True, type=Path)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("create-admin").add_argument("username")
    sub.add_parser("serve").add_argument("--shadow", action="store_true")
    args = parser.parse_args()
    lab = args.lab
    check_lab(lab)
    storage.private_dir(lab / "runtime")
    identity = lab / "runtime/panel/identity.sqlite3"
    if args.action == "create-admin":
        password = getpass.getpass("Cloud password: ")
        if password != getpass.getpass("Repeat password: "):
            parser.error("Passwords do not match")
        try:
            PanelStore(identity).create_user(args.username, password, "admin")
        except (ValueError, sqlite3.IntegrityError):
            parser.error("Invalid synthetic account or already exists")
        print("Cloud administrator created.")
        return
    events = lab / "runtime/cloud/events.sqlite3"
    cert, key = lab / "certs/panel-cert.pem", lab / "certs/panel-key.pem"
    for path in (identity, events, cert, key):
        storage.private_file(path, existing=True)
    uvicorn.run(create_panel(identity, events, shadow=args.shadow), host=HOST, port=PORT,
                proxy_headers=False, access_log=False, ssl_certfile=str(cert), ssl_keyfile=str(key),
                limit_concurrency=12, timeout_keep_alive=5, workers=1)


if __name__ == "__main__":
    main()
