"""Stage 5 integration. Private disposable files, synthetic ASGI requests only."""
import asyncio
import hashlib
import json
import secrets
from contextlib import closing
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
from uuid import uuid4

import httpx
import numpy as np
import pytest

from cloud import shadow
from cloud.main import Ledger, create_collector
from scripts.demo_shadow import START, batch, demo
from telemetry import AUTH, SOURCES, canonical, validate

END = START + timedelta(minutes=5)


def insert(ledger, data, at):
    ledger.save([(e, validate(e, AUTH)) for e in data], at)


def test_real_model_through_collector(tmp_path):
    result, alerts = asyncio.run(demo(tmp_path / "demo.db"))
    assert result == dict(status="ok", model="iforest-19777b75", end_utc=END.isoformat(),
                          clients=2, unusual=1, late=0, skew=0)
    assert [rule for rule, _ in alerts] == ["repeated"]


def test_window_isolation_and_snapshot(tmp_path):
    ledger = Ledger(tmp_path / "data.db")
    data = batch()
    insert(ledger, data, END - timedelta(microseconds=1))
    insert(ledger, data, END)
    insert(ledger, batch()[:1], END)
    insert(ledger, batch()[2:3], START)
    insert(ledger, [batch()[0] | {"occurred_at": END.isoformat()}], END)
    insert(ledger, [batch()[0] | {"occurred_at": (START-timedelta(seconds=1)).isoformat()}], START)
    model = Mock()
    model.score_samples.return_value = np.array([-.7, -.1])
    summary = shadow.evaluate(ledger.path, (model, .7), END)
    assert (summary["late"], summary["skew"], summary["clients"], summary["unusual"]) == (1, 1, 2, 1)
    matrix = model.score_samples.call_args.args[0]
    assert sorted(row[:6].tolist() for row in matrix) == [[0, 5, 3, 1, 1, 5], [1, 0, 0, 1, 0, 0]]
    assert not any(e["subject_id"] in json.dumps(summary) for e in data)
    with pytest.raises(ValueError):
        shadow.evaluate(ledger.path, (model, .7), END+timedelta(seconds=1))


def test_empty_and_capacity(tmp_path, monkeypatch):
    ledger = Ledger(tmp_path / "cap.db")
    assert shadow.evaluate(ledger.path, None, END)["clients"] == 0
    data = batch()
    insert(ledger, data, END-timedelta(seconds=1))
    before = ledger.recent_alerts()
    monkeypatch.setattr(shadow, "MAX_PEERS", 1)
    assert shadow.evaluate(ledger.path, None, END)["status"] == "peer_limit"
    monkeypatch.setattr(shadow, "MAX_SIGNALS", 8)
    assert shadow.evaluate(ledger.path, None, END)["status"] == "signal_limit"
    assert ledger.recent_alerts() == before


def test_untrusted_training_manifest(tmp_path, monkeypatch):
    from poc import compare
    monkeypatch.setattr(compare, "OUT", tmp_path)
    (tmp_path / "protocol.json").write_text('{"thresholds": {"iforest": 0}}', encoding="utf8")
    with patch("poc.windows.generate", side_effect=AssertionError), pytest.raises(ValueError):
        shadow.load_model()


@pytest.mark.parametrize("fail_load", [False, True])
def test_failure_does_not_change_api(tmp_path, fail_load, caplog, capsys):
    tokens = {name: secrets.token_hex(32) for name in SOURCES}
    app = create_collector(tmp_path / "events.db", tokens, shadow=True)
    data = batch()
    body = canonical(data).encode()
    secret = str(uuid4())
    failed = RuntimeError(secret)

    async def scenario():
        async with app.router.lifespan_context(app):
            async with asyncio.timeout(5):
                while app.state.shadow["status"] == "starting":
                    await asyncio.sleep(.01)
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                         base_url="https://localhost", trust_env=False) as client:
                headers = {"Content-Type": "application/json"}
                assert (await client.post("/v1/events", headers=headers, content=body)).status_code == 401
                headers["Authorization"] = "Bearer " + tokens[AUTH]
                assert (await client.get("/v1/shadow", headers=headers)).status_code == 404
                responses = await asyncio.gather(*[
                    client.post("/v1/events", headers=headers, content=body) for _ in range(4)])
                for r in responses:
                    assert r.status_code == 204 and not r.content
                    assert r.headers["x-batch-sha256"] == hashlib.sha256(body).hexdigest()

    with (patch("cloud.main.datetime") as api, patch("cloud.shadow.datetime", wraps=datetime) as clock,
          patch("cloud.shadow.load_model", side_effect=failed if fail_load else None),
          patch("cloud.shadow.evaluate", side_effect=failed)):
        api.now.return_value = END-timedelta(seconds=1)
        clock.now.return_value = END+timedelta(seconds=6)
        asyncio.run(scenario())
    expected = "model_unavailable" if fail_load else "evaluation_failed"
    assert app.state.shadow["status"] == expected
    assert secret not in caplog.text + capsys.readouterr().out
    assert len(app.state.ledger.recent_alerts()) == 1
    with closing(app.state.ledger.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 9


def test_no_worker_by_default(tmp_path):
    app = create_collector(tmp_path / "events.db", {s: secrets.token_hex(32) for s in SOURCES})

    async def scenario():
        async with app.router.lifespan_context(app):
            assert not hasattr(app.state, "shadow")

    asyncio.run(scenario())


def test_console_failure_keeps_observer_running(tmp_path):
    app = create_collector(tmp_path / "log.db", {s: secrets.token_hex(32) for s in SOURCES},
                           shadow=True)

    async def scenario():
        async with app.router.lifespan_context(app):
            async with asyncio.timeout(3):
                while app.state.shadow.get("output") != "unavailable":
                    await asyncio.sleep(.01)

    with (patch("cloud.shadow.load_model"), patch("cloud.shadow.datetime", wraps=datetime) as clock,
          patch("cloud.shadow.print", side_effect=BrokenPipeError)):
        clock.now.return_value = END + timedelta(seconds=10)
        asyncio.run(scenario())
    assert app.state.shadow["status"] == "ok"


def test_full_capacity_and_overflow(tmp_path):
    ledger = Ledger(tmp_path / "full.db")
    data = []
    for _ in range(shadow.MAX_PEERS):
        data.extend(batch()[1:])
    assert len(data) == shadow.MAX_SIGNALS
    insert(ledger, data, END-timedelta(seconds=1))
    model = Mock()
    model.score_samples.return_value = np.full(shadow.MAX_PEERS, -.3)
    result = shadow.evaluate(ledger.path, (model, .7), END)
    assert result["clients"] == shadow.MAX_PEERS and result["unusual"] == 0
    insert(ledger, batch()[:1], END-timedelta(seconds=1))
    assert shadow.evaluate(ledger.path, (model, .7), END)["status"] == "signal_limit"
    assert model.score_samples.call_count == 1
