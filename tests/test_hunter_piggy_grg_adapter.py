import unittest
from types import SimpleNamespace
from global_resonance_grid import AnalysisContext, EpistemicStatus, GlobalResonanceGrid, ModuleStatus
from hunter_piggy_grg_adapter import HunterPiggyAdapter

class FakePipeline:
    def analyze(self, text, question):
        return {
            "threat_assessment": {
                "risk_score": 74,
                "risk_level": "HIGH",
                "confidence": 0.72,
                "signals": [{
                    "name": "manipulative_language", "category": "linguistic",
                    "weight": 28, "confidence": 0.74,
                    "explanation": "Synthetic pressure language marker",
                }],
                "correlations": [{"reason": "Synthetic correlation", "bonus": 10, "signals": ["a", "b"]}],
                "limitations": ["Synthetic fixture only."],
            },
            "pic_levers": [{"code": "PIC-P", "value": 0.6, "confidence": 0.7, "evidence": ["marker"]}],
            "trajectory": {
                "dominant_trajectory": "shadow", "confidence": 0.7,
                "anti_loop_detected": False,
                "growth": {"steps": [0.5, 0.6], "probability": 0.4},
                "shadow": {"steps": [0.5, 0.7], "probability": 0.6},
            },
        }

class HunterPiggyGRGAdapterTests(unittest.TestCase):
    def context(self):
        return AnalysisContext(
            "case-1", "snapshot-1", "institutional-process",
            required_modules=("hunter_piggy",),
            inputs={
                "hunter_piggy.pipeline": FakePipeline(),
                "hunter_piggy.text": "Synthetic test text.",
                "hunter_piggy.evidence_ids": ("source-a",),
            },
        )

    def test_adapter_preserves_signal_and_simulation_semantics(self):
        output = HunterPiggyAdapter().analyze(self.context())
        self.assertEqual(output.module_id, "hunter_piggy")
        self.assertEqual(output.status, ModuleStatus.COMPLETE)
        self.assertEqual(output.evidence_ids, ("source-a",))
        self.assertTrue(any(x.epistemic_status is EpistemicStatus.SIMULATED for x in output.observations))
        self.assertFalse(any(x.comparable for x in output.observations))
        self.assertEqual(output.metadata["confidence_semantics"], "heuristic, not calibrated probability")

    def test_registered_adapter_runs_inside_grid(self):
        grid = GlobalResonanceGrid()
        grid.register(HunterPiggyAdapter())
        report = grid.run(self.context())
        self.assertEqual(report.module_outputs[0].status, ModuleStatus.COMPLETE)
        self.assertEqual(report.missing_required_modules, ())

if __name__ == "__main__":
    unittest.main()
