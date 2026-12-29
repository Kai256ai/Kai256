import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_DIR = ROOT / "modules" / "ai-glasses"

def load_source(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

ai = load_source("ai_glasses_runtime", MODULE_DIR / "ai_glasses.py")
adapter_module = load_source("ai_glasses_grg_adapter_runtime", MODULE_DIR / "grg_adapter.py")
from global_resonance_grid import AnalysisContext, EpistemicStatus, GlobalResonanceGrid, ModuleStatus

class AIGlassesGRGAdapterTests(unittest.TestCase):
    def setUp(self):
        self.engine = ai.AIGlasses(rule_setter="audit-team", decision_authority="review-board")
        self.engine.add_evidence(ai.EvidenceRef("policy", "document", "policy.md#L1"))
        self.engine.add_evidence(ai.EvidenceRef("log", "operational-log", "log.json#event-7"))
        self.engine.add_projection(ai.Projection(
            "decl", "system-1", "protection", ai.Space.DECLARATION, ai.Scale.BIG,
            "protection is complete", ai.EpistemicStatus.DOCUMENTED, "policy",
        ))
        self.engine.add_projection(ai.Projection(
            "exec", "system-1", "protection", ai.Space.EXECUTION, ai.Scale.MICRO,
            "one filter passed", ai.EpistemicStatus.OBSERVED, "log",
        ))

    def context(self):
        return AnalysisContext(
            "case-1", "snapshot-1", "system-1",
            required_modules=("ai_glasses",),
            inputs={
                "ai_glasses.engine": self.engine,
                "ai_glasses.requests": ({
                    "subject_id": "system-1",
                    "statement": "The declared protection may differ from the execution record.",
                    "cite": ("decl", "exec"),
                },),
            },
        )

    def test_adapter_preserves_hypothesis_and_projection_statuses(self):
        output = adapter_module.AIGlassesAdapter().analyze(self.context())
        self.assertEqual(output.module_id, "ai_glasses")
        self.assertEqual(output.status, ModuleStatus.COMPLETE)
        self.assertEqual(output.evidence_ids, ("log", "policy"))
        self.assertEqual(output.signals[0]["evidence_ids"], ["log", "policy"])
        self.assertEqual({x.epistemic_status for x in output.observations},
                         {EpistemicStatus.DOCUMENTED, EpistemicStatus.OBSERVED})
        self.assertEqual(output.signals[0]["interpretation"]["claim_status"], "hypothesis")

    def test_registered_adapter_runs_inside_grid(self):
        grid = GlobalResonanceGrid()
        grid.register(adapter_module.AIGlassesAdapter())
        report = grid.run(self.context())
        self.assertEqual(report.module_outputs[0].status, ModuleStatus.COMPLETE)
        self.assertEqual(report.missing_required_modules, ())

if __name__ == "__main__":
    unittest.main()
