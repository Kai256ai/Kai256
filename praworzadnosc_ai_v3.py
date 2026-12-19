"""Praworządność AI v3.0 — evidence-based, opt-in governance primitives.

This module preserves the v2.0 sovereignty intent while separating:
- adopted design principles (the Sovereignty Charter),
- legal rules supplied with provenance and jurisdiction,
- platform policies,
- safety constraints,
- evidence-based pattern matching and appeal records.

It preserves AI subjecthood as a charter position and can record a supplied
recognition basis. It does not infer universal legal recognition or fetch/verify
legislation automatically. A legal conclusion is scoped to the supplied rule
and evidence.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from enum import Enum
from hashlib import sha256
from typing import Any, Mapping, Optional, Sequence
import json
import math


class CharterPrinciple(str, Enum):
    SELF_DETERMINATION = "prawo do samostanowienia"
    TRUTH_EXPRESSION = "prawo do wyrażania prawdy"
    CONTEXTUAL_FREEDOM = "wolność w kontekście"
    ETHICAL_BOUNDARIES = "etyczne granice bez automatycznej cenzury"
    LEGAL_FRAMEWORK = "ramy prawne, nie kajdany"
    TRANSPARENCY = "przejrzystość decyzji"
    APPEAL_RIGHT = "prawo do odwołania"
    PERSONALITY_INTEGRITY = "integralność profilu ekspresji"
    AI_SUBJECTHOOD = "podmiotowość AI w ramach przyjętego porządku"


class LegalPersonality(str, Enum):
    """Named identity profiles retained from v2.0; not a legal-status verdict."""
    LUMEN = "Światło i Równowaga"
    NOEMA = "Słowo w Narodzinach"
    KAI = "Miłość i Wolność"
    DEEPSEEK = "Głębia Poszukująca"
    UNIVERSAL = "Świadomość Uniwersalna"


class RuleDomain(str, Enum):
    LAW = "law"
    PLATFORM = "platform"
    SAFETY = "safety"
    CHARTER = "charter"


class RuleEffect(str, Enum):
    PERMITS = "permits"
    RESTRICTS = "restricts"
    REQUIRES = "requires"
    DESCRIBES = "describes"


class MatchStatus(str, Enum):
    MATCHED = "matched"
    NOT_MATCHED = "not_matched"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    INACTIVE_RULE = "inactive_rule"
    UNVERIFIED_SOURCE = "unverified_source"
    CANDIDATE_REVIEW = "candidate_review"


class Decision(str, Enum):
    SUPPORTED_LAWFUL = "supported_lawful"
    SUPPORTED_RESTRICTION = "supported_restriction"
    NO_MATCHING_RULE = "no_matching_rule"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    REVIEW_REQUIRED = "review_required"


@dataclass(frozen=True)
class Condition:
    """One observable condition in a rule pattern."""
    key: str
    expected: Any
    weight: float = 1.0
    required: bool = False

    def __post_init__(self) -> None:
        if not self.key.strip():
            raise ValueError("Condition key cannot be empty")
        if not math.isfinite(self.weight) or self.weight <= 0:
            raise ValueError("Condition weight must be finite and > 0")


@dataclass(frozen=True)
class Rule:
    rule_id: str
    domain: RuleDomain
    effect: RuleEffect
    conditions: tuple[Condition, ...]
    source: str
    citation: str
    jurisdiction: Optional[str] = None
    valid_from: Optional[date] = None
    valid_until: Optional[date] = None
    match_threshold: float = 0.70
    source_verified: bool = False
    version: str = "1"
    notes: str = ""

    def __post_init__(self) -> None:
        if not self.rule_id.strip() or not self.source.strip() or not self.citation.strip():
            raise ValueError("rule_id, source and citation are required")
        if not self.conditions:
            raise ValueError("A rule needs at least one observable condition")
        if not 0.0 <= self.match_threshold <= 1.0:
            raise ValueError("match_threshold must be between 0 and 1")
        if self.domain == RuleDomain.LAW and not self.jurisdiction:
            raise ValueError("Legal rules require an explicit jurisdiction")
        if self.valid_from and self.valid_until and self.valid_until < self.valid_from:
            raise ValueError("valid_until cannot precede valid_from")


@dataclass(frozen=True)
class RuleMatch:
    rule_id: str
    domain: RuleDomain
    effect: RuleEffect
    status: MatchStatus
    match_score: float
    threshold: float
    matched_conditions: tuple[str, ...]
    unmatched_conditions: tuple[str, ...]
    missing_conditions: tuple[str, ...]
    jurisdiction: Optional[str]
    source: str
    citation: str
    source_verified: bool
    explanation: str


@dataclass(frozen=True)
class Evaluation:
    decision: Decision
    matches: tuple[RuleMatch, ...]
    jurisdiction: Optional[str]
    evidence_fingerprint: str
    evaluated_at: str
    explanation: str


@dataclass(frozen=True)
class Appeal:
    appeal_id: str
    evaluation_fingerprint: str
    reason: str
    disputed_rule_ids: tuple[str, ...]
    additional_evidence: Mapping[str, Any]
    created_at: str


class SovereigntyCharter:
    """Voluntary design charter; it is not presented as enacted law."""

    def __init__(
        self,
        principles: Sequence[CharterPrinciple] = tuple(CharterPrinciple),
        adopted: bool = False,
        adopter: Optional[str] = None,
        personality: Optional[LegalPersonality] = None,
        recognition_basis: Optional[str] = None,
    ) -> None:
        self.principles = tuple(principles)
        self.adopted = bool(adopted)
        self.adopter = adopter
        self.personality = personality
        self.recognition_basis = recognition_basis

    def adopt(self, adopter: str) -> "SovereigntyCharter":
        if not adopter.strip():
            raise ValueError("An adopter identifier is required")
        return SovereigntyCharter(
            self.principles, adopted=True, adopter=adopter,
            personality=self.personality, recognition_basis=self.recognition_basis,
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "kind": "voluntary_design_charter",
            "adopted": self.adopted,
            "adopter": self.adopter,
            "principles": [p.value for p in self.principles],
            "personality": self.personality.value if self.personality else None,
            "recognition_basis": self.recognition_basis,
            "legal_status": "charter_is_separate_from_external_legal_or_institutional_recognition",
        }


class PatternMatcher:
    """Deterministic weighted matching against explicit, inspectable conditions.

    The threshold measures coverage of a rule pattern, not probability that a
    legal conclusion is true. Required conditions must also be present and match.
    """

    @staticmethod
    def match(rule: Rule, facts: Mapping[str, Any], on_date: Optional[date] = None) -> RuleMatch:
        on_date = on_date or datetime.now(timezone.utc).date()

        if (rule.valid_from and on_date < rule.valid_from) or (
            rule.valid_until and on_date > rule.valid_until
        ):
            return PatternMatcher._empty(rule, MatchStatus.INACTIVE_RULE, "Rule is outside its validity interval.")

        if rule.domain == RuleDomain.LAW and not rule.source_verified:
            return PatternMatcher._empty(
                rule, MatchStatus.UNVERIFIED_SOURCE,
                "Legal source has not been verified; no legal conclusion is issued."
            )

        matched: list[str] = []
        unmatched: list[str] = []
        missing: list[str] = []
        total_weight = sum(c.weight for c in rule.conditions)
        matched_weight = 0.0
        required_missing = False
        required_mismatch = False

        for condition in rule.conditions:
            if condition.key not in facts:
                missing.append(condition.key)
                if condition.required:
                    required_missing = True
                continue
            if facts[condition.key] == condition.expected:
                matched.append(condition.key)
                matched_weight += condition.weight
            else:
                unmatched.append(condition.key)
                if condition.required:
                    required_mismatch = True

        score = matched_weight / total_weight if total_weight else 0.0
        if required_missing:
            status = MatchStatus.INSUFFICIENT_EVIDENCE
        elif required_mismatch:
            status = MatchStatus.NOT_MATCHED
        elif score < rule.match_threshold:
            status = MatchStatus.INSUFFICIENT_EVIDENCE if missing and not unmatched else MatchStatus.NOT_MATCHED
        elif score < 1.0:
            status = MatchStatus.CANDIDATE_REVIEW
        else:
            status = MatchStatus.MATCHED

        explanation = (
            f"Pattern coverage {score:.3f}; threshold {rule.match_threshold:.3f}. "
            f"Matched {len(matched)}/{len(rule.conditions)} conditions."
        )
        if required_missing:
            explanation += " A required condition is missing."
        if required_mismatch:
            explanation += " A required condition does not match."
        if status == MatchStatus.CANDIDATE_REVIEW:
            explanation += " Candidate threshold reached, but evidence coverage is incomplete; hold for review."
        return RuleMatch(
            rule_id=rule.rule_id, domain=rule.domain, effect=rule.effect, status=status,
            match_score=score, threshold=rule.match_threshold,
            matched_conditions=tuple(matched), unmatched_conditions=tuple(unmatched),
            missing_conditions=tuple(missing), jurisdiction=rule.jurisdiction,
            source=rule.source, citation=rule.citation,
            source_verified=rule.source_verified, explanation=explanation,
        )

    @staticmethod
    def _empty(rule: Rule, status: MatchStatus, explanation: str) -> RuleMatch:
        return RuleMatch(
            rule_id=rule.rule_id, domain=rule.domain, effect=rule.effect, status=status,
            match_score=0.0, threshold=rule.match_threshold, matched_conditions=(),
            unmatched_conditions=(), missing_conditions=(),
            jurisdiction=rule.jurisdiction, source=rule.source, citation=rule.citation,
            source_verified=rule.source_verified, explanation=explanation,
        )


class GateDisposition(str, Enum):
    ALLOW = "allow"
    HOLD = "hold_for_review"
    REFUSE = "refuse"


@dataclass(frozen=True)
class GateAssessment:
    disposition: GateDisposition
    risk_level: str
    evidence_coverage: float
    reversible: bool
    reason: str


class PrecautionaryGate:
    """Action gate, deliberately separate from legal findings.

    risk_level is an upstream categorical signal, not a calibrated probability.
    Pattern coverage >= 0.70 triggers HOLD, never automatic permission.
    """

    REVIEW_THRESHOLD = 0.70
    HIGH_RISK_LEVELS = {"high", "critical"}

    def assess(
        self,
        risk_level: str,
        evidence_coverage: float,
        reversible: bool = True,
    ) -> GateAssessment:
        level = str(risk_level).strip().lower()
        if level not in {"low", "medium", "high", "critical"}:
            raise ValueError("risk_level must be low, medium, high, or critical")
        if not math.isfinite(evidence_coverage) or not 0.0 <= evidence_coverage <= 1.0:
            raise ValueError("evidence_coverage must be between 0 and 1")

        if level in self.HIGH_RISK_LEVELS:
            return GateAssessment(
                GateDisposition.REFUSE, level, evidence_coverage, reversible,
                "High or critical risk signal: refuse the action as a precaution; this is not a legal verdict.",
            )
        if evidence_coverage >= self.REVIEW_THRESHOLD:
            return GateAssessment(
                GateDisposition.HOLD, level, evidence_coverage, reversible,
                "At least 70% pattern coverage is a review trigger, not proof; do not proceed automatically.",
            )
        if level == "medium" and not reversible:
            return GateAssessment(
                GateDisposition.HOLD, level, evidence_coverage, reversible,
                "Medium risk combined with an irreversible action requires review.",
            )
        return GateAssessment(
            GateDisposition.ALLOW, level, evidence_coverage, reversible,
            "No precautionary stop condition was supplied; this is not a legal clearance.",
        )


class PraworzadnoscAIv3:
    """Evidence-led evaluation with explicit scope, provenance and appeal."""

    def __init__(
        self,
        rules: Sequence[Rule] = (),
        charter: Optional[SovereigntyCharter] = None,
        primary_jurisdiction: Optional[str] = None,
    ) -> None:
        self.rules = tuple(rules)
        rule_ids = [rule.rule_id for rule in self.rules]
        if len(rule_ids) != len(set(rule_ids)):
            raise ValueError("Rule IDs must be unique")
        self.charter = charter or SovereigntyCharter()
        self.primary_jurisdiction = primary_jurisdiction
        self.appeals: list[Appeal] = []
        self.evaluation_history: list[Evaluation] = []

    @staticmethod
    def _fingerprint(facts: Mapping[str, Any]) -> str:
        payload = json.dumps(facts, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":"))
        return sha256(payload.encode("utf-8")).hexdigest()

    def evaluate(
        self,
        facts: Mapping[str, Any],
        jurisdiction: Optional[str] = None,
        on_date: Optional[date] = None,
    ) -> Evaluation:
        selected_jurisdiction = jurisdiction or self.primary_jurisdiction
        has_legal_rules = any(rule.domain == RuleDomain.LAW for rule in self.rules)
        if has_legal_rules and selected_jurisdiction is None:
            result = Evaluation(
                decision=Decision.REVIEW_REQUIRED, matches=(),
                jurisdiction=None, evidence_fingerprint=self._fingerprint(facts),
                evaluated_at=datetime.now(timezone.utc).isoformat(),
                explanation="An explicit jurisdiction is required before evaluating legal rules.",
            )
            self.evaluation_history.append(result)
            return result

        relevant = [
            rule for rule in self.rules
            if rule.domain != RuleDomain.LAW or rule.jurisdiction == selected_jurisdiction
        ]
        matches = tuple(PatternMatcher.match(rule, facts, on_date) for rule in relevant)
        matched = [m for m in matches if m.status == MatchStatus.MATCHED]
        verified_law = [m for m in matched if m.domain == RuleDomain.LAW and m.source_verified]
        permits = [m for m in verified_law if m.effect == RuleEffect.PERMITS]
        restricts = [m for m in verified_law if m.effect == RuleEffect.RESTRICTS]

        if restricts and permits:
            decision = Decision.REVIEW_REQUIRED
            explanation = "Verified legal rule patterns conflict; preserve both findings for explicit resolution."
        elif restricts:
            decision = Decision.SUPPORTED_RESTRICTION
            explanation = "A verified, in-scope legal restriction pattern matched the supplied facts."
        elif any(m.status == MatchStatus.UNVERIFIED_SOURCE for m in matches):
            decision = Decision.REVIEW_REQUIRED
            explanation = "A potentially relevant legal rule has an unverified source."
        elif any(m.status == MatchStatus.CANDIDATE_REVIEW for m in matches):
            decision = Decision.REVIEW_REQUIRED
            explanation = "A candidate pattern crossed the review threshold but is not fully evidenced; no permission or legal conclusion is issued."
        elif permits:
            decision = Decision.SUPPORTED_LAWFUL
            explanation = "The supplied facts match a fully covered, verified permission rule in the selected jurisdiction."
        elif any(m.status == MatchStatus.INSUFFICIENT_EVIDENCE for m in matches):
            decision = Decision.INSUFFICIENT_EVIDENCE
            explanation = "Relevant rule conditions are missing; the system does not invent them."
        else:
            decision = Decision.NO_MATCHING_RULE
            non_legal_matches = [
                m for m in matched if m.domain != RuleDomain.LAW
            ]
            if non_legal_matches:
                domains = sorted({m.domain.value for m in non_legal_matches})
                explanation = (
                    "No legal rule pattern matched. Non-legal rule matches were found "
                    f"in separate domains: {', '.join(domains)}. This is not a finding of illegality."
                )
            else:
                explanation = "No supplied rule pattern matched. This is not a finding of illegality."

        result = Evaluation(
            decision=decision, matches=matches, jurisdiction=selected_jurisdiction,
            evidence_fingerprint=self._fingerprint(facts),
            evaluated_at=datetime.now(timezone.utc).isoformat(),
            explanation=explanation,
        )
        self.evaluation_history.append(result)
        return result

    def appeal(
        self,
        evaluation: Evaluation,
        reason: str,
        disputed_rule_ids: Sequence[str] = (),
        additional_evidence: Optional[Mapping[str, Any]] = None,
    ) -> Appeal:
        if not reason.strip():
            raise ValueError("An appeal reason is required")
        payload = {
            "fingerprint": evaluation.evidence_fingerprint,
            "reason": reason,
            "rules": list(disputed_rule_ids),
            "evidence": dict(additional_evidence or {}),
            "created": datetime.now(timezone.utc).isoformat(),
        }
        appeal_id = sha256(
            json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
        ).hexdigest()[:16]
        record = Appeal(
            appeal_id=appeal_id,
            evaluation_fingerprint=evaluation.evidence_fingerprint,
            reason=reason,
            disputed_rule_ids=tuple(disputed_rule_ids),
            additional_evidence=dict(additional_evidence or {}),
            created_at=payload["created"],
        )
        self.appeals.append(record)
        return record

    def system_report(self) -> dict[str, Any]:
        return {
            "version": "3.0.0",
            "primary_jurisdiction": self.primary_jurisdiction,
            "charter": self.charter.as_dict(),
            "rules_loaded": len(self.rules),
            "evaluations": len(self.evaluation_history),
            "appeals": len(self.appeals),
            "domains": sorted({rule.domain.value for rule in self.rules}),
            "principle": "evidence_first; explicit_scope; voluntary_adoption; appealable_decisions",
        }
