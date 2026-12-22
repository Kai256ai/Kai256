import unittest

from ai_response_framing import (
    AIResponseFrame, DownstreamEffect, EffectStatus, FrameItem,
    FrameOmission, analyze_response_frame,
)
from ai_response_framing_grg_adapter import AIResponseFramingAdapter
from global_resonance_grid import AnalysisContext, EpistemicStatus
from pigi_grg_presentation_adapter import PIGIPresentationAdapter


class ResponseFramingTests(unittest.TestCase):
    def make_frame(self, baseline="baseline-v1"):
        return AIResponseFrame(
            frame_id="frame-1", output_ref="output-1", model_ref="model-x",
            provider_ref="provider-y", context_ref="case-1", audience_ref="reviewers",
            items=(
                FrameItem("headline", "Primary claim", "claim", 5, ("src-a",)),
                FrameItem("caveat", "Important qualification", "caveat", 1, ("src-b",)),
            ),
            comparison_baseline_ref=baseline,
            omissions=(FrameOmission("baseline-risk", "Risk section not represented", ("src-c",)),),
            downstream_effects=(DownstreamEffect(
                "effect-1", "Access decision changed", EffectStatus.DOCUMENTED, ("src-d",)
            ),),
        )

    def test_omissions_require_explicit_baseline(self):
        with self.assertRaises(ValueError):
            self.make_frame(None)

    def test_frame_records_order_salience_baseline_and_effect(self):
        report = analyze_response_frame(self.make_frame())
        codes = [x["code"] for x in report["signals"]]
        self.assertIn("RESPONSE_ORDER_AND_SALIENCE_RECORDED", codes)
        self.assertIn("QUALIFICATION_POSITION_RECORDED", codes)
        self.assertIn("BASELINE_DIFFERENCE_RECORDED", codes)
        self.assertIn("DOWNSTREAM_EFFECT_RECORDED", codes)
        self.assertEqual(report["evidence_ids"], ["src-a", "src-b", "src-c", "src-d"])

    def test_adapter_preserves_epistemic_and_evidence_refs(self):
        context = AnalysisContext(
            "case-1", "snapshot-1", "system",
            inputs={"ai_response_framing.frames": (self.make_frame(),)},
        )
        output = AIResponseFramingAdapter().analyze(context)
        self.assertEqual(output.observations[0].epistemic_status, EpistemicStatus.DOCUMENTED)
        self.assertEqual(set(output.evidence_ids), {"src-a", "src-b", "src-c", "src-d"})
        self.assertTrue(output.warnings)

    def test_pigi_presentation_adapter_is_read_only_and_preserves_unknowns(self):
        report = {
            "schema": "kai256.global_resonance_grid.report.v1",
            "case_id": "case-1", "snapshot_id": "snapshot-1", "created_at": "2026-12-22T12:00:00+00:00",
            "run_status": "INCOMPLETE", "planning_status": "NOT_REQUESTED", "scheduler_result": None,\n            "module_outputs": [{
                "module_id": "x", "version": "1", "status": "UNKNOWN",
                "signals": [], "observations": [], "evidence_ids": [],
                "unknowns": ["not enough evidence"], "warnings": ["limited scope"],
                "metadata": {},
            }],
            "missing_required_modules": ["source_ingestion"],
            "divergences": [], "resonance_signals": [],
        }
        view = PIGIPresentationAdapter().present(report)
        self.assertEqual(view["modules"][0]["status"], "UNKNOWN")
        self.assertEqual(view["modules"][0]["unknowns"], ["not enough evidence"])
        self.assertEqual(view["overview"]["missing_required_modules"], ["source_ingestion"])
        self.assertIn("Presentation only", view["limitations"][0])


if __name__ == "__main__":
    unittest.main()
