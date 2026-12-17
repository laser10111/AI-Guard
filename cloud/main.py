"""Authenticated write-only collector. No browser or user credentials."""
import asyncio
import hashlib
import hmac
import sqlite3
import time
from collections import deque
from contextlib import asynccontextmanager, closing, suppress
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI, Request, Response
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

import storage
from cloud.detection import SCHEMA, VERSION, save_signals
from telemetry import MAX_BODY, SOURCES, canonical, decode_batch, require


class Conflict(Exception):
    """An existing event ID was reused for different content."""


class Ledger:
    def __init__(self, path):
        self.path = Path(path)
        storage.private_file(self.path)
        with closing(self.connect()) as db:
            db.executescript(SCHEMA)
            db.executescript("""
                CREATE INDEX IF NOT EXISTS by_signal_stamp ON login_signals(stamp);
                CREATE TABLE IF NOT EXISTS errors (reason TEXT PRIMARY KEY, total INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS events (
                    source_id TEXT NOT NULL, event_id TEXT NOT NULL,
                    request_id TEXT NOT NULL, event_type TEXT NOT NULL,
                    occurred_at TEXT NOT NULL, received_at TEXT NOT NULL, payload TEXT NOT NULL,
                    PRIMARY KEY (source_id, event_id)
                );
                CREATE UNIQUE INDEX IF NOT EXISTS one_per_request ON events(request_id, source_id);
                CREATE INDEX IF NOT EXISTS by_kind ON events(event_type, occurred_at);
            """)

    def connect(self):
        return storage.connect(self.path)

    def rejected(self, reason):
        with closing(self.connect()) as db, db:
            db.execute("""INSERT INTO errors VALUES (?,1)
                          ON CONFLICT(reason) DO UPDATE SET total=total+1""", (reason,))

    def error_counts(self):
        with closing(self.connect()) as db:
            return dict(db.execute("SELECT reason,total FROM errors"))

    def save(self, events, received):
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            inserted = []
            for event, instant in events:
                key = event["source_id"], event["event_id"]
                payload = canonical(event)
                old = db.execute("SELECT payload FROM events WHERE source_id=? AND event_id=?",
                                 key).fetchone()
                if old:
                    if old[0] != payload:
                        raise Conflict()
                    continue
                result = db.execute("""INSERT INTO events VALUES (?,?,?,?,?,?,?)
                                       ON CONFLICT(request_id,source_id) DO NOTHING""",
                                    (*key, event["request_id"], event["event_type"],
                                     event["occurred_at"], received.isoformat(), payload))
                if not result.rowcount:
                    raise Conflict()
                inserted.append((event, instant))
            save_signals(db, inserted, received)

    def recent_alerts(self):
        """Local admin view. No credentials, source identities or log text."""
        with closing(self.connect()) as db:
            return db.execute("""SELECT rule,last_at FROM alerts WHERE version=?
                                 ORDER BY detected_at DESC, priority DESC, last_at DESC, id LIMIT 4""",
                              (VERSION,)).fetchall()

    def summary(self):
        """Local operator view only. Count authentication decisions separately from HTTP."""
        with closing(self.connect()) as db:
            db.execute("BEGIN")
            totals = dict(db.execute("SELECT event_type,count(*) FROM events GROUP BY event_type"))
            recent = db.execute("""
                SELECT a.occurred_at, a.event_type,
                       (SELECT json_extract(p.payload, '$.attributes.status') FROM events p
                        WHERE p.request_id=a.request_id AND p.event_type='http_request'
                        LIMIT 1)
                FROM events a WHERE a.event_type IN ('login_success','login_failure')
                ORDER BY substr(a.occurred_at,1,length(a.occurred_at)-6) DESC, a.rowid DESC LIMIT 6
            """).fetchall()
        return totals, recent


@asynccontextmanager
async def shadow_lifespan(app):
    from cloud.shadow import observe

    app.state.shadow = {"status": "starting"}
    worker = asyncio.create_task(observe(app))
    try:
        yield
    finally:
        worker.cancel()
        with suppress(asyncio.CancelledError):
            await worker


def create_collector(path, tokens, *, shadow=False):
    require(tokens.keys() == SOURCES.keys() and len(set(tokens.values())) == len(SOURCES))
    for value in tokens.values():
        require(isinstance(value, str) and len(value) == 64
                and all(c in "0123456789abcdef" for c in value))
    credentials = {name: "Bearer " + value for name, value in tokens.items()}
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, redirect_slashes=False,
                  lifespan=shadow_lifespan if shadow else None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    ledger = app.state.ledger = Ledger(path)
    app.state.expired = ledger.error_counts().get("outside_window", 0)
    limits = {name: deque() for name in SOURCES}

    @app.exception_handler(sqlite3.Error)
    async def database_unavailable(request, exc):
        return Response(status_code=503)

    @app.middleware("http")
    async def harden(request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        if request.scope["scheme"] == "https":
            response.headers["Strict-Transport-Security"] = "max-age=300"
        return response

    @app.post("/v1/events")
    async def collect(request: Request):
        if request.scope["scheme"] != "https":
            return Response(status_code=400)
        auth = request.headers.getlist("authorization")
        if len(auth) != 1 or not auth[0].isascii():
            return Response(status_code=401, headers={"WWW-Authenticate": "Bearer"})
        matches = [name for name, expected in credentials.items()
                   if hmac.compare_digest(auth[0], expected)]
        if not matches:
            return Response(status_code=401, headers={"WWW-Authenticate": "Bearer"})
        source = matches[0]
        window = limits[source]
        now = time.monotonic()
        while window and window[0] <= now-60:
            window.popleft()
        if len(window) >= 120:
            return Response(status_code=429, headers={"Retry-After": "60"})
        window.append(now)
        if (request.headers.getlist("content-type") != ["application/json"]
                or "content-encoding" in request.headers):
            return Response(status_code=415)
        body = bytearray()
        try:
            async with asyncio.timeout(5):
                async for chunk in request.stream():
                    if len(body) + len(chunk) > MAX_BODY:
                        return Response(status_code=413)
                    body.extend(chunk)
            events = decode_batch(body, source)
        except TimeoutError:
            return Response(status_code=408)
        except (ValueError, RecursionError, OverflowError):
            return Response(status_code=400)
        received = datetime.now(timezone.utc)
        if any(not received-timedelta(days=1) <= stamp <= received+timedelta(seconds=60)
               for _, stamp in events):
            await run_in_threadpool(ledger.rejected, "outside_window")
            app.state.expired += 1
            return Response(status_code=422)
        try:
            await run_in_threadpool(ledger.save, events, received)
        except Conflict:
            await run_in_threadpool(ledger.rejected, "conflict")
            return Response(status_code=409)
        except sqlite3.Error:
            return Response(status_code=503)
        return Response(status_code=204, headers={"X-Batch-SHA256": hashlib.sha256(body).hexdigest(),
                                                  "Cache-Control": "no-store"})

    return app
