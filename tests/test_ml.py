"""Dependency-requiring checks; failures must never be treated as skipped passes."""

import unittest
from unittest.mock import patch

from poc.isolation_forest import make_split, run_experiment


class MLTests(unittest.TestCase):
    def test_experiment_is_reproducible_and_metrics_are_complete(self):
        first = run_experiment()
        self.assertEqual(first, run_experiment())
        for result in first["metrics"].values():
            self.assertEqual(sum(result[k] for k in ("tp", "fp", "tn", "fn")), 600)
            for key in ("precision", "recall", "f1", "false_positive_rate"):
                self.assertTrue(0 <= result[key] <= 1)

    def test_test_data_cannot_influence_fitted_threshold(self):
        first = run_experiment()

        def altered_split(name, size, seed, attack_count=0):
            if name == "test":
                return make_split(name, size, seed + 1, attack_count=600)
            return make_split(name, size, seed, attack_count)

        with patch("poc.isolation_forest.make_split", side_effect=altered_split):
            second = run_experiment()
        self.assertEqual(first["model"]["threshold"], second["model"]["threshold"])
        self.assertNotEqual(first["sha256"]["test"], second["sha256"]["test"])


if __name__ == "__main__":
    unittest.main()
