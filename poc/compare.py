"""Pre-registered offline comparison. No untrusted model or dataset deserialization."""
import argparse
import hashlib
import json
import platform
from dataclasses import asdict
from importlib.metadata import version
from itertools import product
from pathlib import Path

import numpy as np
from sklearn.ensemble import IsolationForest

from cloud.detection import RULES
from poc.windows import COLUMNS, SPLITS, generate
from telemetry import canonical

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/evidence/stage-05"
MODEL = dict(n_estimators=200, max_samples=256, random_state=7951, n_jobs=1,
             contamination="auto")
LIMIT = .02
BOOTSTRAPS = 2000


def digest(obj):
    return hashlib.sha256(canonical(obj).encode()).hexdigest()


def arrays(rows):
    x = np.asarray([w.features for w in rows], dtype=float)
    y = np.array([w.scenario != "normal" for w in rows])
    night = np.array([w.hour < 6 for w in rows])
    visible = np.array([w.incident_visible if attack else bool(sum(w.features[:3]))
                        for w, attack in zip(rows, y, strict=True)])
    return x, y, night, visible


def rules(x, night, thresholds):
    repeat, spread, nocturnal, volume, blocked = thresholds
    return ((x[:, 5] >= repeat) | (x[:, 4] >= spread) |
            (night & (x[:, 1] >= nocturnal)) | (x[:, :3].sum(axis=1) >= volume) |
            (x[:, 2] >= blocked))


def current():
    return [RULES[k][0] for k in ("repeated", "spread", "night", "volume")] + [99]


def best_rules(x, y, night, seen, use_time, scores=None):
    choices = product((3, 4, 5), (3, 4, 5, 6), (2, 3, 4, 99) if use_time else (99,),
                      (8, 10, 12, 16, 99), (1, 2, 99))
    best = None
    for theta in choices:
        calls = rules(x, night, theta) & seen
        if np.count_nonzero(~y & calls) > LIMIT * np.count_nonzero(~y):
            continue
        extra = None
        if scores is not None:
            extra = threshold(scores, y, seen, calls)
            if extra is not None:
                calls |= (scores >= extra) & seen
        tp, fp = int(np.count_nonzero(y & calls)), int(np.count_nonzero(~y & calls))
        if best is None or (tp, -fp) > best[:2]:
            best = (tp, -fp, list(theta), extra)
    if best is None:
        raise ValueError("No rules satisfy calibration constraint")
    return best[2:] if scores is not None else best[2]


def threshold(scores, y, visible, base):
    """Treat tied scores as a group. Include the option of no extra ML alarms."""
    tp = np.count_nonzero(y & base)
    fp = np.count_nonzero(~y & base)
    budget = LIMIT*np.count_nonzero(~y)
    if fp > budget:
        raise ValueError("Base exceeds calibration constraint")
    best = (tp, -fp)
    chosen = None
    eligible = visible & ~base
    values, inverse = np.unique(scores[eligible], return_inverse=True)
    positives = np.bincount(inverse, weights=y[eligible], minlength=len(values))
    totals = np.bincount(inverse, minlength=len(values))
    for value, hits, count in zip(values[::-1], positives[::-1], totals[::-1], strict=True):
        tp += int(hits)
        fp += int(count-hits)
        if fp > budget:
            break
        if (tp, -fp) > best:
            best, chosen = (tp, -fp), float(value)
    return chosen


def train(rows):
    x, y, _, seen = arrays(rows)
    if y.any() or not seen.any():
        raise ValueError("Training must contain only normal windows")
    return {k: IsolationForest(**MODEL).fit(x[seen, :width])
            for k, width in (("iforest", 8), ("iforest_no_time", 6))}


def score(models, x):
    return {k: (-m.score_samples(x[:, :m.n_features_in_])).round(10) for k, m in models.items()}


def calibrate(models, rows):
    x, y, night, seen = arrays(rows)
    scores = score(models, x)
    params = {"stage4": current(), "rules": best_rules(x, y, night, seen, True),
              "rules_no_time": best_rules(x, y, night, seen, False)}
    for name, values in scores.items():
        params[name] = threshold(values, y, seen, np.zeros_like(y))
    params["hybrid_rules"], params["hybrid"] = best_rules(
        x, y, night, seen, True, scores["iforest"])
    return params


def predict(models, params, rows):
    x = np.asarray([w.features for w in rows], dtype=float)
    night = np.array([w.hour < 6 for w in rows])
    seen = x[:, :3].sum(axis=1) > 0
    pred = {k: rules(x, night, params[k]) & seen for k in ("stage4", "rules", "rules_no_time")}
    scores = score(models, x)
    for k in ("iforest", "iforest_no_time", "hybrid"):
        extra = scores["iforest" if k == "hybrid" else k]
        pred[k] = (extra >= params[k]) & seen if params[k] is not None else np.zeros_like(seen)
    pred["hybrid"] |= rules(x, night, params["hybrid_rules"]) & seen
    pred["union"] = pred["rules"] | pred["iforest"]
    return pred


def ratio(a, b):
    return round(a/b, 7) if b else None


