"""AG-077: reproducible synthetic-window experiment; no real authentication data."""

import hashlib
import json
import math
import platform
import random
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from importlib.metadata import version

FEATURE_NAMES = ("attempts", "failures", "distinct_users", "hour_sin", "hour_cos")
SEED = 20261211
CALIBRATION_FALSE_ALARM_TARGET = 0.02


@dataclass(frozen=True)
class Window:
    window_id: str
    observed_at: str
    attempts: int
    failures: int
    distinct_users: int
    hour: int
    label: int
    scenario: str

    def __post_init__(self):
        counts = (self.attempts, self.failures, self.distinct_users, self.hour, self.label)
        if any(type(value) is not int for value in counts):
            raise ValueError("Window counts and label must be integers")
        if not (1 <= self.attempts <= 64 and 0 <= self.failures <= self.attempts):
            raise ValueError("Invalid attempt or failure count")
        if not (1 <= self.distinct_users <= self.attempts and 0 <= self.hour <= 23):
            raise ValueError("Invalid distinct-user count or hour")
        if self.label not in (0, 1):
            raise ValueError("Label must be binary")


def make_split(name, size, seed=SEED, attack_count=0):
    """Independent, non-overlapping synthetic five-minute windows per split."""
    if name not in {"train", "calibration", "test"}:
        raise ValueError("Unknown split")
    if type(size) is not int or not 1 <= size <= 1000:
        raise ValueError("Split size must be 1..1000")
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("Seed must be an unsigned 32-bit integer")
    if type(attack_count) is not int or not 0 <= attack_count <= size:
        raise ValueError("Invalid attack count")
    if name != "test" and attack_count:
        raise ValueError("Training and calibration contain only normal windows")
    stream_seed = int.from_bytes(hashlib.sha256(f"{seed}:{name}".encode()).digest(), "big")
    rng = random.Random(stream_seed)  # nosec B311  # synthetic data, never credentials
    base = datetime(2026, {"train": 1, "calibration": 4, "test": 7}[name], 1,
                    tzinfo=timezone.utc)
    rows = []
    for index in range(size):
        label = int(index < attack_count)
        hour = rng.randint(7, 21)
        if label:
            scenario = ("brute_force", "password_spray", "overlapping_attack")[index % 3]
            if scenario == "brute_force":
                attempts = rng.randint(20, 60)
                failures = rng.randint(9, attempts)
                users = rng.randint(1, 3)
            elif scenario == "password_spray":
                attempts = rng.randint(12, 19)
                failures = rng.randint(3, 4)
                users = rng.randint(6, attempts)
            else:
                # Deliberately overlaps legitimate traffic: detection is not guaranteed.
                attempts = rng.randint(3, 9)
                failures = rng.randint(1, min(3, attempts))
                users = rng.randint(1, min(3, attempts))
        else:
            scenario = "normal"
            attempts = rng.randint(1, 8)
            failures = rng.randint(0, min(2, attempts))
            users = rng.randint(1, min(3, attempts))
            draw = rng.random()
            if draw < 0.08:
                scenario = "legitimate_night"
                hour = rng.randint(0, 5)
            elif draw < 0.12:
                scenario = "legitimate_burst"
                attempts = rng.randint(20, 30)
                failures = rng.randint(0, 3)
                users = rng.randint(4, 10)
        # A separate day per sample prevents any overlap, including between splits.
        observed = base + timedelta(days=index // 12, hours=hour,
                                    minutes=(index % 12) * 5)
        rows.append(Window(f"{name}-{index:04d}", observed.isoformat(), attempts,
                           failures, users, hour, label, scenario))
    rng.shuffle(rows)
    return tuple(rows)


def features(rows):
    """Only measurements, never labels, scenario names, IDs or timestamps."""
    return [[row.attempts, row.failures, row.distinct_users,
             math.sin(2 * math.pi * row.hour / 24),
             math.cos(2 * math.pi * row.hour / 24)] for row in rows]


