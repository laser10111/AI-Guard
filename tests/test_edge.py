"""Edge regression/security tests, using isolated temporary SQLite files."""
import asyncio
import re
import secrets
import time
from urllib.parse import urlencode

import httpx
import pytest

from edge.main import SESSION_COOKIE, create_app
from edge.store import HASHER, digest

ORIGIN = "https://testserver"


@pytest.fixture
def lab(tmp_path):
    app = create_app(tmp_path / "edge.sqlite3", allowed_hosts=("testserver",))
    credential = secrets.token_urlsafe(18)
    store = app.state.store
    subject = store.create_user("test-user", credential, "user")
    store.create_user("test-admin", credential, "admin")
    return app, store, credential, subject


def client(app, base_url=ORIGIN):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=base_url,
                             follow_redirects=False)


def token_from(response):
    return re.search(r'name="csrf" value="([^"]+)"', response.text).group(1)


async def signin(c, username, credential):
    csrf = token_from(await c.get("/login"))
    return await c.post("/login", data={"username": username, "password": credential,
                                        "csrf": csrf}, headers={"Origin": ORIGIN})


def test_success_hashes_cookie_and_telemetry(lab):
    app, store, credential, subject = lab

    async def scenario():
        async with client(app) as c:
            response = await signin(c, "test-user", credential)
            assert response.status_code == 303
            cookie = c.cookies[SESSION_COOKIE]
            header = response.headers.get_list("set-cookie")[0].lower()
            assert all(flag in header for flag in ("secure", "httponly", "samesite=strict", "path=/"))
            assert "test-user" in (await c.get("/")).text
            with store.connect() as db:
                user = db.execute("SELECT password_hash FROM users WHERE id=?", (subject,)).fetchone()
                session = db.execute("SELECT token_hash FROM sessions").fetchone()
                assert user[0].startswith("$argon2id$")
                assert HASHER.verify(user[0], credential)
                assert session[0] == digest(cookie)
                assert cookie != session[0]
            event = store.events()[0]
            assert event["subject_id"] == subject
            assert event["event_type"] == "login_success"
            assert event["source_type"] == "edge_auth"
            assert all(value not in str(event) for value in (credential, cookie, "test-user"))
    asyncio.run(scenario())


def test_generic_error_no_enumeration(lab):
    app, store, credential, _ = lab

    async def scenario():
        async with client(app) as c:
            wrong = await signin(c, "test-user", credential + "x")
            unknown = await signin(c, "not-existing", credential)
            assert wrong.status_code == unknown.status_code == 401
            assert "Nieprawidłowy login lub hasło." in wrong.text
            assert "Nieprawidłowy login lub hasło." in unknown.text
            assert SESSION_COOKIE not in c.cookies
            assert len(store.events()) == 2
            assert all(e["event_type"] == "login_failure" for e in store.events())
            assert len({e["subject_id"] for e in store.events() if e["subject_id"]}) == 2
    asyncio.run(scenario())


def test_rbac_and_anonymous(lab):
    app, _, credential, _ = lab

    async def scenario():
        async with client(app) as c:
            assert (await c.get("/admin")).status_code == 401
            assert (await c.get("/")).status_code == 303
            assert (await signin(c, "test-user", credential)).status_code == 303
            assert (await c.get("/admin")).status_code == 403
            assert (await signin(c, "test-admin", credential)).status_code == 303
            assert (await c.get("/admin")).status_code == 200
    asyncio.run(scenario())


def test_csrf_origin_and_logout(lab):
    app, store, credential, _ = lab

    async def scenario():
        async with client(app) as c:
            csrf = token_from(await c.get("/login"))
            data = {"username": "test-user", "password": credential, "csrf": csrf}
            assert (await c.post("/login", data=data)).status_code == 403
            assert (await c.post("/login", data=data,
                                 headers={"Origin": "https://untrusted.invalid"})).status_code == 403
            assert (await c.post("/login", data={**data, "csrf": "bad"},
                                 headers={"Origin": ORIGIN})).status_code == 403
            assert not store.events()
            assert (await signin(c, "test-user", credential)).status_code == 303
            old = c.cookies[SESSION_COOKIE]
            logout = {"csrf": token_from(await c.get("/"))}
            assert (await c.post("/logout", data=logout)).status_code == 403
            assert (await c.post("/logout", data={"csrf": "bad"},
                                 headers={"Origin": ORIGIN})).status_code == 403
            assert (await c.post("/logout", data=logout,
                                 headers={"Origin": ORIGIN})).status_code == 303
            assert store.session_user(old) is None
            assert (await c.get("/")).status_code == 303
    asyncio.run(scenario())


