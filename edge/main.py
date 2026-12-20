"""Minimal HTTPS-only local authentication application."""
import asyncio
import hmac
import ipaddress
import secrets
import sqlite3
import threading
import uuid
from pathlib import Path
from urllib.parse import parse_qsl

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse
from jinja2 import Environment, FileSystemLoader, select_autoescape
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from edge.store import (RATE_SECONDS, SESSION_SECONDS, QueueFull, Store, digest,
                        normalize_username, valid_token)

SESSION_COOKIE = "__Host-edge-session"
CSRF_COOKIE = "__Host-edge-login-csrf"
MAX_FORM = 4096
FORM_SECONDS = 5
TEMPLATES = Environment(
    loader=FileSystemLoader(Path(__file__).parent / "templates"),
    autoescape=select_autoescape(("html", "xml"), default=True),
)


class InvalidForm(Exception):
    pass


async def read_form(request, expected):
    try:
        async with asyncio.timeout(FORM_SECONDS):
            return await parse_form(request, expected)
    except TimeoutError:
        raise InvalidForm() from None


async def parse_form(request, expected):
    types = request.headers.getlist("content-type")
    if ("content-encoding" in request.headers or len(types) != 1
            or types[0].split(";")[0].strip().lower() != "application/x-www-form-urlencoded"):
        raise InvalidForm()
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_FORM:
            raise InvalidForm()
        body.extend(chunk)
    try:
        pairs = parse_qsl(body.decode("utf-8"), keep_blank_values=True,
                          strict_parsing=True, errors="strict", max_num_fields=len(expected))
    except (UnicodeError, ValueError) as exc:
        raise InvalidForm() from exc
    form = dict(pairs)
    if len(pairs) != len(form) or set(form) != set(expected):
        raise InvalidForm()
    return form


def set_cookie(response, name, value, max_age):
    response.set_cookie(name, value, max_age=max_age, secure=True, httponly=True,
                        samesite="strict", path="/")


def clear_cookie(response, name):
    response.delete_cookie(name, secure=True, httponly=True, samesite="strict", path="/")


def same_origin(request):
    hosts = request.headers.getlist("host")
    return len(hosts) == 1 and request.headers.getlist("origin") == [f"https://{hosts[0]}"]


def login_page(error="", status=200, csrf=None, *, cookie=CSRF_COOKIE, templates=TEMPLATES):
    csrf = csrf if valid_token(csrf) else secrets.token_urlsafe(32)
    response = HTMLResponse(templates.get_template("login.html").render(csrf=csrf, error=error),
                            status_code=status)
    set_cookie(response, cookie, csrf, 600)
    return response


def csrf_matches(left, right):
    return valid_token(left) and valid_token(right) and hmac.compare_digest(left, right)


def logout_csrf(token):
    return digest("logout:" + token)


