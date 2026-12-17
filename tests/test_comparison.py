"""Offline evaluation checks, independent of the final test partition."""
import asyncio
import json
import secrets
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from uuid import uuid4

import httpx
import numpy as np
import pytest

from cloud.main import create_collector
from edge.export import flush
from edge.proxy import ProxyQueue
from edge.store import HASHER, Store
from poc.compare import current, metrics, predict, rules, run_test, threshold, train
from poc.windows import SPLITS, decisions, edge_outcomes, features, sample, uid
from telemetry import AUTH, SOURCES


def test_separated_populations_and_reproducibility():
    limits = [(datetime.fromisoformat(d), n, seed) for d, n, seed in SPLITS.values()]
    assert len({seed for _, _, seed in limits}) == 3
    for (date, n, _), (next_date, _, _) in zip(limits, limits[1:]):
        assert date + timedelta(days=n, minutes=5) < next_date
    assert len({uid(f"{seed}/0") for _, _, seed in limits}) == 3
    for split in ("train", "calibration"):
        assert sample(split, 0, np.random.default_rng(75)) == sample(split, 0, np.random.default_rng(75))


def test_training_guard_and_label_independence():
    rng = np.random.default_rng(83)
    rows = [sample("train", i, rng) for i in range(350)]
    relabeled = [replace(row, scenario="spread", incident_visible=False, nat=True) for row in rows]
    with pytest.raises(ValueError):
        train(relabeled)
    models = train(rows)
    params = dict(stage4=current(), rules=current(), rules_no_time=current(),
                  iforest=.56, iforest_no_time=.55, hybrid=.59, hybrid_rules=current())
    first, second = predict(models, params, rows), predict(models, params, relabeled)
    assert all(np.array_equal(first[k], second[k]) for k in first)
    with patch("poc.compare.generate", side_effect=AssertionError), pytest.raises(ValueError):
        run_test(models, params, params | {"iforest": .45})


def test_metrics_ties_and_budget():
    y = np.array([True, True, False, False])
    pred = np.array([True, False, True, False])
    assert metrics(y, pred) == dict(tp=1, tn=1, fp=1, fn=1, precision=.5, recall=.5, f1=.5, fpr=.5)
    assert metrics(y, np.zeros_like(y))["precision"] is None
    assert threshold(np.array([.8, .7, .7, .4]), y, np.ones_like(y), np.zeros_like(y)) == .8
    assert threshold(np.ones(4), y, np.ones_like(y), np.zeros_like(y)) is None


def test_profile_and_accounting():
    rng = np.random.default_rng(739)
    spread = [decisions(rng, "spread", False) for _ in range(100)]
    assert all(max([a for a, _ in group].count(t) for t, _ in group) <= 2 for group in spread)
    assert sum(ok for row in spread for _, ok in row) < .1*sum(map(len, spread))
    rows = [sample("calibration", i, rng) for i in range(600)]
    for row in rows:
        assert sum(row.features[:3])+row.proxy_only+row.quarantine+row.late == row.intended
    assert all(any(w.hour < 6 and (w.scenario != "normal") == label for w in rows)
               for label in (True, False))


@pytest.mark.parametrize("targets", [[0]*12, list(range(12))])
def test_simulation_matches_f05_and_ledger(tmp_path, targets):
    store = Store(tmp_path/"auth.db")
    proxy = ProxyQueue(tmp_path/"proxy.db")
    tokens = {name: secrets.token_hex(32) for name in SOURCES}
    collector = create_collector(tmp_path/"cloud.db", tokens)
    expected = [k for _, k in edge_outcomes([(t, False) for t in targets])]
    with patch.object(type(HASHER), "verify", return_value=False):
        for t in targets:
            store.authenticate(f"unknown-{t}", "synthetic", "client", str(uuid4()))
    # Keep the fixture within one completed UTC slot, away from clock boundaries.
    now = datetime.now(timezone.utc)
    start = now.replace(minute=now.minute//5*5, second=0, microsecond=0)-timedelta(minutes=5)
    with store.connect() as db:
        db.execute("UPDATE outbox SET occurred_at=?", (start.isoformat(),))
        store.emit(db, "login_failure", str(uuid4()), peer="client")
        expired = (now-timedelta(hours=26)).isoformat()
        db.execute("UPDATE outbox SET occurred_at=? WHERE rowid=13", (expired,))
    batch = store.events()[:12]
    assert [e["event_type"] for e in batch] == expected

    async def deliver():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=collector),
                                     trust_env=False) as client:
            assert (await flush(client, store, proxy, tokens))[AUTH] == 12
            assert (await flush(client, store, proxy, tokens))[AUTH] == 0
    asyncio.run(deliver())
    assert store.dead_count() == 1
    ledger = collector.state.ledger
    with closing(ledger.connect()) as db:
        stored = [json.loads(r[0]) for r in db.execute("SELECT payload FROM events")]
    assert len(stored) == 12
    # Compare counter snapshots at a simulated on-time cutoff, then delay one.
    snapshot = features(start, [(e, start) for e in stored+stored])
    assert snapshot[:3] == (0, expected.count("login_failure"), expected.count("login_throttled"))
    assert snapshot[3] == len(set(targets))
    assert bool(rules(np.array([snapshot]), np.array([start.hour < 6]), current())[0])
    assert {rule for rule, _ in ledger.recent_alerts()} >= {
        "volume", "repeated" if len(set(targets)) == 1 else "spread"}
    delivery = [(e, start) for e in stored[1:]] + [(stored[0], start+timedelta(minutes=5))]
    assert sum(features(start, delivery)[:3]) == 11
    with pytest.raises(ValueError):
        features(start, [(stored[0], start), (stored[0] | {"subject_id": str(uuid4())}, start)])


def test_first_calibration_day_replayed_through_ledger(tmp_path):
    from cloud.main import Ledger
    from telemetry import validate

    ledger = Ledger(tmp_path/"events.sqlite3")
    rng = np.random.default_rng(SPLITS["calibration"][2])
    expected, ids = 0, set()

    def replay(start, deliveries):
        cutoff = start + timedelta(minutes=5)
        events = [(e, validate(e, AUTH)) for e, arrived in deliveries if arrived < cutoff]
        ids.update(e["event_id"] for e, _ in events)
        if events:
            ledger.save(events, cutoff)

    for i in range(288):
        row = sample("calibration", i, rng, audit=replay)
        expected += bool(rules(np.array([row.features]), np.array([row.hour < 6]), current())[0])
    with closing(ledger.connect()) as db:
        actual = db.execute("SELECT count(DISTINCT peer) FROM alerts").fetchone()[0]
        assert db.execute("SELECT count(*) FROM events").fetchone()[0] == len(ids)
    assert actual == expected > 0
