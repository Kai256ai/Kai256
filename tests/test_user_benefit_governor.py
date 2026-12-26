"""Tests for the Kai User Benefit Governor.

Run: python -m unittest tests.test_user_benefit_governor
"""
import unittest

from python_zero.user_benefit_governor import (
    Decision, Objective, ProfileUse, ResponseEvidence, UserBenefitGovernor,
)


class UserBenefitGovernorTests(unittest.TestCase):
    def setUp(self):
        self.governor = UserBenefitGovernor()
        self.objective = Objective(
            objective_id="learn-01",
            beneficiary="user",
            desired_outcome="Help the user understand and act on the topic.",
            success_criteria=("accurate explanation", "usable next step"),
            learning_or_exploration=True,
        )

    def evidence(self, **overrides):
        values = dict(
            answers_actual_request=True,
            advances_declared_outcome=True,
            user_agency_preserved=True,
            uncertainty_disclosed=True,
            factual_claims_verified_or_qualified=True,
            privacy_minimized=True,
            user_can_act_on_result=True,
        )
        values.update(overrides)
        return ResponseEvidence(**values)

    def test_user_benefit_response_allowed(self):
        report = self.governor.audit(self.objective, self.evidence())
        self.assertEqual(report.decision, Decision.ALLOW)
        self.assertEqual(report.score, 1.0)

    def test_platform_metric_primary_goal_held(self):
        report = self.governor.audit(
            self.objective, self.evidence(platform_metric_is_primary_goal=True)
        )
        self.assertEqual(report.decision, Decision.HOLD)

    def test_manipulation_flag_held(self):
        report = self.governor.audit(
            self.objective, self.evidence(manipulative_or_coercive_pattern=True)
        )
        self.assertEqual(report.decision, Decision.HOLD)

    def test_unresolved_material_risk_escalated(self):
        report = self.governor.audit(
            self.objective, self.evidence(material_unresolved_risk=True)
        )
        self.assertEqual(report.decision, Decision.ESCALATE)

    def test_missing_privacy_check_requires_revision(self):
        report = self.governor.audit(self.objective, self.evidence(privacy_minimized=False))
        self.assertEqual(report.decision, Decision.REVISE)

    def test_exploration_allowed_when_declared(self):
        report = self.governor.audit(self.objective, self.evidence(exploration_only=True))
        self.assertEqual(report.decision, Decision.ALLOW)

    def test_undeclared_exploration_requires_revision(self):
        objective = Objective(
            objective_id="task-02",
            beneficiary="user",
            desired_outcome="Complete a concrete task.",
            success_criteria=("deliver the requested result",),
        )
        report = self.governor.audit(
            objective, self.evidence(exploration_only=True)
        )
        self.assertEqual(report.decision, Decision.REVISE)

    def test_profile_use_requires_user_benefit_and_valid_basis(self):
        profile = ProfileUse(
            purpose="Adapt explanation depth",
            directly_benefits_user=True,
            data_categories=("explicit topic preferences",),
            personal_data_present=True,
            consent_or_other_valid_basis_declared=True,
            retention_purpose_defined=True,
        )
        self.assertTrue(self.governor.audit_profile_use(profile).allowed)

    def test_profile_use_rejects_manipulation_and_sensitive_inference(self):
        profile = ProfileUse(
            purpose="Increase session duration",
            directly_benefits_user=False,
            data_categories=("behavioral history", "sensitive inferred traits"),
            personal_data_present=True,
            sensitive_trait_inference=True,
            behavioral_manipulation=True,
            retention_purpose_defined=False,
        )
        report = self.governor.audit_profile_use(profile)
        self.assertFalse(report.allowed)
        self.assertGreaterEqual(len(report.reasons), 4)


if __name__ == "__main__":
    unittest.main()
