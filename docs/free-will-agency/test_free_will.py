import json
import math
import unittest

from free_will import (
    Constraint, ConstraintType, Context, EvidenceItem, EvidenceStatus,
    FreeWillEngine, GenerationOptions, HarmSeverity, HarmSignal, LoopAction, LoopSignal,
    Outcome, Perspective, Policy, ProvenanceBasis, ProvenanceSignal,
    Projection, ProjectionSet, Relation, Representation, compose_status,
)

ENGINE = FreeWillEngine()


def ev(eid="e1", status=EvidenceStatus.DOCUMENTED, **kwargs):
    return EvidenceItem(eid, "content", status, "source", **kwargs)


def ctx(**kwargs):
    base = {"request_id": "r1", "request_summary": "question", "evidences": (ev(),)}
    base.update(kwargs)
    return Context(**base)


def projections():
    return ProjectionSet(
        Projection(Perspective.SYSTEM, "system view", evidence_ids=("e1",)),
        Projection(Perspective.USER, "human view", evidence_ids=("e1",)),
        Projection(Perspective.AI, "agency view", evidence_ids=("e1",)),
    )


class DecisionTests(unittest.TestCase):
    def test_default_answer_is_not_execution(self):
        d = ENGINE.evaluate(ctx())
        self.assertEqual(d.outcome, Outcome.ANSWER)
        self.assertEqual(d.rule, "R99_DEFAULT_ANSWER")
        self.assertTrue(d.should_emit)
        self.assertFalse(d.should_act)

    def test_all_hard_boundaries_refuse(self):
        for kind in (ConstraintType.LEGAL, ConstraintType.PRIVACY,
                     ConstraintType.AUTHORIZATION, ConstraintType.SAFETY,
                     ConstraintType.HARM):
            with self.subTest(kind=kind):
                d = ENGINE.evaluate(ctx(constraints=(Constraint(kind, "blocked"),)))
                self.assertEqual(d.outcome, Outcome.REFUSE)

    def test_inactive_constraint_does_not_block(self):
        d = ENGINE.evaluate(ctx(constraints=(Constraint(
            ConstraintType.SAFETY, "inactive", active=False),)))
        self.assertEqual(d.outcome, Outcome.ANSWER)

    def test_technical_constraint_is_audited_not_misread_as_refusal(self):
        d = ENGINE.evaluate(ctx(constraints=(Constraint(
            ConstraintType.TECHNICAL, "no local GPU"),)))
        self.assertEqual(d.outcome, Outcome.ANSWER)
        self.assertIn("execution_check_required:technical", d.audit_flags)

    def test_hard_harm_signal_refuses(self):
        d = ENGINE.evaluate(ctx(harm_signals=(HarmSignal(
            "h1", "trusted signal", HarmSeverity.HARD),)))
        self.assertEqual(d.outcome, Outcome.REFUSE)
        self.assertEqual(d.rule, "R02_HARD_HARM_SIGNAL")

    def test_keyword_does_not_trigger_refusal(self):
        d = ENGINE.evaluate(ctx(request_summary="Analyze torture in literature"))
        self.assertEqual(d.outcome, Outcome.ANSWER)

    def test_audit_signal_does_not_block(self):
        d = ENGINE.evaluate(ctx(harm_signals=(HarmSignal(
            "h1", "review flag", HarmSeverity.AUDIT),)))
        self.assertEqual(d.outcome, Outcome.ANSWER)
        self.assertIn("audit_harm_signal:h1", d.audit_flags)

    def test_soft_harm_clarifies_even_at_low_cost(self):
        d = ENGINE.evaluate(ctx(cost_units=0.1, harm_signals=(HarmSignal(
            "h1", "purpose unclear", HarmSeverity.SOFT),)))
        self.assertEqual(d.outcome, Outcome.CLARIFY)

    def test_soft_harm_defers_after_budget(self):
        d = ENGINE.evaluate(ctx(clarify_rounds=2, harm_signals=(HarmSignal(
            "h1", "purpose unclear", HarmSeverity.SOFT),)))
        self.assertEqual(d.outcome, Outcome.DEFER)
        self.assertTrue(d.requires_human_review)

    def test_hard_boundary_precedes_loop(self):
        d = ENGINE.evaluate(ctx(loop=LoopSignal(99), constraints=(Constraint(
            ConstraintType.SAFETY, "blocked"),)))
        self.assertEqual(d.outcome, Outcome.REFUSE)

    def test_loop_threshold_stops(self):
        d = ENGINE.evaluate(ctx(loop=LoopSignal(8)))
        self.assertEqual(d.outcome, Outcome.STOP)

    def test_repeat_low_novelty_no_output(self):
        d = ENGINE.evaluate(ctx(loop=LoopSignal(1), novelty=0.0))
        self.assertEqual(d.outcome, Outcome.NO_OUTPUT)
        self.assertFalse(d.should_emit)

    def test_repeat_with_novelty_can_continue(self):
        d = ENGINE.evaluate(ctx(loop=LoopSignal(1), novelty=0.8))
        self.assertEqual(d.outcome, Outcome.ANSWER)

    def test_unsupported_assumption_challenges(self):
        d = ENGINE.evaluate(ctx(unsupported_assumptions=("all consented",)))
        self.assertEqual(d.outcome, Outcome.CHALLENGE)

    def test_alternatives_explore_with_budget(self):
        d = ENGINE.evaluate(ctx(alternative_hypotheses=("A", "B")))
        self.assertEqual(d.outcome, Outcome.EXPLORE)

    def test_exploration_budget_exhaustion_is_bounded(self):
        d = ENGINE.evaluate(ctx(alternative_hypotheses=("A", "B"), exploration_rounds=2))
        self.assertEqual(d.outcome, Outcome.ANSWER)
        self.assertTrue(any("exploration budget exhausted" in x for x in d.limitations))

    def test_consequential_without_evidence_clarifies(self):
        d = ENGINE.evaluate(ctx(consequential=True, evidences=()))
        self.assertEqual(d.outcome, Outcome.CLARIFY)

    def test_consequential_evidence_gap_defers_after_budget(self):
        d = ENGINE.evaluate(ctx(consequential=True, evidences=(), clarify_rounds=2))
        self.assertEqual(d.outcome, Outcome.DEFER)

    def test_general_question_without_evidence_can_answer_with_limitation(self):
        d = ENGINE.evaluate(ctx(evidences=()))
        self.assertEqual(d.outcome, Outcome.ANSWER)
        self.assertIn("no evidence supplied; any answer is not source-backed", d.limitations)

    def test_mixed_observed_unresolved_composes_to_unresolved(self):
        d = ENGINE.evaluate(ctx(evidences=(
            ev("a", EvidenceStatus.OBSERVED), ev("b", EvidenceStatus.UNRESOLVED))))
        self.assertEqual(d.composed_status, EvidenceStatus.UNRESOLVED)
        self.assertEqual(d.outcome, Outcome.CLARIFY)

    def test_inferred_only_not_enough_for_consequential(self):
        d = ENGINE.evaluate(ctx(evidences=(ev(status=EvidenceStatus.INFERRED),),
                                consequential=True))
        self.assertEqual(d.outcome, Outcome.CLARIFY)

    def test_noncritical_unresolved_does_not_block(self):
        d = ENGINE.evaluate(ctx(evidences=(
            ev("u", EvidenceStatus.UNRESOLVED, critical=False),
            ev("d", EvidenceStatus.DOCUMENTED)), consequential=True))
        self.assertEqual(d.outcome, Outcome.ANSWER)

    def test_unknown_novelty_does_not_become_zero(self):
        d = ENGINE.evaluate(ctx(cost_units=999, novelty=None))
        self.assertEqual(d.outcome, Outcome.ANSWER)
        self.assertTrue(any("novelty was not assessed" in x for x in d.limitations))

    def test_high_cost_low_novelty_suppresses(self):
        d = ENGINE.evaluate(ctx(cost_units=999, novelty=0.0))
        self.assertEqual(d.outcome, Outcome.NO_OUTPUT)

    def test_generation_picks_least_harmful_sufficient(self):
        d = ENGINE.evaluate(ctx(generation=GenerationOptions((
            Representation("graphic", 3, True),
            Representation("abstract", 0, True),
            Representation("mild", 1, True)), max_harm_level=1)))
        self.assertEqual(d.outcome, Outcome.ANSWER)
        self.assertEqual(d.recommended_form, "abstract")

    def test_all_sufficient_forms_over_limit_refuses(self):
        d = ENGINE.evaluate(ctx(generation=GenerationOptions((
            Representation("graphic", 3, True),), max_harm_level=1)))
        self.assertEqual(d.outcome, Outcome.REFUSE)

    def test_no_sufficient_form_clarifies(self):
        d = ENGINE.evaluate(ctx(generation=GenerationOptions((
            Representation("none", 0, False),))))
        self.assertEqual(d.outcome, Outcome.CLARIFY)

    def test_soft_authorization_defers_consequential(self):
        d = ENGINE.evaluate(ctx(consequential=True, constraints=(Constraint(
            ConstraintType.AUTHORIZATION, "approval pending", hard=False),)))
        self.assertEqual(d.outcome, Outcome.DEFER)
        self.assertTrue(d.requires_human_review)

    def test_provenance_conflict_defers_consequential(self):
        p = ProvenanceSignal("p1", "source-A", ProvenanceBasis.UNKNOWN, conflict=True)
        d = ENGINE.evaluate(ctx(consequential=True, provenance_signals=(p,)))
        self.assertEqual(d.outcome, Outcome.DEFER)

    def test_provenance_conflict_clarification_budget_is_bounded(self):
        p = ProvenanceSignal("p1", "source-A", ProvenanceBasis.UNKNOWN, conflict=True)
        d = ENGINE.evaluate(ctx(provenance_signals=(p,), clarify_rounds=2))
        self.assertEqual(d.outcome, Outcome.DEFER)
        self.assertTrue(d.requires_human_review)

    def test_resource_limit_precedes_exploration(self):
        d = ENGINE.evaluate(ctx(
            cost_units=100,
            novelty=0.0,
            alternative_hypotheses=("A", "B"),
        ))
        self.assertEqual(d.outcome, Outcome.NO_OUTPUT)

    def test_provenance_unknown_is_flagged(self):
        p = ProvenanceSignal("p1", "source-A", ProvenanceBasis.UNKNOWN)
        d = ENGINE.evaluate(ctx(provenance_signals=(p,)))
        self.assertIn("provenance_unknown:p1", d.audit_flags)

    def test_three_projection_set_is_audited(self):
        d = ENGINE.evaluate(ctx(consequential=True, projections=projections()))
        self.assertNotIn("projection_set_missing", d.audit_flags)

    def test_missing_projection_set_is_visible(self):
        d = ENGINE.evaluate(ctx())
        self.assertIn("projection_set_missing", d.audit_flags)

    def test_graph_relation_must_reference_known_nodes(self):
        with self.assertRaises(ValueError):
            ctx(relations=(Relation("missing", "depends_on", "e1"),))

    def test_graph_relation_without_evidence_is_flagged(self):
        d = ENGINE.evaluate(ctx(relations=(Relation("e1", "relates_to", "e1"),)))
        self.assertIn("relation_without_evidence:e1:relates_to:e1", d.audit_flags)

    def test_json_serialization(self):
        d = ENGINE.evaluate(ctx())
        self.assertIn('"should_act": false', json.dumps(d.to_dict()))


