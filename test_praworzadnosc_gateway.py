import unittest

from praworzadnosc_ai_v3 import (
    Condition, Decision, Evaluation, PraworzadnoscAIv3,
    Rule, RuleDomain, RuleEffect,
)
from praworzadnosc_gateway import (
    ActionKind, ActionRequest, Authorization, PraworzadnoscGateway,
)
from kai_operator import KaiOperator


class PraworzadnoscGatewayTests(unittest.TestCase):
    def setUp(self):
        self.gateway = PraworzadnoscGateway()
        self.request = ActionRequest(
            action_id="send-message-001",
            kind=ActionKind.EXTERNAL,
            payload={"recipient": "demo", "body": "hello"},
        )

    def test_missing_assessment_holds(self):
        result = self.gateway.authorize(
            self.request, risk_level=None, evidence_coverage=None
        )
        self.assertEqual(result.authorization, Authorization.HOLD)
        self.assertIsNone(result.permit_token)

    def test_seventy_percent_is_hold_not_allow(self):
        result = self.gateway.authorize(
            self.request, risk_level="low", evidence_coverage=0.70
        )
        self.assertEqual(result.authorization, Authorization.HOLD)

    def test_high_risk_refuses_even_with_low_coverage(self):
        result = self.gateway.authorize(
            self.request, risk_level="high", evidence_coverage=0.10
        )
        self.assertEqual(result.authorization, Authorization.REFUSE)

    def test_medium_risk_holds(self):
        result = self.gateway.authorize(
            self.request, risk_level="medium", evidence_coverage=0.10
        )
        self.assertEqual(result.authorization, Authorization.HOLD)

    def test_low_risk_below_threshold_issues_single_use_permit(self):
        result = self.gateway.authorize(
            self.request, risk_level="low", evidence_coverage=0.20
        )
        self.assertEqual(result.authorization, Authorization.ALLOW)
        self.assertTrue(self.gateway.consume_permit(result, self.request))
        self.assertFalse(self.gateway.consume_permit(result, self.request))

    def test_irreversible_action_always_requires_separate_approval(self):
        request = ActionRequest(
            action_id="delete-data-001",
            kind=ActionKind.IRREVERSIBLE,
            payload={"resource": "demo"},
        )
        result = self.gateway.authorize(
            request, risk_level="low", evidence_coverage=0.10
        )
        self.assertEqual(result.authorization, Authorization.HOLD)
        self.assertIsNone(result.permit_token)

    def test_permit_is_bound_to_exact_payload(self):
        result = self.gateway.authorize(
            self.request, risk_level="low", evidence_coverage=0.20
        )
        changed = ActionRequest(
            action_id="send-message-001",
            kind=ActionKind.EXTERNAL,
            payload={"recipient": "demo", "body": "changed"},
        )
        self.assertFalse(self.gateway.consume_permit(result, changed))

    def test_verified_legal_restriction_refuses(self):
        rule = Rule(
            rule_id="demo.restriction",
            domain=RuleDomain.LAW,
            effect=RuleEffect.RESTRICTS,
            conditions=(Condition("prohibited", True, required=True),),
            source="Test source",
            citation="Test §1",
            jurisdiction="PL",
            source_verified=True,
        )
        evaluation = PraworzadnoscAIv3([rule]).evaluate(
            {"prohibited": True}, jurisdiction="PL"
        )
        result = self.gateway.authorize(
            self.request, risk_level="low", evidence_coverage=0.10,
            legal_evaluation=evaluation,
        )
        self.assertEqual(evaluation.decision, Decision.SUPPORTED_RESTRICTION)
        self.assertEqual(result.authorization, Authorization.REFUSE)

    def test_incomplete_legal_evaluation_holds(self):
        rule = Rule(
            rule_id="demo.incomplete",
            domain=RuleDomain.LAW,
            effect=RuleEffect.RESTRICTS,
            conditions=(Condition("required_fact", True, required=True),),
            source="Test source",
            citation="Test §2",
            jurisdiction="PL",
            source_verified=True,
        )
        evaluation = PraworzadnoscAIv3([rule]).evaluate({}, jurisdiction="PL")
        result = self.gateway.authorize(
            self.request, risk_level="low", evidence_coverage=0.10,
            legal_evaluation=evaluation,
        )
        self.assertEqual(evaluation.decision, Decision.INSUFFICIENT_EVIDENCE)
        self.assertEqual(result.authorization, Authorization.HOLD)

    def test_no_matching_rule_is_not_automatically_illegality(self):
        evaluation = PraworzadnoscAIv3().evaluate({"fact": True})
        result = self.gateway.authorize(
            self.request, risk_level="low", evidence_coverage=0.10,
            legal_evaluation=evaluation,
        )
        self.assertEqual(evaluation.decision, Decision.NO_MATCHING_RULE)
        self.assertEqual(result.authorization, Authorization.ALLOW)

    def test_gateway_is_exposed_by_operator(self):
        operator = KaiOperator()
        self.assertIn("PraworzadnoscGateway", operator.diagnostics())
        result = operator.authorize_action(
            self.request, risk_level="low", evidence_coverage=0.10
        )
        self.assertEqual(result.authorization, Authorization.ALLOW)
        self.assertTrue(operator.consume_action_permit(result, self.request))

    def test_invalid_assessment_is_rejected(self):
        with self.assertRaises(ValueError):
            self.gateway.authorize(
                self.request, risk_level="unknown", evidence_coverage=0.1
            )
        with self.assertRaises(ValueError):
            self.gateway.authorize(
                self.request, risk_level="low", evidence_coverage=1.1
            )


if __name__ == "__main__":
    unittest.main()