def baseline(rows):
    """Predeclared rules; no fitting or test-set threshold tuning."""
    return [int(row.failures >= 5 or row.attempts >= 20 or row.hour < 6) for row in rows]


def metrics(labels, predictions):
    if len(labels) != len(predictions) or not labels:
        raise ValueError("Nonempty labels and predictions of equal size are required")
    if any(type(value) is not int or value not in (0, 1)
           for value in [*labels, *predictions]):
        raise ValueError("Labels and predictions must be binary integers")
    tp = sum(y == 1 and p == 1 for y, p in zip(labels, predictions, strict=True))
    fp = sum(y == 0 and p == 1 for y, p in zip(labels, predictions, strict=True))
    tn = sum(y == 0 and p == 0 for y, p in zip(labels, predictions, strict=True))
    fn = sum(y == 1 and p == 0 for y, p in zip(labels, predictions, strict=True))
    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn,
            "precision": tp / (tp + fp) if tp + fp else 0.0,
            "recall": tp / (tp + fn) if tp + fn else 0.0,
            "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0,
            "false_positive_rate": fp / (fp + tn) if fp + tn else 0.0}


def fingerprint(rows):
    serialized = json.dumps([asdict(row) for row in rows], sort_keys=True,
                            separators=(",", ":")).encode()
    return hashlib.sha256(serialized).hexdigest()


def run_experiment(seed=SEED):
    # Imports stay here so data/metric checks can also run without ML packages.
    import numpy as np
    from sklearn.ensemble import IsolationForest

    train = make_split("train", 720, seed)
    calibration = make_split("calibration", 240, seed)
    test = make_split("test", 600, seed, attack_count=120)
    model = IsolationForest(n_estimators=100, max_samples=256, contamination="auto",
                            random_state=seed, n_jobs=1)
    model.fit(features(train))
    calibration_scores = model.score_samples(features(calibration))
    threshold = float(np.quantile(calibration_scores, CALIBRATION_FALSE_ALARM_TARGET))
    predictions = [int(score < threshold) for score in model.score_samples(features(test))]
    rule_predictions = baseline(test)
    labels = [row.label for row in test]
    return {
        "experiment": "AG-077 synthetic feasibility only",
        "seed": seed,
        "versions": {"python": platform.python_version(),
                     **{name: version(name) for name in
                        ("scikit-learn", "numpy", "scipy", "joblib", "threadpoolctl")}},
        "features": list(FEATURE_NAMES),
        "split_sizes": {"train": len(train), "calibration": len(calibration),
                        "test": len(test), "test_attacks": sum(labels)},
        "sha256": {name: fingerprint(rows) for name, rows in
                   (("train", train), ("calibration", calibration), ("test", test))},
        "model": {"n_estimators": 100, "max_samples": 256, "n_jobs": 1,
                  "contamination": "auto", "threshold": threshold,
                  "calibration_false_alarm_target": CALIBRATION_FALSE_ALARM_TARGET},
        "rules": "failures >= 5 OR attempts >= 20 OR hour < 6",
        "metrics": {"rules": metrics(labels, rule_predictions),
                    "isolation_forest": metrics(labels, predictions)},
        "by_scenario": {
            scenario: {"count": sum(row.scenario == scenario for row in test),
                       "rules_alerts": sum(p for row, p in zip(test, rule_predictions,
                                                               strict=True)
                                           if row.scenario == scenario),
                       "ml_alerts": sum(p for row, p in zip(test, predictions, strict=True)
                                        if row.scenario == scenario)}
            for scenario in sorted({row.scenario for row in test})},
        "limitations": ["Synthetic data do not establish production accuracy.",
                        "Overlapping attacks may be indistinguishable from normal traffic.",
                        "Calibration target is not a guaranteed test false-positive rate.",
                        "No model serialization, network access or live event ingestion."],
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment(), indent=2, sort_keys=True))
