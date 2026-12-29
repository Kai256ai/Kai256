import unittest

from global_resonance_grid import (
    AnalysisContext, EpistemicStatus, GlobalResonanceGrid, ModuleStatus,
)
from tools.grg_project_integrations import (
    AIGlassesAdapter, ObservatoryBatchAdapter, build_project_grid,
    project_required_modules, _load,
)


class ProjectIntegrationTests(unittest.TestCase):
    def test_project_grid_registers_all_available_bridges(self):
        grid = build_project_grid()
        registered = dict((module_id, version) for module_id, version in grid.registered_modules())
        self.assertEqual(
            set(registered),
            {
                "continuity_integrity", "mppe", "glitch_360", "ai_glasses",
                "humanity_lens", "global_pattern_observatory",
            },
        )
        self.assertEqual(registered["ai_glasses"], "0.4.0")
        self.assertEqual(registered["humanity_lens"], "0.4.0")

    def test_missing_live_inputs_remain_unknown_not_errors(self):
        grid = build_project_grid()
        report = grid.run(AnalysisContext(
            case_id="integration-case",
            snapshot_id="snapshot-1",
            scope="integration-test",
            required_modules=project_required_modules(),
        ))
        outputs = {item.module_id: item for item in report.module_outputs}
        for module_id in ("continuity_integrity", "mppe", "ai_glasses",
                          "humanity_lens", "global_pattern_observatory"):
            self.assertEqual(outputs[module_id].status, ModuleStatus.UNKNOWN)
        self.assertEqual(outputs["pass_it_forward"].status, ModuleStatus.NOT_CONFIGURED)
        self.assertNotEqual(report.run_status.value, "PARTIAL_ERROR")

    def test_ai_glasses_real_engine_maps_to_grg_observations(self):
        module = _load("modules/ai-glasses/ai_glasses.py", "_test_ai_glasses_for_grg")
        engine = module.AIGlasses(rule_setter="test", decision_authority="test")
        engine.add_evidence(module.EvidenceRef("ev-1", "test", "fixture"))
        engine.add_projection(module.Projection(
            "projection-1", "case-1", "claim-1", module.Space.EXECUTION,
            module.Scale.MICRO, "executed", module.EpistemicStatus.OBSERVED, "ev-1",
        ))
        grid = GlobalResonanceGrid()
        grid.register(AIGlassesAdapter())
        report = grid.run(AnalysisContext(
            "case-1", "snapshot-1", "test",
            inputs={"ai_glasses.engine": engine},
            required_modules=("ai_glasses",),
        ))
        output = next(x for x in report.module_outputs if x.module_id == "ai_glasses")
        self.assertEqual(output.status, ModuleStatus.COMPLETE)
        self.assertEqual(len(output.observations), 1)
        self.assertEqual(output.observations[0].evidence_ids, ("ev-1",))
        self.assertEqual(report.missing_required_modules, ())


    def test_humanity_lens_real_engine_maps_report_to_grg(self):
        module = _load("modules/humanity-lens/humanity_timeline.py", "_test_humanity_lens_for_grg")
        engine = module.HumanityTimeline()
        engine.add_evidence(module.Evidence("ev-h", "fixture", True))
        engine.add_observation(module.Observation(
            "o-decl", "case-h", "claim-h", "participant", module.Perspective.USER,
            module.Stage.DECLARATION, True, "ev-h", "2026-12-01T10:00:00Z", "scope",
        ))
        engine.add_observation(module.Observation(
            "o-now", "case-h", "claim-h", "participant", module.Perspective.USER,
            module.Stage.IMMEDIATE, True, "ev-h", "2026-12-01T11:00:00Z", "scope",
        ))
        engine.add_contribution(module.Contribution(
            "case-h", "participant", module.Perspective.USER, "ev-h",
            contributes=("time",), benefits=("service",), costs=("effort",),
            power="shared", exposure="low",
        ))
        claim = module.Claim("case-h", "claim-h", "scope", "participant", module.Perspective.USER)
        grid = GlobalResonanceGrid()
        from tools.grg_project_integrations import HumanityLensAdapter
        grid.register(HumanityLensAdapter())
        report = grid.run(AnalysisContext(
            "case-h", "snapshot-h", "integration-test",
            inputs={"humanity_lens.engine": engine, "humanity_lens.claims": (claim,)},
            required_modules=("humanity_lens",),
        ))
        output = report.module_outputs[0]
        self.assertEqual(output.status, ModuleStatus.COMPLETE)
        self.assertEqual(output.metadata["consequence_vector"][0]["perspective"], "user")

    def test_observatory_batch_bridge_preserves_observations(self):
        grid = GlobalResonanceGrid()
        grid.register(ObservatoryBatchAdapter())
        observation = __import__("global_resonance_grid").Observation(
            "obs-1", "global_pattern_observatory", "case-1",
            "pattern|scope|time|unit", {"pattern": "co-occurrence"},
            EpistemicStatus.HYPOTHESIS, ("ev-1",),
        )
        report = grid.run(AnalysisContext(
            "case-1", "snapshot-1", "test",
            inputs={"observatory.batch": {
                "observations": (observation,),
                "evidence_ids": ("ev-1",),
                "metadata": {"source_batch": "fixture"},
            }},
            required_modules=("global_pattern_observatory",),
        ))
        output = report.module_outputs[0]
        self.assertEqual(output.status, ModuleStatus.COMPLETE)
        self.assertEqual(output.observations, (observation,))
        self.assertEqual(output.evidence_ids, ("ev-1",))


if __name__ == "__main__":
    unittest.main()
