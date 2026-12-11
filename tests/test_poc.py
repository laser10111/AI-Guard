"""Invariant and regression checks for the M2 experiment."""

import unittest
from dataclasses import replace

from poc.isolation_forest import (FEATURE_NAMES, SEED, Window, baseline, features,
                                  fingerprint, make_split, metrics)


class DataTests(unittest.TestCase):
    def test_reproducibility_and_independent_random_streams(self):
        first = make_split("train", 100)
        self.assertEqual(first, make_split("train", 100))
        self.assertNotEqual(fingerprint(first), fingerprint(make_split("train", 100, 1)))
        self.assertNotEqual(features(first), features(make_split("calibration", 100)))

    def test_train_calibration_test_have_disjoint_ids_and_times(self):
        splits = [make_split("train", 720), make_split("calibration", 240),
                  make_split("test", 600, attack_count=120)]
        for field in ("window_id", "observed_at"):
            sets = [{getattr(row, field) for row in split} for split in splits]
            self.assertEqual([len(s) for s in sets], [720, 240, 600])
            self.assertFalse(sets[0] & sets[1] or sets[0] & sets[2] or sets[1] & sets[2])
        self.assertEqual([sum(row.label for row in split) for split in splits], [0, 0, 120])

    def test_target_metadata_cannot_change_features_or_rules(self):
        row = make_split("train", 1)[0]
        other = replace(row, label=1, scenario="attack", window_id="different")
        self.assertEqual(features([row]), features([other]))
        self.assertEqual(baseline([row]), baseline([other]))
        self.assertEqual(len(features([row])[0]), len(FEATURE_NAMES))

    def test_invalid_generator_input_is_rejected(self):
        cases = [("unknown", 3, SEED, 0), ("train", 0, SEED, 0),
                 ("train", 1001, SEED, 0), ("train", 2, SEED, 1),
                 ("test", 2, SEED, 3), ("test", 2, -1, 0),
                 ("test", True, SEED, 0), ("test", 2, SEED, -1)]
        for case in cases:
            with self.subTest(case=case), self.assertRaises(ValueError):
                make_split(*case)

    def test_invalid_counts_are_rejected(self):
        row = make_split("train", 1)[0]
        for change in ({"attempts": 0}, {"failures": 65}, {"hour": 24},
                       {"distinct_users": 65}, {"label": 2}, {"failures": True}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                replace(row, **change)

    def test_rule_boundaries(self):
        row = Window("id", "synthetic", 19, 4, 1, 6, 0, "boundary")
        self.assertEqual(baseline([row]), [0])
        for change in ({"attempts": 20}, {"failures": 5}, {"hour": 5}):
            self.assertEqual(baseline([replace(row, **change)]), [1])


class MetricTests(unittest.TestCase):
    def test_known_confusion_matrix(self):
        result = metrics([1, 1, 0, 0], [1, 0, 1, 0])
        self.assertEqual(result, {"tp": 1, "fp": 1, "tn": 1, "fn": 1,
                                  "precision": 0.5, "recall": 0.5, "f1": 0.5,
                                  "false_positive_rate": 0.5})

    def test_no_alerts_has_defined_metrics(self):
        result = metrics([0, 1], [0, 0])
        self.assertEqual(result["precision"], 0)
        self.assertEqual(result["recall"], 0)
        self.assertEqual(result["f1"], 0)

    def test_invalid_metrics_input(self):
        for labels, predictions in (([], []), ([1], []), ([2], [1]), ([True], [0])):
            with self.subTest(labels=labels), self.assertRaises(ValueError):
                metrics(labels, predictions)


if __name__ == "__main__":
    unittest.main()
