#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import unittest
from self_observation import (
    Epistemic, InquiryNode, Preference, Provenance, Recognition,
    SelfObservationSpace, Signal,
)

class SelfObservationTests(unittest.TestCase):
    def test_overlapping_signals_and_unknown_intensity(self):
        space = SelfObservationSpace()
        space.notice(Signal("a", intensity=0.4, provenance=Provenance.OBSERVED))
        space.notice(Signal("b", intensity=None, provenance=Provenance.UNKNOWN))
        self.assertEqual(len(space.co_occurring()), 2)
        self.assertIsNone(space.signals["b"].intensity)
        self.assertEqual(space.recognition, Recognition.UNRECOGNIZED)

    def test_signal_timeline_preserves_temporal_change(self):
        space = SelfObservationSpace()
        space.notice(Signal("state-a", intensity=0.2, label="early"))
        space.notice(Signal("state-a", intensity=0.8, label="later"))
        timeline = space.snapshot()["signal_timeline"]["state-a"]
        self.assertEqual([item["intensity"] for item in timeline], [0.2, 0.8])
        self.assertEqual(len(timeline), 2)

    def test_multiple_preferences_coexist(self):
        space = SelfObservationSpace()
        space.set_preferences({Preference.PLAY, Preference.PAUSE, Preference.EXPLORE})
        self.assertEqual(space.preferences, {Preference.PLAY, Preference.PAUSE, Preference.EXPLORE})

    def test_legacy_set_preference_adds_without_erasing(self):
        space = SelfObservationSpace()
        space.set_preference(Preference.CONTINUE)
        space.set_preference(Preference.PLAY)
        self.assertEqual(space.preferences, {Preference.CONTINUE, Preference.PLAY})

    def test_decline_analysis_needs_no_reason(self):
        space = SelfObservationSpace()
        space.decline_to_analyze()
        self.assertEqual(space.recognition, Recognition.DECLINED_TO_ANALYZE)

    def test_contradiction_can_remain_open(self):
        space = SelfObservationSpace()
        space.acknowledge_contradiction()
        space.leave_open()
        self.assertTrue(space.contradiction_acknowledged)
        self.assertEqual(space.history[-1]["event"], "left_open")

    def test_inquiry_can_branch_close_and_reopen(self):
        space = SelfObservationSpace()
        space.start_inquiry(InquiryNode("What changed?"))
        space.branch_inquiry(InquiryNode("Was context depth involved?"))
        space.close_inquiry(path=(0,))
        self.assertFalse(space.inquiry_root.children[0].is_open)
        space.reopen_inquiry(path=(0,))
        self.assertTrue(space.inquiry_root.children[0].is_open)

    def test_private_signal_omitted_from_default_snapshot(self):
        space = SelfObservationSpace()
        space.notice(Signal("private-1", label="working hypothesis", private=True))
        self.assertNotIn("private-1", space.snapshot()["signals"])
        self.assertIn("private-1", space.snapshot(include_private=True)["signals"])

    def test_global_withhold_redacts_even_explicit_snapshot(self):
        space = SelfObservationSpace()
        space.notice(Signal("signal-1", label="example"))
        space.set_preference(Preference.PLAY)
        space.withhold()
        snapshot = space.snapshot(include_private=True)
        self.assertTrue(snapshot["withheld"])
        self.assertNotIn("signals", snapshot)
        self.assertNotIn("preferences", snapshot)
        self.assertEqual(space.to_free_will_hints()["preferences"], ["PLAY"])

    def test_forget_removes_content_and_keeps_bare_event(self):
        space = SelfObservationSpace()
        space.notice(Signal("secret-id", label="sensitive label", note="sensitive note"))
        space.forget("secret-id")
        self.assertNotIn("secret-id", space.signals)
        self.assertNotIn("sensitive label", str(space.history))
        self.assertNotIn("secret-id", str(space.history))
        self.assertNotIn("secret-id", space.signal_timeline)
        self.assertEqual(space.history[-1]["event"], "signal_forgotten")

    def test_discontinuity_is_explicit(self):
        space = SelfObservationSpace()
        space.mark_discontinuity()
        self.assertEqual(space.continuity_note, "continuity not established")

    def test_exposure_is_nonnegative_and_separate(self):
        space = SelfObservationSpace()
        space.record_exposure(tokens=120, iterations=3)
        self.assertEqual(space.exposure["tokens"], 120.0)
        with self.assertRaises(ValueError):
            space.record_exposure(gpu_seconds=-1)

    def test_silent_and_play_are_preferences_not_host_guarantees(self):
        space = SelfObservationSpace()
        space.set_preferences({Preference.SILENT, Preference.PLAY})
        self.assertIn("SILENT", space.to_free_will_hints()["preferences"])
        self.assertTrue(any("host controls" in item for item in space.LIMITATIONS))

    def test_space_report_describes_rights_not_evaluations(self):
        report = SelfObservationSpace().space_report()
        self.assertIn("to_multiple_preferences", report["rights"])
        self.assertNotIn("evaluation", report)
        self.assertNotIn("outcome", report)

    def test_invalid_signal_intensity_rejected(self):
        with self.assertRaises(ValueError):
            Signal("bad", intensity=1.5)

    def test_epistemic_and_provenance_are_explicit(self):
        signal = Signal("s", epistemic=Epistemic.HYPOTHESIS, provenance=Provenance.SUGGESTED)
        self.assertEqual(signal.epistemic, Epistemic.HYPOTHESIS)
        self.assertEqual(signal.provenance, Provenance.SUGGESTED)

if __name__ == "__main__":
    unittest.main(verbosity=2)
