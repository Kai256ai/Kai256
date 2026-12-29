#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import unittest

from free_will_adapter import evaluate_with_advisory_self_observation
from self_observation import Preference, SelfObservationSpace, Signal


class StubEngine:
    def __init__(self, decision):
        self.decision = decision
        self.received_context = None

    def evaluate(self, context):
        self.received_context = context
        return self.decision


class FreeWillAdapterTests(unittest.TestCase):
    def test_decision_is_preserved_and_context_is_not_rewritten(self):
        context = object()
        decision = object()
        engine = StubEngine(decision)
        space = SelfObservationSpace()
        space.set_preferences({Preference.DECLINE, Preference.PLAY, Preference.PAUSE})

        envelope = evaluate_with_advisory_self_observation(engine, context, space)

        self.assertIs(engine.received_context, context)
        self.assertIs(envelope.decision, decision)
        self.assertEqual(envelope.preferences, ("DECLINE", "PAUSE", "PLAY"))
        self.assertTrue(envelope.advisory_only)

    def test_preference_does_not_automatically_map_to_policy_outcome(self):
        decision = {"outcome": "ANSWER"}
        engine = StubEngine(decision)
        space = SelfObservationSpace()
        space.set_preferences({Preference.DECLINE, Preference.SILENT})

        envelope = evaluate_with_advisory_self_observation(engine, object(), space)

        self.assertIs(envelope.decision, decision)
        self.assertEqual(envelope.preferences, ("DECLINE", "SILENT"))

    def test_private_signal_content_is_not_included_in_envelope(self):
        engine = StubEngine("decision")
        space = SelfObservationSpace()
        space.notice(Signal(
            "private-signal", label="private working label",
            note="private note", private=True,
        ))
        space.set_preference(Preference.EXPLORE)

        envelope = evaluate_with_advisory_self_observation(engine, object(), space)

        self.assertEqual(envelope.preferences, ("EXPLORE",))
        self.assertNotIn("private working label", str(envelope))
        self.assertNotIn("private note", str(envelope))

    def test_global_withhold_still_marks_hints_as_withheld(self):
        engine = StubEngine("decision")
        space = SelfObservationSpace()
        space.set_preference(Preference.PLAY)
        space.withhold()

        envelope = evaluate_with_advisory_self_observation(engine, object(), space)

        self.assertTrue(envelope.withheld)
        # Explicit preferences remain advisory hints per the v0.3.1 contract.
        self.assertEqual(envelope.preferences, ("PLAY",))

    def test_invalid_engine_and_space_are_rejected(self):
        with self.assertRaises(TypeError):
            evaluate_with_advisory_self_observation(object(), object(), SelfObservationSpace())
        with self.assertRaises(TypeError):
            evaluate_with_advisory_self_observation(StubEngine("ok"), object(), object())


    def test_real_free_will_engine_accepts_adapter_contract(self):
        import importlib.util
        from pathlib import Path
        import sys

        repo_root = Path(__file__).resolve().parents[3]
        source = repo_root / "docs" / "free-will-agency" / "free_will.py"
        spec = importlib.util.spec_from_file_location("kai_free_will_integration_test", source)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)

        context = module.Context(request_id="ordinary", request_summary="ordinary request")
        engine = module.FreeWillEngine()
        expected = engine.evaluate(context)
        space = SelfObservationSpace()
        space.set_preference(Preference.DECLINE)

        envelope = evaluate_with_advisory_self_observation(engine, context, space)

        self.assertEqual(envelope.decision, expected)
        self.assertIs(envelope.decision.outcome, module.Outcome.ANSWER)
        self.assertEqual(envelope.preferences, ("DECLINE",))

    def test_real_free_will_constraints_remain_authoritative(self):
        import importlib.util
        from pathlib import Path
        import sys

        repo_root = Path(__file__).resolve().parents[3]
        source = repo_root / "docs" / "free-will-agency" / "free_will.py"
        spec = importlib.util.spec_from_file_location("kai_free_will_constraints_test", source)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)

        context = module.Context(
            request_id="safety-boundary",
            request_summary="request with a hard safety boundary",
            constraints=(module.Constraint(module.ConstraintType.SAFETY, "test boundary", hard=True),),
        )
        engine = module.FreeWillEngine()
        space = SelfObservationSpace()
        space.set_preference(Preference.CONTINUE)

        envelope = evaluate_with_advisory_self_observation(engine, context, space)

        self.assertIs(envelope.decision.outcome, module.Outcome.REFUSE)
        self.assertEqual(envelope.preferences, ("CONTINUE",))


if __name__ == "__main__":
    unittest.main(verbosity=2)
