"""Optional local observer. No HTTP output, online learning or alert writes."""
import asyncio
import hashlib
import json
import logging
import sqlite3
from collections import defaultdict
from contextlib import closing
from datetime import datetime, timedelta, timezone
from importlib.metadata import version

from telemetry import AUTH, require, validate

PROTOCOL = "19777b75cd1c3810f292ee6d27f429dc73ce9b7012b6930f60ca271bed04cf1d"
MAX_SIGNALS = 4096
MAX_PEERS = 512
LOG = logging.getLogger("ai_guard.shadow")


def load_model():
    """Only trusted code and the frozen synthetic training split can train the observer."""
    from sklearn.ensemble import IsolationForest

    from poc import compare
    from poc.windows import generate

    protocol = json.loads((compare.OUT / "protocol.json").read_text("utf8"))
    require(compare.digest(protocol) == PROTOCOL)
    for name, expected in protocol["source"].items():
        source = (compare.ROOT / name).read_text("utf8").encode()
        require(hashlib.sha256(source).hexdigest() == expected)
    for name, expected in protocol["packages"].items():
        require(version(name) == expected)
    rows = generate("train")
    require(compare.inventory(rows) == protocol["training"])
    x, y, _, seen = compare.arrays(rows)
    require(not y.any() and seen.any())
    model = IsolationForest(**protocol["model"]).fit(x[seen])
    return model, protocol["thresholds"]["iforest"]


def closed_end(now):
    require(now.tzinfo == timezone.utc)
    return now.replace(minute=now.minute // 5 * 5, second=0, microsecond=0)


def evaluate(path, detector, end):
    """One consistent, bounded snapshot. Never hold the database open during inference."""
    import numpy as np

    from poc.windows import INTERVAL, features

    require(end == closed_end(end))
    start = end - INTERVAL
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=.25)) as db:
        records = db.execute("""
            SELECT e.payload, e.received_at FROM login_signals s INDEXED BY by_signal_stamp
            CROSS JOIN events e ON e.source_id=? AND e.event_id=s.id
            WHERE s.stamp>=? AND s.stamp<? LIMIT ?
        """, (AUTH, start.isoformat(), end.isoformat(), MAX_SIGNALS+1)).fetchall()
    result = {"end_utc": end.isoformat(), "model": "iforest-" + PROTOCOL[:8]}
    if len(records) > MAX_SIGNALS:
        return dict(result, status="signal_limit")
    groups = defaultdict(list)
    late = skew = 0
    for raw, received in records:
        event = json.loads(raw)
        instant = validate(event, AUTH)
        arrival = datetime.fromisoformat(received)
        if arrival >= end:
            late += 1
        elif arrival < instant:
            skew += 1
        else:
            peer = event["attributes"]["peer_id"]
            groups[peer].append((event, arrival))
            if len(groups) > MAX_PEERS:
                return dict(result, status="peer_limit")
    hits = 0
    if groups:
        matrix = np.asarray([features(start, batch) for batch in groups.values()], dtype=float)
        model, threshold = detector
        scores = (-model.score_samples(matrix)).round(10)
        require(np.isfinite(scores).all())
        hits = int(np.count_nonzero(scores >= threshold))
    return dict(result, status="ok", clients=len(groups), unusual=hits, late=late, skew=skew)


def publish(result):
    print("AI Guard ML", json.dumps(result, sort_keys=True), flush=True)


async def observe(app):
    """One worker per lab instance, independent of request and ingestion rates."""
    try:
        detector = await asyncio.to_thread(load_model)
    except Exception:
        # Keep ingestion available and exception details out of operational logs.
        app.state.shadow = {"status": "model_unavailable"}
        LOG.error("Shadow model unavailable. Check protocol, sources and dependencies.")
        return
    last = None
    while True:
        now = datetime.now(timezone.utc)
        end = closed_end(now)
        if (last is None or end > last) and now >= end + timedelta(seconds=5):
            try:
                result = await asyncio.to_thread(evaluate, app.state.ledger.path, detector, end)
            except Exception:
                result = {"end_utc": end.isoformat(), "status": "evaluation_failed"}
            last = end
            try:
                await asyncio.to_thread(publish, result)
            except (OSError, ValueError):
                result["output"] = "unavailable"
            app.state.shadow = result
        await asyncio.sleep(5)
