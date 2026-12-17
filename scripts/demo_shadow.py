"""Offline demonstration through ASGI. No sockets, real identities or host clock changes."""
import asyncio
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

import httpx

from cloud.main import create_collector
from telemetry import AUTH, LOGIN, SOURCES

START = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)


def batch():
    events = []
    for kinds in (["login_success"], ["login_failure"] * 5 + ["login_throttled"] * 3):
        target, peer = str(uuid4()), str(uuid4())
        for i, kind in enumerate(kinds):
            events.append({
                "source_id": AUTH, "source_type": SOURCES[AUTH], "schema_version": 2,
                "event_type": kind, "event_id": str(uuid4()), "request_id": str(uuid4()),
                "occurred_at": (START + timedelta(seconds=i)).isoformat(), "subject_id": target,
                "attributes": {"peer_id": peer, "result_code": LOGIN[kind]},
            })
    return events


async def demo(path):
    tokens = {name: secrets.token_hex(32) for name in SOURCES}
    app = create_collector(path, tokens, shadow=True)
    data = batch()
    headers = {"Authorization": "Bearer " + tokens[AUTH]}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                 base_url="https://localhost", trust_env=False) as client:
        with patch("cloud.main.datetime") as clock:
            clock.now.return_value = START + timedelta(minutes=2)
            result = await client.post("/v1/events", headers=headers, json=data)
            result.raise_for_status()
    print("Cloud przyjął 9 fikcyjnych zdarzeń od 2 klientów. Trwa przygotowanie modelu.",
          flush=True)
    with patch("cloud.shadow.datetime", wraps=datetime) as clock:
        clock.now.return_value = START + timedelta(minutes=5, seconds=10)
        async with app.router.lifespan_context(app):
            async with asyncio.timeout(90):
                while app.state.shadow["status"] == "starting":
                    await asyncio.sleep(.05)
            summary = app.state.shadow
    if summary["status"] != "ok":
        raise RuntimeError(summary["status"])
    alerts = app.state.ledger.recent_alerts()
    print(f"Liczba alertów reguł wynosi {len(alerts)}. "
          f"Isolation Forest oznaczył {summary['unusual']} z {summary['clients']} okien jako nietypowe.")
    print("Wynik ML służy wyłącznie do porównania. Pokaz nie blokuje kont.")
    return summary, alerts


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        asyncio.run(demo(Path(folder) / "demo.sqlite3"))
