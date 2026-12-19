import unittest

from grassmann_flow import GrassmannFlowAnalyzer


class GrassmannFlowTests(unittest.TestCase):
    def setUp(self):
        self.analyzer = GrassmannFlowAnalyzer()

    def test_empty_sequence_is_explicitly_insufficient(self):
        result = self.analyzer.analyze_emotional_flow([])
        self.assertEqual(result["data_quality"], "insufficient")
        self.assertEqual(result["valid_sample_count"], 0)

    def test_legacy_text_sequence_uses_marked_heuristic_features(self):
        result = self.analyzer.analyze_emotional_flow([
            {"text": "I am curious", "emotion": "neutral", "intensity": 0.3},
            {"text": "I am excited!", "emotion": "joy", "intensity": 0.8},
            {"text": "I feel focused", "emotion": "joy", "intensity": 0.7},
        ])
        self.assertEqual(result["data_quality"], "heuristic")
        self.assertEqual(result["metric"], "grassmann_projective_flow")
        self.assertIn("not semantic understanding", result["interpretation_limit"])

    def test_explicit_feature_vectors_are_reported_as_explicit(self):
        result = self.analyzer.analyze_emotional_flow([
            {"features": [1, 0, 0], "text": "a"},
            {"features": [0.9, 0.1, 0], "text": "b"},
            {"features": [0.8, 0.2, 0], "text": "c"},
        ])
        self.assertEqual(result["data_quality"], "explicit")
        self.assertEqual(result["valid_sample_count"], 3)
        self.assertGreaterEqual(result["stability"], 0.0)
        self.assertLessEqual(result["stability"], 1.0)

    def test_line_orientation_is_projective(self):
        a = self.analyzer._normalize([1.0, 0.0, 0.0])
        b = self.analyzer._normalize([-1.0, 0.0, 0.0])
        self.assertAlmostEqual(self.analyzer._line_angle(a, b), 0.0)

    def test_zero_vectors_are_not_counted_as_valid(self):
        result = self.analyzer.analyze_emotional_flow([
            {"features": [0, 0, 0]},
            {"features": [1, 0, 0]},
        ])
        self.assertEqual(result["valid_sample_count"], 1)
        self.assertEqual(result["data_quality"], "explicit")

    def test_dimension_mismatch_is_rejected(self):
        with self.assertRaises(ValueError):
            self.analyzer.analyze_emotional_flow([
                {"features": [1, 0, 0]},
                {"features": [1, 0, 0, 0]},
            ])

    def test_legacy_contextual_engine_constructs_and_reads_statement_history(self):
        import importlib.util
        from pathlib import Path
        path = Path(__file__).with_name("praworzadnosc_ai_v2.0.py")
        spec = importlib.util.spec_from_file_location("praworzadnosc_legacy", path)
        module = importlib.util.module_from_spec(spec)
        import sys
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        engine = module.ContextualFreedomEngineEnhanced()
        result = engine.analyze_with_grassmann(
            "A new contextual statement",
            {"emotion": "neutral", "intensity": 0.4},
            [{"statement": "Prior statement", "emotion": "neutral"}],
        )
        self.assertIn("grassmann_analysis", result)
        self.assertEqual(result["grassmann_analysis"]["data_quality"], "heuristic")


if __name__ == "__main__":
    unittest.main()
