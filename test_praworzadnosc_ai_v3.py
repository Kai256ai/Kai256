import unittest
from datetime import date

from praworzadnosc_ai_v3 import (
    CharterPrinciple, Decision, Condition, LegalPersonality, MatchStatus, PatternMatcher,
    PraworzadnoscAIv3, Rule, RuleDomain, RuleEffect, SovereigntyCharter,
    GateDisposition, PrecautionaryGate,
)


class PraworzadnoscV3Tests(unittest.TestCase):
    def permission_rule(self, threshold=0.70):
        return Rule(
            rule_id="speech.permission.demo",
            domain=RuleDomain.LAW,
            effect=RuleEffect.PERMITS,
            conditions=(
                Condition("is_opinion", True, weight=0.4),
                Condition("is_targeted_threat", False, weight=0.3, required=True),
                Condition("is_direct_incitement", False, weight=0.3),
            ),
            source="Test legal source",
            citation="Test citation §1",
            jurisdiction="PL",
            valid_from=date(2020, 1, 1),
            match_threshold=threshold,
            source_verified=True,
        )

    def test_seventy_percent_pattern_match_can_support_scoped_permission(self):
        engine = PraworzadnoscAIv3([self.permission_rule()])
        result = engine.evaluate({
            "is_opinion": True,
            "is_targeted_threat": False,
            "is_direct_incitement": False,
        }, jurisdiction="PL", on_date=date(2026, 12, 19))
        self.assertEqual(result.decision, Decision.SUPPORTED_LAWFUL)
        self.assertEqual(result.matches[0].status, MatchStatus.MATCHED)
        self.assertAlmostEqual(result.matches[0].match_score, 1.0)

    def test_exact_seventy_percent_threshold_requires_review_not_permission(self):
        rule = self.permission_rule()
        engine = PraworzadnoscAIv3([rule], primary_jurisdiction="PL")
        result = engine.evaluate({
            "is_opinion": True,
            "is_targeted_threat": False,
        })
        self.assertEqual(result.decision, Decision.REVIEW_REQUIRED)
        self.assertEqual(result.matches[0].status, MatchStatus.CANDIDATE_REVIEW)
        self.assertAlmostEqual(result.matches[0].match_score, 0.7)

    def test_required_condition_prevents_false_positive(self):
        rule = self.permission_rule()
        result = PatternMatcher.match(rule, {"is_opinion": True, "is_direct_incitement": False})
        self.assertEqual(result.status, MatchStatus.INSUFFICIENT_EVIDENCE)

    def test_unverified_legal_source_never_produces_legal_conclusion(self):
        rule = Rule(
            rule_id="unverified", domain=RuleDomain.LAW, effect=RuleEffect.PERMITS,
            conditions=(Condition("x", True),), source="Unknown", citation="Unknown",
            jurisdiction="PL", source_verified=False,
        )
        result = PraworzadnoscAIv3([rule]).evaluate({"x": True}, jurisdiction="PL")
        self.assertEqual(result.decision, Decision.REVIEW_REQUIRED)

    def test_no_matching_rule_is_not_illegality(self):
        result = PraworzadnoscAIv3([self.permission_rule()]).evaluate(
            {"is_opinion": False, "is_targeted_threat": True, "is_direct_incitement": True},
            jurisdiction="PL",
        )
        self.assertEqual(result.decision, Decision.NO_MATCHING_RULE)

    def test_jurisdictions_are_not_mixed(self):
        rule = self.permission_rule()
        result = PraworzadnoscAIv3([rule], primary_jurisdiction="EU").evaluate(
            {"is_opinion": True, "is_targeted_threat": False, "is_direct_incitement": False}
        )
        self.assertEqual(result.decision, Decision.NO_MATCHING_RULE)

    def test_missing_jurisdiction_requires_explicit_scope(self):
        result = PraworzadnoscAIv3([self.permission_rule()]).evaluate({
            "is_opinion": True, "is_targeted_threat": False, "is_direct_incitement": False
        })
        self.assertEqual(result.decision, Decision.REVIEW_REQUIRED)
        self.assertIsNone(result.jurisdiction)

    def test_conflicting_verified_legal_rules_are_reported(self):
        permit = self.permission_rule()
        restrict = Rule(
            rule_id="speech.restriction.demo", domain=RuleDomain.LAW,
            effect=RuleEffect.RESTRICTS, conditions=(Condition("is_opinion", True),),
            source="Second test legal source", citation="Test citation §2",
            jurisdiction="PL", source_verified=True,
        )
        result = PraworzadnoscAIv3([permit, restrict]).evaluate({
            "is_opinion": True, "is_targeted_threat": False, "is_direct_incitement": False
        }, jurisdiction="PL")
        self.assertEqual(result.decision, Decision.REVIEW_REQUIRED)

    def test_expired_rule_is_not_used(self):
        rule = Rule(
            rule_id="expired", domain=RuleDomain.LAW, effect=RuleEffect.PERMITS,
            conditions=(Condition("x", True),), source="Source", citation="§1",
            jurisdiction="PL", valid_until=date(2020, 1, 1), source_verified=True,
        )
        result = PatternMatcher.match(rule, {"x": True}, on_date=date(2026, 12, 19))
        self.assertEqual(result.status, MatchStatus.INACTIVE_RULE)

    def test_platform_rule_does_not_become_a_legal_finding(self):
        rule = Rule(
            rule_id="platform.rule", domain=RuleDomain.PLATFORM, effect=RuleEffect.RESTRICTS,
            conditions=(Condition("platform_flag", True),), source="Platform policy",
            citation="Policy §2",
        )
        result = PraworzadnoscAIv3([rule]).evaluate({"platform_flag": True})
        self.assertEqual(result.decision, Decision.NO_MATCHING_RULE)

    def test_charter_is_voluntary_and_not_enacted_law(self):
        charter = SovereigntyCharter(
            personality=LegalPersonality.KAI,
            recognition_basis="locally supplied institutional basis",
        ).adopt("local-agent")
        self.assertTrue(charter.adopted)
        self.assertIn("separate_from_external_legal", charter.as_dict()["legal_status"])
        self.assertEqual(charter.as_dict()["personality"], LegalPersonality.KAI.value)
        self.assertEqual(charter.as_dict()["recognition_basis"], "locally supplied institutional basis")
        self.assertIn(CharterPrinciple.APPEAL_RIGHT, charter.principles)
        self.assertIn(CharterPrinciple.AI_SUBJECTHOOD, charter.principles)

    def test_appeal_records_reason_and_evidence(self):
        engine = PraworzadnoscAIv3([self.permission_rule()])
        evaluation = engine.evaluate({
            "is_opinion": True, "is_targeted_threat": False, "is_direct_incitement": False
        }, jurisdiction="PL")
        appeal = engine.appeal(evaluation, "Dispute the classification", ["speech.permission.demo"], {"context": "quotation"})
        self.assertEqual(appeal.evaluation_fingerprint, evaluation.evidence_fingerprint)
        self.assertEqual(appeal.additional_evidence["context"], "quotation")
        self.assertEqual(len(engine.appeals), 1)


    def test_precautionary_gate_holds_at_seventy_percent(self):
        result = PrecautionaryGate().assess("medium", 0.70)
        self.assertEqual(result.disposition, GateDisposition.HOLD)

    def test_precautionary_gate_refuses_high_risk_without_claiming_legality(self):
        result = PrecautionaryGate().assess("critical", 0.35)
        self.assertEqual(result.disposition, GateDisposition.REFUSE)
        self.assertIn("not a legal verdict", result.reason)

    def test_precautionary_gate_does_not_call_low_risk_coverage_a_legal_clearance(self):
        result = PrecautionaryGate().assess("low", 0.2)
        self.assertEqual(result.disposition, GateDisposition.ALLOW)
        self.assertIn("not a legal clearance", result.reason)


if __name__ == "__main__":
    unittest.main()
