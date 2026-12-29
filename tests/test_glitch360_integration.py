import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE_DIR = ROOT / "modules" / "humanity-lens"
sys.path.insert(0, str(MODULE_DIR))
sys.path.insert(0, str(ROOT))

from glitch360 import Evidence, FlowKind, Glitch360, MoneyFlow, register_glitch360, ingest_humanity_lens_flows
from global_resonance_grid import AnalysisContext, EpistemicStatus, GlobalResonanceGrid, ModuleStatus, RunStatus
from humanity_timeline import Evidence as HLEvidence, Flow as HLFlow, HumanityTimeline


class Glitch360IntegrationTests(unittest.TestCase):
    def make_engine(self):
        engine = Glitch360()
        engine.add_evidence(Evidence("ev-money", "source://financial-record", verified=True))
        engine.add_evidence(Evidence("ev-cost", "source://cost-record", verified=False))
        engine.add_flow(MoneyFlow("f-money", "case-1", "sponsor", "platform",
            FlowKind.MONEY_IN, "ev-money", amount=5000, currency="EUR"))
        engine.add_flow(MoneyFlow("f-cost", "case-1", "platform", "users",
            FlowKind.COST_TRANSFER, "ev-cost", cost_bearer="users"))
        engine.add_flow(MoneyFlow("f-demand", "case-1", "platform", "users",
            FlowKind.DEMAND_SIGNAL, "ev-cost", meta={"markers": ["lock_in"]}))
        return engine

    def test_native_grg_registration_and_run(self):
        engine = self.make_engine()
        grid = GlobalResonanceGrid()
        adapter = register_glitch360(grid, engine)
        self.assertEqual(adapter.module_id, "glitch360")
        self.assertIn(("glitch360", "0.3.0"), grid.registered_modules())
        report = grid.run(AnalysisContext("case-1", "snapshot-1", "humanity-audit",
            required_modules=("glitch360",)))
        self.assertEqual(report.run_status, RunStatus.INCOMPLETE)
        self.assertEqual(report.missing_required_modules, ())
        output = next(x for x in report.module_outputs if x.module_id == "glitch360")
        self.assertEqual(output.status, ModuleStatus.INCOMPLETE)
        self.assertEqual(output.metadata["report"]["subject"], "case-1")
        self.assertIn("ev-money", output.evidence_ids)
        self.assertTrue(any(x["signal_type"] == "COST_TRANSFER_RECORDED" for x in output.signals))
        self.assertTrue(all(not obs.comparable for obs in output.observations))
        self.assertTrue(any(obs.epistemic_status is EpistemicStatus.HYPOTHESIS for obs in output.observations))

    def test_humanity_lens_to_glitch_to_grg(self):
        timeline = HumanityTimeline()
        timeline.add_evidence(HLEvidence("hl-ev", "source://hl", True))
        timeline.add_flow(HLFlow("hl-flow", "case-2", "user", "platform", "money_in", "hl-ev"))
        engine = Glitch360()
        imported = ingest_humanity_lens_flows(engine, timeline, "case-2", {"money_in": FlowKind.MONEY_IN})
        self.assertEqual(imported["imported_flows"], 1)
        self.assertIsNone(engine.flows["hl-flow"].amount)
        self.assertEqual(engine.flows["hl-flow"].kind, FlowKind.MONEY_IN)
        grid = GlobalResonanceGrid()
        register_glitch360(grid, engine)
        report = grid.run(AnalysisContext("case-2", "snapshot-2", "audit"))
        output = next(x for x in report.module_outputs if x.module_id == "glitch360")
        self.assertIn("hl-ev", output.evidence_ids)
        self.assertIn("hl-flow", output.metadata["report"]["dimensions"]["M"]["missing"]["unknown_amounts"])


    def test_missing_source_records_are_incomplete_not_complete(self):
        grid = GlobalResonanceGrid()
        register_glitch360(grid, Glitch360())
        report = grid.run(AnalysisContext("empty-case", "snapshot-empty", "audit"))
        output = next(x for x in report.module_outputs if x.module_id == "glitch360")
        self.assertEqual(output.status, ModuleStatus.INCOMPLETE)
        self.assertTrue(output.unknowns)
        self.assertIn("no_evidence_ids_registered_for_subject", output.unknowns)

    def test_missing_engine_becomes_grg_module_error(self):
        from glitch360 import Glitch360GRGAdapter
        grid = GlobalResonanceGrid()
        grid.register(Glitch360GRGAdapter())
        report = grid.run(AnalysisContext("case-3", "snapshot-3", "audit",
            required_modules=("glitch360",)))
        output = next(x for x in report.module_outputs if x.module_id == "glitch360")
        self.assertEqual(output.status, ModuleStatus.ERROR)
        self.assertEqual(report.run_status, RunStatus.PARTIAL_ERROR)


if __name__ == "__main__":
    unittest.main(verbosity=2)