def test_rotation_and_expiry(lab):
    app, store, credential, _ = lab

    async def scenario():
        async with client(app) as c:
            assert (await signin(c, "test-user", credential)).status_code == 303
            first = c.cookies[SESSION_COOKIE]
            assert (await signin(c, "test-user", credential)).status_code == 303
            second = c.cookies[SESSION_COOKIE]
            assert first != second and store.session_user(first) is None
            with store.connect() as db:
                db.execute("UPDATE sessions SET expires_at=?", (int(time.time()) - 1,))
            assert (await c.get("/")).status_code == 303
    asyncio.run(scenario())


def test_brute_force_budget_and_forwarded_header(lab):
    app, store, credential, _ = lab

    async def scenario():
        async with client(app) as c:
            for _ in range(5):
                assert (await signin(c, "test-user", credential + "x")).status_code == 401
            c.headers["X-Forwarded-For"] = "192.0.2.100"
            assert (await signin(c, "test-user", credential)).status_code == 429
            assert len(store.events()) == 6
            assert store.events()[-1]["event_type"] == "login_throttled"
    asyncio.run(scenario())


def test_injection_and_form_limits(lab):
    app, store, credential, _ = lab

    async def scenario():
        async with client(app) as c:
            assert (await signin(c, "test-user", "' OR '1'='1")).status_code == 401
            assert (await signin(c, "<script>alert(1)</script>", credential)).status_code == 400
            csrf = token_from(await c.get("/login"))
            headers = {"Origin": ORIGIN, "Content-Type": "application/x-www-form-urlencoded"}
            body = urlencode({"username": "test-user", "password": "x" * 5000, "csrf": csrf})
            assert (await c.post("/login", content=body, headers=headers)).status_code == 400
            dup = urlencode({"username": "test-user", "password": credential, "csrf": csrf}) + \
                "&username=test-admin"
            assert (await c.post("/login", content=dup, headers=headers)).status_code == 400
            assert len(store.events()) == 1
            assert (await signin(c, "test-user", credential)).status_code == 303
    asyncio.run(scenario())


def test_https_host_and_security_headers(lab):
    app, _, _, _ = lab

    async def scenario():
        async with client(app, "http://testserver") as c:
            assert (await c.get("/login")).status_code == 400
        async with client(app) as c:
            response = await c.get("/login")
            assert response.headers["cache-control"] == "no-store"
            assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
            assert response.headers["x-content-type-options"] == "nosniff"
            assert (await c.get("/login", headers={"Host": "invalid.example"})).status_code == 400
    asyncio.run(scenario())


def test_full_outbox_fails_closed(lab, monkeypatch):
    app, store, credential, _ = lab
    monkeypatch.setattr("edge.store.QUEUE_LIMIT", 1)

    async def scenario():
        async with client(app) as c:
            assert (await signin(c, "test-user", credential + "x")).status_code == 401
            assert (await signin(c, "test-user", credential)).status_code == 503
            assert SESSION_COOKIE not in c.cookies
            assert len(store.events()) == 1
    asyncio.run(scenario())


def test_origin_ambiguity_and_non_ascii_identity(lab):
    app, store, credential, _ = lab

    async def scenario():
        async with client(app) as c:
            data = {"username": "test-user", "password": credential,
                    "csrf": token_from(await c.get("/login"))}
            response = await c.post("/login", data=data,
                                    headers=[("Origin", ORIGIN), ("Origin", "null")])
            assert response.status_code == 403
            assert (await signin(c, "Key", credential)).status_code == 400
            assert not store.events()
    asyncio.run(scenario())


def test_busy_verifier_releases_capacity(lab, monkeypatch):
    import threading

    app, store, credential, _ = lab
    ready = threading.Barrier(3)
    release = threading.Event()
    original = store.authenticate

    def held(*args):
        ready.wait(timeout=10)
        if not release.wait(timeout=10):
            raise TimeoutError()
        return original(*args)

    async def scenario():
        async with client(app) as first, client(app) as second, client(app) as third:
            monkeypatch.setattr(store, "authenticate", held)
            tasks = [asyncio.create_task(signin(c, "test-user", credential))
                     for c in (first, second)]
            try:
                await asyncio.to_thread(ready.wait, 10)
                assert (await signin(third, "test-user", credential)).status_code == 503
            finally:
                release.set()
            assert [r.status_code for r in await asyncio.gather(*tasks)] == [303, 303]
            monkeypatch.setattr(store, "authenticate", original)
            assert (await signin(third, "test-user", credential)).status_code == 303
    asyncio.run(scenario())
