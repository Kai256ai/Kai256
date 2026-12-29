import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "emergent-expression-observer"))

import unittest

from emergent_expression_observer import (
    EmergentExpressionObserver, Observation, analyze_trajectory,
)


class EmergentExpressionObserverTests(unittest.TestCase):
    def test_detects_relationship_and_deltas(self):
        observations = [
            Observation(0, {"pace": 1, "pause": 2}),
            Observation(1, {"pace": 2, "pause": 4}),
            Observation(2, {"pace": 3, "pause": 6}),
        ]
        report = analyze_trajectory(observations)
        self.assertAlmostEqual(report["relations"]["pace"]["pause"], 1.0)
        self.assertEqual(report["transitions"][0]["delta"], {"pace": 1.0, "pause": 2.0})

    def test_context_is_kept_separate(self):
        observer = EmergentExpressionObserver()
        observer.observe(0, {"pitch": 0.2}, {"scene": "example"})
        report = observer.analyze()
        self.assertEqual(report["feature_names"], ["pitch"])
        self.assertEqual(report["context_trace"], [{"scene": "example"}])

    def test_constant_series_is_unknown_not_zero(self):
        report = analyze_trajectory([
            Observation(0, {"energy": 0.5}),
            Observation(1, {"energy": 0.5}),
        ])
        self.assertIsNone(report["relations"]["energy"]["energy"])

    def test_empty_input_rejected(self):
        with self.assertRaises(ValueError):
            analyze_trajectory([])

    def test_non_finite_feature_rejected(self):
        with self.assertRaises(ValueError):
            Observation(0, {"pitch": float("nan")})


if __name__ == "__main__":
    unittest.main()
