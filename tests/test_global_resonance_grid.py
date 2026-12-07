import time
import unittest
from global_resonance_grid import (
    AdapterConfig, AnalysisContext, CallableModuleAdapter, DecisionEnvelope,
    DecisionOutcome, EpistemicStatus, GlobalResonanceGrid, ModuleOutput,
    ModuleStatus, Observation, PlanningStatus, ResonanceKind, RunStatus,
)


def adapter(mid, fn):
    return CallableModuleAdapter(mid, "test-1", fn)


class GRGv020Tests(unittest.TestCase):
    def test_no_averaging_preserves_distinct_projection_values(self):
        grid = GlobalResonanceGrid()
        a = Observation("a", "a", "s", "claim|scope|time|unit", 1, EpistemicStatus.OBSERVED)
        b = Observation("b", "b", "s", "claim|scope|time|unit", 1.0, EpistemicStatus.OBSERVED)
        c = Observation("c", "c", "s", "claim|scope|time|unit", "1", EpistemicStatus.HYPOTHESIS)
        grid.register(adapter("a", lambda _: ModuleOutput("a", "1", ModuleStatus.COMPLETE, observations=(a,))))
        grid.register(adapter("b", lambda _: ModuleOutput("b", "1", ModuleStatus.COMPLETE, observations=(b,))))
        grid.register(adapter("c", lambda _: ModuleOutput("c", "1", ModuleStatus.COMPLETE, observations=(c,))))
        report = grid.run(AnalysisContext("case", "snap", "scope"))
        self.assertEqual(len(report.divergences), 1)
        self.assertEqual({o.value for o in report.divergences[0].observations}, {1, "1"})
        self.assertEqual(len(report.module_outputs), 3)

    def test_unknown_not_compared(self):
        grid = GlobalResonanceGrid()
        a = Observation("a", "a", "s", "k", "x", EpistemicStatus.UNKNOWN)
        b = Observation("b", "b", "s", "k", "y", EpistemicStatus.OBSERVED)
        grid.register(adapter("a", lambda _: ModuleOutput("a", "1", ModuleStatus.COMPLETE, observations=(a,))))
        grid.register(adapter("b", lambda _: ModuleOutput("b", "1", ModuleStatus.COMPLETE, observations=(b,))))
        self.assertEqual(grid.run(AnalysisContext("c", "s", "x")).divergences, ())

    def test_module_limit(self):
        grid = GlobalResonanceGrid(AdapterConfig(max_modules=1))
        grid.register(adapter("a", lambda _: ModuleOutput("a", "1", ModuleStatus.COMPLETE)))
        with self.assertRaises(ValueError):
            grid.register(adapter("b", lambda _: ModuleOutput("b", "1", ModuleStatus.COMPLETE)))

    def test_observation_budget_marks_report_incomplete_without_silent_truncation(self):
        grid = GlobalResonanceGrid(AdapterConfig(max_observations=1))
        obs = tuple(Observation(str(i), "a", f"s{i}", "k", i, EpistemicStatus.OBSERVED) for i in range(2))
        grid.register(adapter("a", lambda _: ModuleOutput("a", "1", ModuleStatus.COMPLETE, observations=obs)))
        report = grid.run(AnalysisContext("c", "s", "x"))
        self.assertEqual(report.run_status, RunStatus.INCOMPLETE)
        self.assertEqual(len(report.module_outputs[0].observations), 2)
        self.assertTrue(any("OBSERVATION_BUDGET_EXCEEDED" in w for w in report.warnings))
        self.assertEqual(report.divergences, ())

    def test_timeout_does_not_block_other_adapter(self):
        grid = GlobalResonanceGrid(AdapterConfig(timeout_seconds=0.05, max_modules=3))
        grid.register(adapter("slow", lambda _: (time.sleep(0.2), ModuleOutput("slow", "1", ModuleStatus.COMPLETE))[1]))
        grid.register(adapter("fast", lambda _: ModuleOutput("fast", "1", ModuleStatus.COMPLETE)))
        started = time.monotonic()
        report = grid.run(AnalysisContext("c", "s", "x"))
        self.assertLess(time.monotonic() - started, 0.18)
        by_id = {x.module_id: x for x in report.module_outputs}
        self.assertEqual(by_id["slow"].status, ModuleStatus.ERROR)
        self.assertEqual(by_id["fast"].status, ModuleStatus.COMPLETE)
        self.assertTrue(any("TimeoutError" in x for x in by_id["slow"].unknowns))

    def test_undecided_cannot_authorize_planning(self):
        with self.assertRaises(ValueError):
            DecisionEnvelope(DecisionOutcome.UNDECIDED, "gate", True)

    def test_required_error_is_separately_reported(self):
        grid = GlobalResonanceGrid()
        grid.register(adapter("required", lambda _: 1 / 0))
        report = grid.run(AnalysisContext("c", "s", "x", required_modules=("required",)))
        self.assertEqual(report.errored_required_modules, ("required",))
        self.assertEqual(report.run_status, RunStatus.PARTIAL_ERROR)

    def test_shared_evidence_is_candidate_not_corroboration(self):
        grid = GlobalResonanceGrid()
        for mid in ("a", "b"):
            grid.register(adapter(mid, lambda _, m=mid: ModuleOutput(m, "1", ModuleStatus.COMPLETE, evidence_ids=("same-evidence",))))
        report = grid.run(AnalysisContext("c", "s", "x"))
        signals = [x for x in report.resonance_signals if x.kind is ResonanceKind.EVIDENCE_COOCCURRENCE]
        self.assertEqual(len(signals), 1)
        self.assertIn("not independent corroboration", signals[0].note)

    def test_shared_subject_does_not_imply_agreement(self):
        grid = GlobalResonanceGrid()
        for mid, value in (("a", "yes"), ("b", "no")):
            obs = Observation(mid, mid, "same-subject", "k", value, EpistemicStatus.OBSERVED)
            grid.register(adapter(mid, lambda _, m=mid, o=obs: ModuleOutput(m, "1", ModuleStatus.COMPLETE, observations=(o,))))
        report = grid.run(AnalysisContext("c", "s", "x"))
        self.assertTrue(any(x.kind is ResonanceKind.SHARED_SUBJECT for x in report.resonance_signals))
        self.assertEqual(len(report.divergences), 1)

    def test_signal_type_cluster_requires_same_subject_and_explicit_type(self):
        grid = GlobalResonanceGrid()
        for mid in ("a", "b"):
            sig = {"subject_id": "s1", "signal_type": "LINEAGE_GAP", "evidence_ids": [mid + "-e"]}
            grid.register(adapter(mid, lambda _, m=mid, s=sig: ModuleOutput(m, "1", ModuleStatus.COMPLETE, signals=(s,))))
        report = grid.run(AnalysisContext("c", "s", "x"))
        self.assertTrue(any(x.kind is ResonanceKind.SIGNAL_TYPE_CLUSTER for x in report.resonance_signals))

    def test_warning_aggregation_and_json_report(self):
        grid = GlobalResonanceGrid()
        grid.register(adapter("a", lambda _: ModuleOutput("a", "1", ModuleStatus.COMPLETE, warnings=("check source",))))
        report = grid.run(AnalysisContext("c", "s", "x"))
        self.assertIn("a:check source", report.warnings)
        self.assertIn('"resonance_signals"', report.to_json())
        self.assertEqual(report.to_dict()["version"], "0.2.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)

class ProjectionEdgeCaseTests(unittest.TestCase):
    def _report(self, observations):
        grid = GlobalResonanceGrid()
        for module_id, obs in observations:
            grid.register(adapter(module_id, lambda _, m=module_id, o=obs: ModuleOutput(
                m, "1", ModuleStatus.COMPLETE, observations=(o,))))
        return grid.run(AnalysisContext("edge-case", "snapshot", "test"))

    def test_integer_and_float_same_numeric_value_are_not_divergence(self):
        a = Observation("a", "a", "s", "k", 1, EpistemicStatus.OBSERVED)
        b = Observation("b", "b", "s", "k", 1.0, EpistemicStatus.OBSERVED)
        self.assertEqual(self._report((("a", a), ("b", b))).divergences, ())

    def test_boolean_and_integer_remain_distinct(self):
        a = Observation("a", "a", "s", "k", True, EpistemicStatus.OBSERVED)
        b = Observation("b", "b", "s", "k", 1, EpistemicStatus.OBSERVED)
        self.assertEqual(len(self._report((("a", a), ("b", b))).divergences), 1)

    def test_numeric_string_is_not_parsed_as_number(self):
        a = Observation("a", "a", "s", "k", "1", EpistemicStatus.OBSERVED)
        b = Observation("b", "b", "s", "k", 1, EpistemicStatus.OBSERVED)
        self.assertEqual(len(self._report((("a", a), ("b", b))).divergences), 1)

    def test_unresolved_and_non_comparable_observations_are_not_divergences(self):
        a = Observation("a", "a", "s", "k", "left", EpistemicStatus.UNRESOLVED)
        b = Observation("b", "b", "s", "k", "right", EpistemicStatus.OBSERVED)
        c = Observation("c", "c", "s", "k", "third", EpistemicStatus.OBSERVED, comparable=False)
        self.assertEqual(self._report((("a", a), ("b", b), ("c", c))).divergences, ())

    def test_wrong_module_output_identity_is_reported_as_adapter_error(self):
        grid = GlobalResonanceGrid()
        grid.register(adapter("registered", lambda _: ModuleOutput("other", "1", ModuleStatus.COMPLETE)))
        report = grid.run(AnalysisContext("c", "s", "x"))
        self.assertEqual(report.module_outputs[0].status, ModuleStatus.ERROR)
        self.assertIn("module_id does not match", report.module_outputs[0].unknowns[0])

    def test_decision_gate_timeout_blocks_planning(self):
        class SlowGate:
            def decide(self, context, outputs, divergences):
                time.sleep(0.2)
                return DecisionEnvelope(DecisionOutcome.EXPLORE, "slow-gate", True)
        grid = GlobalResonanceGrid(AdapterConfig(timeout_seconds=0.05))
        report = grid.run(AnalysisContext("c", "s", "x", planning_requested=True), decision_gate=SlowGate())
        self.assertEqual(report.decision.outcome, DecisionOutcome.DEFER)
        self.assertEqual(report.planning_status, PlanningStatus.NOT_AUTHORIZED)
        self.assertTrue(any("decision_gate_error:TimeoutError" in w for w in report.warnings))

    def test_scheduler_timeout_is_error_and_not_execution(self):
        class SlowScheduler:
            scheduler_id = "slow-scheduler"
            version = "1"
            def plan(self, context, decision):
                time.sleep(0.2)
                return __import__("global_resonance_grid").SchedulerResult(
                    PlanningStatus.UNKNOWN, self.scheduler_id, self.version)
        class Gate:
            def decide(self, context, outputs, divergences):
                return DecisionEnvelope(DecisionOutcome.EXPLORE, "test-gate", True)
        grid = GlobalResonanceGrid(AdapterConfig(timeout_seconds=0.05))
        report = grid.run(AnalysisContext("c", "s", "x", planning_requested=True),
                          decision_gate=Gate(), scheduler=SlowScheduler())
        self.assertEqual(report.planning_status, PlanningStatus.ERROR)
        self.assertEqual(report.scheduler_result.status, PlanningStatus.ERROR)
        self.assertTrue(any("scheduler_error:TimeoutError" in w for w in report.warnings))
