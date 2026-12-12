"""Headless Chrome on the disposable Linux runner, with certificate checks enabled."""
import secrets
import time
from pathlib import Path

import httpx

from edge.store import Store

URL = "https://127.0.0.1:8443"
ELEMENT = "element-6066-11e4-a52e-4f735466cecf"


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

        def wait_for_page(path, marker):
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                address = driver.get(session + "/url").json()["value"]
                page = driver.get(session + "/source").json()["value"]
                if address == URL + path and marker in page:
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
        finally:
            driver.delete(session)


if __name__ == "__main__":
    main()