def auth_app(store, allowed_hosts, *, session_cookie, csrf_cookie, templates,
             behind_proxy=False, lifespan=None, redirect_slashes=True):
    """Reuse authentication controls while keeping app-specific identities separate."""
    def sign_in(*args, **kwargs):
        return login_page(*args, **kwargs, cookie=csrf_cookie, templates=templates)

    auth_slots = threading.BoundedSemaphore(2)
    app = FastAPI(title="AI Guard Edge", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan,
                  redirect_slashes=redirect_slashes)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(allowed_hosts))
    app.state.store = store

    @app.middleware("http")
    async def transport_and_headers(request, call_next):
        request.state.request_id = str(uuid.uuid4())
        request.state.peer = request.client.host if request.client else "unknown"
        if behind_proxy:
            # Only enabled by the mTLS listener. Never consume a forwarded chain.
            peers = request.headers.getlist("x-real-ip")
            if (request.state.peer != "127.0.0.1" or len(peers) != 1 or
                    request.headers.getlist("host") not in (["localhost:8444"], ["127.0.0.1:8444"])):
                return PlainTextResponse("Invalid gateway", status_code=400)
            try:
                request.state.peer = str(ipaddress.ip_address(peers[0]))
            except ValueError:
                return PlainTextResponse("Invalid peer", status_code=400)
        if request.scope["scheme"] != "https":
            response = PlainTextResponse("HTTPS required", status_code=400)
        else:
            response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        # Preserve Origin on same-origin form posts while suppressing cross-site referrers.
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
        )
        if request.scope["scheme"] == "https":
            response.headers["Strict-Transport-Security"] = "max-age=300"
        return response

    @app.exception_handler(sqlite3.Error)
    @app.exception_handler(QueueFull)
    async def storage_error(_request, _exc):
        return PlainTextResponse("Service unavailable", status_code=503)

    @app.exception_handler(InvalidForm)
    async def invalid_form(_request, _exc):
        return PlainTextResponse("Invalid form", status_code=400)

    @app.get("/login")
    async def show_login(request: Request):
        return sign_in(csrf=request.cookies.get(csrf_cookie))

    def authenticate_limited(username, password, peer, request_id, previous):
        if not auth_slots.acquire(blocking=False):
            return 503, None
        try:
            return store.authenticate(username, password, peer, request_id, previous)
        finally:
            auth_slots.release()

    @app.post("/login")
    async def login(request: Request):
        if not same_origin(request) or not valid_token(request.cookies.get(csrf_cookie)):
            return PlainTextResponse("Forbidden", status_code=403)
        form = await read_form(request, ("username", "password", "csrf"))
        if not csrf_matches(form["csrf"], request.cookies.get(csrf_cookie)):
            return PlainTextResponse("Forbidden", status_code=403)
        try:
            username = normalize_username(form["username"])
        except ValueError:
            raise InvalidForm() from None
        password = form["password"]
        if not 1 <= len(password) <= 128 or len(password.encode("utf-8")) > 512:
            raise InvalidForm()
        peer = request.state.peer
        status, token = await run_in_threadpool(
            authenticate_limited, username, password, peer, request.state.request_id,
            request.cookies.get(session_cookie))
        if status == 429:
            response = sign_in("Za dużo prób. Spróbuj później.", status)
            response.headers["Retry-After"] = str(RATE_SECONDS)
            return response
        if status == 503:
            return PlainTextResponse("Service unavailable", status_code=503)
        if status != 303:
            return sign_in("Nieprawidłowy login lub hasło.", 401)
        response = RedirectResponse("/", status_code=303)
        set_cookie(response, session_cookie, token, SESSION_SECONDS)
        clear_cookie(response, csrf_cookie)
        return response

    async def current_user(request):
        return await run_in_threadpool(store.session_user, request.cookies.get(session_cookie))

    @app.post("/logout")
    async def logout(request: Request):
        if not same_origin(request):
            return PlainTextResponse("Forbidden", status_code=403)
        token = request.cookies.get(session_cookie)
        if not await current_user(request):
            return PlainTextResponse("Authentication required", status_code=401)
        form = await read_form(request, ("csrf",))
        supplied = form["csrf"]
        if len(supplied) != 64 or not supplied.isascii() or not hmac.compare_digest(
                supplied, logout_csrf(token)):
            return PlainTextResponse("Forbidden", status_code=403)
        await run_in_threadpool(store.revoke, token)
        response = RedirectResponse("/login", status_code=303)
        clear_cookie(response, session_cookie)
        return response

    return app


def create_app(db_path, allowed_hosts=("127.0.0.1", "localhost"), *, behind_proxy=False):
    store = Store(db_path)
    app = auth_app(store, allowed_hosts, session_cookie=SESSION_COOKIE, csrf_cookie=CSRF_COOKIE,
                   templates=TEMPLATES, behind_proxy=behind_proxy)

    async def current_user(request):
        return await run_in_threadpool(store.session_user, request.cookies.get(SESSION_COOKIE))

    @app.get("/")
    async def home(request: Request):
        user = await current_user(request)
        if not user:
            return RedirectResponse("/login", status_code=303)
        return HTMLResponse(TEMPLATES.get_template("home.html").render(
            user=user, csrf=logout_csrf(request.cookies[SESSION_COOKIE])))

    @app.get("/admin")
    async def admin(request: Request):
        user = await current_user(request)
        if not user:
            return PlainTextResponse("Authentication required", status_code=401)
        if user["role"] != "admin":
            return PlainTextResponse("Forbidden", status_code=403)
        return PlainTextResponse("Edge administrator — local laboratory only")

    return app
