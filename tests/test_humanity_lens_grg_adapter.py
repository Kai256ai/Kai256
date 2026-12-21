import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "humanity-lens"))

from humanity_timeline import Claim, Evidence, HumanityTimeline, Observation, Perspective, Stage
from global_resonance_grid import AnalysisContext, EpistemicStatus, GlobalResonanceGrid, ModuleStatus
from grg_adapter import HumanityLensAdapter


class HumanityLensGRGAdapterTests(unittest.TestCase):
    def setUp(self):
        self.timeline = HumanityTimeline()
        self.timeline.add_evidence(Evidence("decl", "synthetic:declaration", True))
        self.timeline.add_evidence(Evidence("exec", "synthetic:execution", True))
        self.claim = Claim("case-1", "retention", "population-a", "platform", Perspective.COMPANY)

    def add_observation(self, key, stage, value, day, evidence):
        self.timeline.add_observation(Observation(
            key, "case-1", "retention", "platform", Perspective.COMPANY,
            stage, value, evidence, f"2026-12-{day:02d}T10:00:00Z", "population-a",
        ))

    def context(self):
        return AnalysisContext(
            case_id="case-1", snapshot_id="snapshot-1", scope="population-a",
            required_modules=("humanity_lens",),
            inputs={"humanity.timeline": self.timeline, "humanity.claims": (self.claim,)},
        )

    def test_adapter_runs_real_humanity_timeline_and_preserves_report(self):
        self.add_observation("d", Stage.DECLARATION, True, 1, "decl")
        self.add_observation("x", Stage.IMMEDIATE, False, 2, "exec")
        output = HumanityLensAdapter().analyze(self.context())
        self.assertEqual(output.module_id, "humanity_lens")
        self.assertEqual(output.status, ModuleStatus.COMPLETE)
        self.assertEqual(output.observations[0].value, "NO")
        self.assertEqual(output.observations[0].epistemic_status, EpistemicStatus.INTERPRETATION)
        self.assertEqual(set(output.evidence_ids), {"decl", "exec"})
        self.assertEqual(output.metadata["full_report"]["claims"][0]["verdict"], "NO")

    def test_unknown_remains_unknown(self):
        output = HumanityLensAdapter().analyze(self.context())
        self.assertEqual(output.observations[0].epistemic_status, EpistemicStatus.UNKNOWN)
        self.assertIn("claim:retention:insufficient_visibility", output.unknowns)

    def test_registered_adapter_runs_inside_grid(self):
        self.add_observation("d", Stage.DECLARATION, True, 1, "decl")
        self.add_observation("x", Stage.IMMEDIATE, False, 2, "exec")
        grid = GlobalResonanceGrid()
        grid.register(HumanityLensAdapter())
        report = grid.run(self.context())
        self.assertEqual(report.module_outputs[0].status, ModuleStatus.COMPLETE)
        self.assertEqual(report.module_outputs[0].observations[0].value, "NO")
        self.assertEqual(report.missing_required_modules, ())

    def test_missing_inputs_fail_as_adapter_error(self):
        from global_resonance_grid import AdapterError
        with self.assertRaises(AdapterError):
            HumanityLensAdapter().analyze(AnalysisContext("case-1", "snapshot-1", "scope"))


if __name__ == "__main__":
    unittest.main()
