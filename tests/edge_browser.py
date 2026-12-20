"""Headless Chrome on the disposable Linux runner, with certificate checks enabled."""
import secrets
from contextlib import contextmanager
from datetime import datetime, timezone
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch
import time
from pathlib import Path

import httpx
import uvicorn

from cloud.panel import create_panel
from scripts.panel_fixture import populate

from edge.store import Store

URL = "https://127.0.0.1:8443"
ELEMENT = "element-6066-11e4-a52e-4f735466cecf"


@contextmanager
def panel_server():
    # The disposable runner's certificate also covers localhost. Keep Edge on 127.0.0.1.
    with TemporaryDirectory() as folder, patch("cloud.panel.HOST", "localhost"):
        root = Path(folder)
        populate(root/"events.db", datetime.now(timezone.utc))
        app = create_panel(root/"identity.db", root/"events.db")
        password = secrets.token_urlsafe(24)
        app.state.store.create_user("cloud-operator", password, "admin")
        server = uvicorn.Server(uvicorn.Config(
            app, host="127.0.0.1", port=9446, ssl_certfile="certs/edge-cert.pem",
            ssl_keyfile="certs/edge-key.pem", proxy_headers=False, access_log=False))
        thread = Thread(target=server.run, daemon=True)
        thread.start()
        try:
            until = time.monotonic()+10
            while not server.started:
                if not thread.is_alive() or time.monotonic() > until:
                    raise RuntimeError("Panel did not start")
                time.sleep(.05)
            yield password
        finally:
            server.should_exit = True
            thread.join(10)


def main():
    with httpx.Client(base_url="http://127.0.0.1:9515", trust_env=False, timeout=30) as driver:
        response = driver.post("/session", json={"capabilities": {"alwaysMatch": {
            "browserName": "chrome", "acceptInsecureCerts": False,
            "goog:chromeOptions": {"args": ["--headless", "--no-first-run",
                                             "--disable-background-networking"]}}}})
        response.raise_for_status()
        session = "/session/" + response.json()["value"]["sessionId"]

        def post(path, payload):
            result = driver.post(session + path, json=payload)
            result.raise_for_status()
            return result.json()["value"]

        def element(selector):
            return "/element/" + post("/element", {"using": "css selector",
                                                    "value": selector})[ELEMENT]

        def wait_for_page(path, marker, origin=URL):
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                address = driver.get(session + "/url").json()["value"]
                page = driver.get(session + "/source").json()["value"]
                if address == origin + path and marker in page:
                    return
                time.sleep(0.1)
            raise AssertionError(f"Expected page did not load: {path}")

        try:
            password = secrets.token_urlsafe(24)
            Store(Path("runtime/edge/edge.sqlite3")).create_user("browser-user", password, "user")
            post("/url", {"url": URL + "/login"})
            for field, value in (("username", "browser-user"), ("password", password)):
                post(element(f"input[name={field}]") + "/value", {"text": value})
            post(element("button") + "/click", {})
            wait_for_page("/", "browser-user")
            post(element("button") + "/click", {})
            wait_for_page("/login", 'name="password"')
            post("/url", {"url": URL + "/"})
            wait_for_page("/login", 'name="password"')
            print("Chrome verified certificate, form login and logout")
            with panel_server() as password:
                origin = "https://localhost:9446"
                post("/url", {"url": origin + "/"})
                wait_for_page("/login", 'name="password"', origin)
                for name, value in (("username", "cloud-operator"), ("password", password)):
                    post(element(f"input[name={name}]") + "/value", {"text": value})
                post(element("button") + "/click", {})
                wait_for_page("/", "Isolation Forest", origin)
                for width in (1440, 390):
                    post("/window/rect", {"width": width, "height": 900})
                    assert post("/execute/sync", {"script": """
                        return document.documentElement.scrollWidth <= window.innerWidth &&
                          getComputedStyle(document.querySelector('.grid')).display === 'grid' &&
                          document.querySelectorAll('.chart svg').length === 12;
                    """, "args": []})
                post("/url", {"url": origin + "/?kind=login_failure"})
                wait_for_page("/?kind=login_failure", "dot login_failure", origin)
                post(element(".exit") + "/click", {})
                wait_for_page("/login", 'name="password"', origin)
                post("/url", {"url": origin + "/"})
                wait_for_page("/login", 'name="password"', origin)
                print("PASS: Cloud panel HTTPS, login, responsive layout, filter, logout")
        finally:
            driver.delete(session)


if __name__ == "__main__":
    main()
