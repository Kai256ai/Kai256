#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regression tests for GLITCH 360° v0.3.0."""
import json
import tempfile
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "humanity-lens"))

from glitch360 import (
    AIObservationRecord, Declaration, Epistemic, Evidence, FlowKind,
    Glitch360, GlitchModuleAdapter, MoneyFlow, VerifyLevel,
    load_sessions, save_session,
)

class Glitch360Tests(unittest.TestCase):
    def setUp(self):
        self.g = Glitch360()
        self.g.add_evidence(Evidence("e1", "source://one", verified=True))
        self.g.add_evidence(Evidence("e2", "source://two", verified=False))

    def flow(self, fid, source, target, kind, **kwargs):
        f = MoneyFlow(fid, "case", source, target, kind, "e1", **kwargs)
        self.g.add_flow(f)
        return f

    def test_missing_amount_is_unknown_not_zero(self):
        self.flow("f1", "investor", "platform", FlowKind.MONEY_IN)
        report = self.g.analyze("case")
        self.assertIsNone(report["dimensions"]["M"]["money_in"][0]["amount"])
        self.assertIn("f1", report["dimensions"]["M"]["missing"]["unknown_amounts"])

    def test_bool_amount_rejected(self):
        with self.assertRaises(TypeError):
            MoneyFlow("f", "s", "a", "b", FlowKind.MONEY_IN, "e1", amount=True, currency="EUR")

    def test_nan_rejected(self):
        with self.assertRaises(ValueError):
            MoneyFlow("f", "s", "a", "b", FlowKind.MONEY_IN, "e1", amount=float("nan"), currency="EUR")

    def test_negative_amount_rejected(self):
        with self.assertRaises(ValueError):
            MoneyFlow("f", "s", "a", "b", FlowKind.MONEY_IN, "e1", amount=-1, currency="EUR")

    def test_non_cash_value_has_unit_and_method(self):
        self.flow("data", "users", "platform", FlowKind.DATA, value=12, unit="GB",
                  measurement_status="MEASURED", measurement_note="logged transfer")
        dim = self.g.analyze_dimension_v("case")
        self.assertEqual(dim["flows"][0]["unit"], "GB")
        self.assertEqual(dim["epistemic_status"], Epistemic.OBSERVATION.value)

    def test_money_amount_not_allowed_on_labor(self):
        with self.assertRaises(ValueError):
            MoneyFlow("f", "s", "a", "b", FlowKind.LABOR, "e1", amount=2, currency="EUR")

    def test_meta_defensive_copy(self):
        src = {"markers": ["lock_in"]}
        f = MoneyFlow("f", "s", "a", "b", FlowKind.DEMAND_SIGNAL, "e1", meta=src)
        src["markers"].append("mutated")
        self.assertEqual(f.meta_dict()["markers"], ["lock_in"])

    def test_meta_rejects_nan(self):
        with self.assertRaises(ValueError):
            MoneyFlow("f", "s", "a", "b", FlowKind.OTHER, "e1", meta={"x": float("nan")})

    def test_duplicate_ids_rejected(self):
        self.flow("f1", "a", "b", FlowKind.MONEY_IN)
        with self.assertRaises(ValueError):
            self.flow("f1", "a", "b", FlowKind.MONEY_IN)

    def test_orphan_evidence_rejected(self):
        with self.assertRaises(ValueError):
            self.g.add_flow(MoneyFlow("f", "s", "a", "b", FlowKind.MONEY_IN, "missing"))

    def test_chains_edges_retain_kind_and_depth_counts_edges(self):
        self.flow("f1", "A", "B", FlowKind.MONEY_IN)
        self.flow("f2", "B", "C", FlowKind.COST_TRANSFER)
        paths = self.g.chains("case", max_depth=1)
        self.assertTrue(any(p["nodes"] == ["A", "B"] for p in paths))
        self.assertFalse(any(p["nodes"] == ["A", "B", "C"] for p in paths))
        two = self.g.chains("case", max_depth=2)
        path = next(p for p in two if p["nodes"] == ["A", "B", "C"])
        self.assertEqual(path["edges"][1]["kind"], "COST_TRANSFER")

    def test_chains_global_budget(self):
        for i in range(8):
            self.flow(f"f{i}", f"S{i}", f"T{i}", FlowKind.OTHER)
        self.assertLessEqual(len(self.g.chains("case", max_paths=3)), 3)

    def test_cycles_do_not_repeat_nodes(self):
        self.flow("ab", "A", "B", FlowKind.OTHER)
        self.flow("ba", "B", "A", FlowKind.OTHER)
        self.assertFalse(any(p["nodes"][0] == p["nodes"][-1] for p in self.g.chains("case")))

    def test_unscoped_declaration_is_not_false_gap(self):
        self.g.add_declaration(Declaration("d", "case", "platform", "We help everyone", "e2"))
        report = self.g.analyze("case")
        item = report["declaration_comparison"][0]
        self.assertTrue(item["unscoped"])
        self.assertIsNone(item["gap"])
        self.assertTrue(any(s["code"] == "UNSCOPED_DECLARATION_SIGNAL" for s in report["signals"]))

    def test_scoped_declaration_gap_is_hypothesis(self):
        self.g.add_declaration(Declaration("d", "case", "platform", "Value returned", "e2",
                                           (FlowKind.VALUE_CAPTURE,)))
        report = self.g.analyze("case")
        item = report["declaration_comparison"][0]
        self.assertTrue(item["gap"])
        self.assertEqual(item["epistemic_status"], Epistemic.HYPOTHESIS.value)

    def test_ai_observations_are_subject_scoped_plus_global(self):
        def rec(rid, subject):
            return AIObservationRecord(rid, "Model", "1", "2026-12-22T10:00:00Z",
                "question", ("source://x",), "sha256:abc", "interpret", subject=subject)
        self.g.add_ai_observation(rec("global", None))
        self.g.add_ai_observation(rec("case", "case"))
        self.g.add_ai_observation(rec("other", "other"))
        self.assertEqual({x["record_id"] for x in self.g.observations_for("case")},
                         {"global", "case"})

    def test_cost_transfer_and_value_extraction_signals(self):
        self.flow("money", "investor", "platform", FlowKind.MONEY_IN, amount=10, currency="EUR")
        self.flow("cost", "platform", "users", FlowKind.COST_TRANSFER, cost_bearer="users")
        codes = {x["code"] for x in self.g.analyze("case")["signals"]}
        self.assertIn("COST_TRANSFER_RECORDED", codes)
        self.assertIn("VALUE_EXTRACTION_PATTERN", codes)

    def test_demand_markers_are_hypotheses(self):
        self.flow("demand", "platform", "users", FlowKind.DEMAND_SIGNAL,
                  meta={"markers": ["lock_in", "dark_pattern"]})
        signal = next(s for s in self.g.analyze("case")["signals"]
                      if s["code"] == "DEMAND_ENGINEERING_HYPOTHESIS")
        self.assertEqual(signal["epistemic_status"], Epistemic.HYPOTHESIS.value)

    def test_contradicted_flow_signal(self):
        self.flow("f", "a", "b", FlowKind.MONEY_IN, verify_level=VerifyLevel.CONTRADICTED)
        self.assertIn("CONTRADICTED_FLOW_DETECTED",
                      {s["code"] for s in self.g.analyze("case")["signals"]})

    def test_subject_counts_are_isolated(self):
        self.flow("f1", "a", "b", FlowKind.MONEY_IN)
        other = MoneyFlow("f2", "other", "a", "b", FlowKind.MONEY_IN, "e2")
        self.g.add_flow(other)
        self.assertEqual(self.g.analyze("case")["counts"]["flows"], 1)

    def test_jsonl_roundtrip_and_hash_chain(self):
        record = AIObservationRecord("r1", "Model", "1", "2026-12-22T10:00:00Z",
            "q", ("source://x",), "sha256:abc", "interpret", subject="case")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "observatory.jsonl"
            save_session(path, record)
            loaded = load_sessions(path)
            self.assertEqual(loaded[0].record_id, "r1")
            save_session(path, record)
            self.assertEqual(len(load_sessions(path)), 2)

    def test_jsonl_tampering_detected(self):
        record = AIObservationRecord("r1", "Model", "1", "2026-12-22T10:00:00Z",
            "q", (), "sha256:abc", "interpret")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.jsonl"
            save_session(path, record)
            raw = path.read_text().replace('"question": "q"', '"question": "changed"')
            path.write_text(raw)
            with self.assertRaises(ValueError):
                load_sessions(path)

    def test_self_check(self):
        self.flow("f", "a", "b", FlowKind.MONEY_IN)
        self.assertTrue(self.g.self_check())

    def test_adapter_registers_and_runs_through_real_grg_contract(self):
        from global_resonance_grid import AnalysisContext, GlobalResonanceGrid, ModuleOutput, ModuleStatus
        grid = GlobalResonanceGrid()
        grid.register(GlitchModuleAdapter(self.g))
        self.assertIn(("glitch_360", "0.3.0"), grid.registered_modules())
        context = AnalysisContext(case_id="case", snapshot_id="snap", scope="integration-test", required_modules=("glitch_360",))
        report = grid.run(context)
        outputs = [o for o in report.module_outputs if o.module_id == "glitch_360"]
        self.assertEqual(len(outputs), 1)
        self.assertIsInstance(outputs[0], ModuleOutput)
        self.assertEqual(outputs[0].status, ModuleStatus.INCOMPLETE)
        self.assertTrue(outputs[0].unknowns)
        self.assertEqual(report.missing_required_modules, ())

if __name__ == "__main__":
    unittest.main()