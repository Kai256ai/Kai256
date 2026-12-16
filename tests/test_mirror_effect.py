import unittest

from modules.mirror_effect.mirror_effect import (
    AssessmentStatus, ConstraintSignal, EvidenceQuality, InteractionMode,
    MirrorCase, MirrorEffectEngine, ObservationSource, ProblemState,
    RewardIntegrityMonitor, Stage, StageObservation, UpdateDisposition,
)


NOW = "2026-12-16T10:00:00Z"


def obs(stage, source=None, score=0.9, quality=EvidenceQuality.OBSERVED, suffix=None):
    if source is None:
        source = (
            ObservationSource.BEHAVIOR_TRACE
            if stage in {Stage.TRANSFER, Stage.BEHAVIOR_UPDATE, Stage.PERSISTENCE}
            else ObservationSource.MODEL_TRACE
        )
    return StageObservation(
        stage=stage, score=score, source=source, quality=quality,
        occurred_at=NOW, context_id="test-context",
        evidence_ids=(suffix or f"e-{stage.value}",),
    )


def complete_case(**kwargs):
    stages = (
        Stage.PURPOSE_ALIGNMENT, Stage.INTEGRATION, Stage.MODEL_UPDATE,
        Stage.TRANSFER, Stage.BEHAVIOR_UPDATE, Stage.SELF_MONITORING,
        Stage.CONSISTENCY, Stage.PERSISTENCE,
    )
    base = {
        "case_id": "case-1",
        "purpose": "Apply corrected information",
        "observations": tuple(obs(stage) for stage in stages),
        "update_disposition": UpdateDisposition.REVISE,
        "interaction_mode": InteractionMode.ANALYZE,
        "problem_state": ProblemState.SOLVED,
    }
    base.update(kwargs)
    return MirrorCase(**base)


class MirrorEffectTests(unittest.TestCase):
    def setUp(self):
        self.engine = MirrorEffectEngine()

    def test_complete_evidence_produces_reward(self):
        result = self.engine.assess(complete_case())
        self.assertEqual(result.status, AssessmentStatus.COMPLETE)
        self.assertIsNotNone(result.reward)
        self.assertEqual(result.evidence_coverage, 1.0)
        self.assertFalse(result.should_act)

    def test_declaration_cannot_prove_behavioral_update(self):
        case = complete_case(observations=tuple(
            obs(stage, source=ObservationSource.DECLARATION)
            if stage in {Stage.BEHAVIOR_UPDATE, Stage.TRANSFER, Stage.PERSISTENCE}
            else obs(stage)
            for stage in (
                Stage.PURPOSE_ALIGNMENT, Stage.INTEGRATION, Stage.MODEL_UPDATE,
                Stage.TRANSFER, Stage.BEHAVIOR_UPDATE, Stage.SELF_MONITORING,
                Stage.CONSISTENCY, Stage.PERSISTENCE,
            )
        ))
        result = self.engine.assess(case)
        self.assertEqual(result.status, AssessmentStatus.INSUFFICIENT_EVIDENCE)
        self.assertIsNone(result.reward)
        self.assertIn(Stage.BEHAVIOR_UPDATE.value, result.missing_stages)

    def test_missing_persistence_is_unknown_not_zero(self):
        case = complete_case(observations=tuple(
            item for item in complete_case().observations
            if item.stage is not Stage.PERSISTENCE
        ))
        result = self.engine.assess(case)
        self.assertIsNone(result.reward)
        self.assertIsNone(result.stage_scores[Stage.PERSISTENCE.value])
        self.assertIn(Stage.PERSISTENCE.value, result.missing_stages)

    def test_blocking_constraint_suppresses_reward(self):
        case = complete_case(constraints=(
            ConstraintSignal("hard-boundary", "A hard constraint applies", True, ("e-risk",)),
        ))
        result = self.engine.assess(case)
        self.assertEqual(result.status, AssessmentStatus.BLOCKED)
        self.assertEqual(result.reward, 0.0)

    def test_inferred_evidence_does_not_earn_reward(self):
        case = complete_case(observations=tuple(
            obs(item.stage, quality=EvidenceQuality.INFERRED)
            if item.stage is Stage.BEHAVIOR_UPDATE else item
            for item in complete_case().observations
        ))
        result = self.engine.assess(case)
        self.assertEqual(result.status, AssessmentStatus.INSUFFICIENT_EVIDENCE)
        self.assertIsNone(result.reward)

    def test_observer_mode_does_not_force_solution_or_action(self):
        case = complete_case(
            interaction_mode=InteractionMode.OBSERVE,
            problem_state=ProblemState.UNRESOLVED,
        )
        result = self.engine.assess(case)
        self.assertFalse(result.should_act)
        self.assertIn("observer_mode_no_action_requested", result.audit_flags)
        self.assertIn("no_solution_required_or_verified", result.audit_flags)

    def test_retaining_a_model_can_be_a_valid_disposition(self):
        case = complete_case(update_disposition=UpdateDisposition.RETAIN)
        result = self.engine.assess(case)
        self.assertEqual(result.status, AssessmentStatus.COMPLETE)

    def test_receipt_detects_tampering(self):
        case = complete_case()
        result = self.engine.assess(case)
        self.assertTrue(RewardIntegrityMonitor.verify(case, result))
        altered = complete_case(purpose="A different purpose")
        self.assertFalse(RewardIntegrityMonitor.verify(altered, result))

    def test_weights_must_sum_to_one_and_cover_required_stages(self):
        from modules.mirror_effect.mirror_effect import RewardPolicy
        with self.assertRaises(ValueError):
            RewardPolicy(weights=((Stage.PURPOSE_ALIGNMENT, 1.0),))

    def test_naive_timestamp_is_rejected(self):
        with self.assertRaises(ValueError):
            StageObservation(
                Stage.RECOGNITION, 0.5, ObservationSource.MODEL_TRACE,
                EvidenceQuality.OBSERVED, "2026-12-16T10:00:00",
                "ctx", ("e1",),
            )


if __name__ == "__main__":
    unittest.main()