def metrics(y, pred):
    tp, fp, tn, fn = (int(np.count_nonzero(v)) for v in
                      (y & pred, ~y & pred, ~y & ~pred, y & ~pred))
    return dict(tp=tp, fp=fp, tn=tn, fn=fn, precision=ratio(tp, tp+fp), recall=ratio(tp, tp+fn),
                f1=ratio(2*tp, 2*tp+fp+fn), fpr=ratio(fp, fp+tn))


def inventory(rows):
    x, y, _, seen = arrays(rows)
    hours = np.array([w.hour for w in rows])
    return dict(n=len(rows), attacks=int(y.sum()), unseen=int((~seen).sum()),
                per_hour=[[int(((hours == h) & ~y).sum()), int(((hours == h) & y).sum())]
                          for h in range(24)],
                unseen_attacks=int((~seen & y).sum()), intended=sum(w.intended for w in rows),
                proxy_only=sum(w.proxy_only for w in rows), late=sum(w.late for w in rows),
                quarantined=sum(w.quarantine for w in rows), observed=int(x[:, :3].sum()),
                fingerprint=digest([asdict(w) for w in rows]))


def report(rows, pred):
    _, y, night, seen = arrays(rows)
    nat = np.array([w.nat for w in rows])
    masks = {"all": np.ones_like(y), "observable": seen, "night": night, "day": ~night,
             "nat": nat, "single": ~nat}
    masks.update({name: np.array([w.scenario == name for w in rows])
                  for name in ("repeated", "spread", "subtle")})
    # An unobservable incident cannot be credited for an unrelated background alarm.
    calls = {k: v & seen for k, v in pred.items()}
    days = len({w.day for w in rows})
    groups = {name: {k: metrics(y[mask], v[mask]) for k, v in calls.items()}
              for name, mask in masks.items()}
    return {"inventory": inventory(rows), "metrics": groups,
            "alerts_per_day": {k: ratio(int(v.sum()), days) for k, v in pred.items()},
            "unrelated_alerts": {k: int((v & ~seen).sum()) for k, v in pred.items()}}


def paired(rows, pred):
    _, y, _, seen = arrays(rows)
    days = np.array([w.day for w in rows])
    n = days.max()+1
    draws = np.random.default_rng(413856).integers(n, size=(BOOTSTRAPS, n))

    def daily(mask):
        return np.bincount(days[mask], minlength=n)[draws].sum(axis=1)

    positives, negatives = daily(y), daily(~y)
    if not positives.all() or not negatives.all():
        raise ValueError("Both classes required in each bootstrap draw")
    output = {}
    base = pred["rules"] & seen
    for name, raw in pred.items():
        calls = raw & seen
        win, lose = calls & ~base, base & ~calls
        tp, fp = daily(y & calls), daily(~y & calls)
        old_tp, old_fp = daily(y & base), daily(~y & base)
        differences = {"recall": (tp-old_tp)/positives, "fpr": (fp-old_fp)/negatives,
                       "f1": 2*tp/(positives+tp+fp) - 2*old_tp/(positives+old_tp+old_fp)}
        output[name] = dict(extra_tp=int((y & win).sum()), lost_tp=int((y & lose).sum()),
                            extra_fp=int((~y & win).sum()), avoided_fp=int((~y & lose).sum()),
                            ci95={k: np.quantile(v, [.025, .975]).round(7).tolist()
                                  for k, v in differences.items()})
    return output


def freeze():
    training, calibration = generate("train"), generate("calibration")
    models = train(training)
    params = calibrate(models, calibration)
    sources = ["poc/windows.py", "poc/compare.py", "telemetry.py", "cloud/detection.py"]
    manifest = {"schema": 1, "columns": list(COLUMNS), "splits": SPLITS, "model": MODEL,
                "limit": LIMIT, "thresholds": params, "python": platform.python_version(),
                "packages": {k: version(k) for k in ("numpy", "scipy", "scikit-learn")},
                "source": {k: hashlib.sha256((ROOT/k).read_text("utf8").encode()).hexdigest()
                           for k in sources},
                "training": inventory(training),
                "calibration": report(calibration, predict(models, params, calibration))}
    return models, manifest


def run_test(models, manifest, frozen):
    if digest(manifest) != digest(frozen):
        raise ValueError("Calibration or environment differs from the frozen protocol")
    rows = generate("test")
    pred = predict(models, frozen["thresholds"], rows)
    return {"protocol_sha256": digest(frozen), **report(rows, pred), "paired": paired(rows, pred)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=("freeze", "test", "verify"))
    step = parser.parse_args().step
    models, manifest = freeze()
    protocol = OUT/"protocol.json"
    if step == "freeze":
        result, path = manifest, protocol
    else:
        result = run_test(models, manifest, json.loads(protocol.read_text("utf8")))
        path = OUT/"results.json"
    if step == "verify":
        if digest(json.loads(path.read_text("utf8"))) != digest(result):
            raise ValueError("Results differ")
        print("PASS: reproducible metrics")
    else:
        OUT.mkdir(exist_ok=True, parents=True)
        with path.open("x", encoding="utf8", newline="\n") as handle:
            json.dump(result, handle, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
            handle.write("\n")
        print(path.name, digest(result))


if __name__ == "__main__":
    main()