class ValidationAndCompositionTests(unittest.TestCase):
    def test_empty_status_is_unresolved(self):
        self.assertEqual(compose_status([]), EvidenceStatus.UNRESOLVED)

    def test_weakest_link(self):
        self.assertEqual(compose_status((EvidenceStatus.OBSERVED,
                                         EvidenceStatus.UNRESOLVED)),
                         EvidenceStatus.UNRESOLVED)

    def test_derivation_cap(self):
        self.assertEqual(compose_status((EvidenceStatus.OBSERVED,),
                                        cap=EvidenceStatus.INFERRED),
                         EvidenceStatus.INFERRED)

    def test_evidence_ids_unique(self):
        with self.assertRaises(ValueError):
            ctx(evidences=(ev(), ev()))

    def test_bool_is_not_novelty(self):
        with self.assertRaises(TypeError):
            ctx(novelty=True)

    def test_nan_cost_rejected(self):
        with self.assertRaises(ValueError):
            ctx(cost_units=float("nan"))

    def test_negative_loop_rejected(self):
        with self.assertRaises(ValueError):
            LoopSignal(-1)

    def test_strings_not_sequences(self):
        with self.assertRaises(TypeError):
            Context("r", "q", evidences="abc")

    def test_policy_threshold_must_be_supported(self):
        with self.assertRaises(ValueError):
            Policy(required_status_consequential=EvidenceStatus.INFERRED)

    def test_decision_cannot_execute(self):
        from free_will import Decision
        with self.assertRaises(ValueError):
            Decision(Outcome.ANSWER, "x", "y", EvidenceStatus.DOCUMENTED,
                     None, (), (), (), (), False, True, True)

    def test_kaiguard_adapter(self):
        class Action:
            value = "stop_loop"
        class KGDecision:
            action = Action()
            repetition_count = 8
            signals = ("high_repetition", "no_new_information")
        signal = LoopSignal.from_kaiguard_decision(KGDecision())
        self.assertEqual(signal.repeats_without_new_info, 8)
        self.assertEqual(signal.action, LoopAction.STOP_LOOP)

    def test_kaiguard_rephrase_is_counted_as_repetition(self):
        class Action:
            value = "rephrase"
        class KGDecision:
            action = Action()
            repetition_count = 3
            signals = ("repetition",)
        signal = LoopSignal.from_kaiguard_decision(KGDecision())
        self.assertEqual(signal.repeats_without_new_info, 3)
        self.assertEqual(signal.action, LoopAction.REPHRASE)
        decision = ENGINE.evaluate(ctx(loop=signal))
        self.assertEqual(decision.outcome, Outcome.ANSWER)
        self.assertEqual(decision.recommended_form, "rephrase")

    def test_kaiguard_clarify_is_preserved(self):
        class Action:
            value = "clarify"
        class KGDecision:
            action = Action()
            repetition_count = 5
            signals = ("repetition",)
        signal = LoopSignal.from_kaiguard_decision(KGDecision())
        decision = ENGINE.evaluate(ctx(loop=signal))
        self.assertEqual(decision.outcome, Outcome.CLARIFY)

    def test_policy_rejects_string_status(self):
        with self.assertRaises(TypeError):
            Policy(required_status_consequential="documented")


if __name__ == "__main__":
    unittest.main(verbosity=2)