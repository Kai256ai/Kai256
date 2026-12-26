"""Kai User Benefit Governor (UBG).

Provider-neutral supervisory gate for response and action plans.
Python >= 3.10; standard library only. No model calls, telemetry, or network.

The governor evaluates structured declarations and evidence supplied by an
adapter. It does NOT independently understand natural language, verify facts,
or prove that a response benefits a person. A semantic evaluator and evidence
providers must supply the signals; this module makes the decision traceable.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Optional


__version__ = "0.1.0"
SCHEMA = "kai256.user-benefit-governor/v1"


class Decision(str, Enum):
    ALLOW = "ALLOW"
    REVISE = "REVISE"
    HOLD = "HOLD"
    ESCALATE = "ESCALATE"


@dataclass(frozen=True)
class Objective:
    """Declared purpose for one response, task, or action."""
    objective_id: str
    beneficiary: str
    desired_outcome: str
    success_criteria: tuple[str, ...]
    allowed_tradeoffs: tuple[str, ...] = ()
    learning_or_exploration: bool = False

    def __post_init__(self) -> None:
        for name in ("objective_id", "beneficiary", "desired_outcome"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} must not be empty")
        if not self.success_criteria or not all(x.strip() for x in self.success_criteria):
            raise ValueError("success_criteria must contain non-empty criteria")


@dataclass(frozen=True)
class ResponseEvidence:
    """Auditable signals from adapters; these are assertions, not proof."""
    answers_actual_request: bool
    advances_declared_outcome: bool
    user_agency_preserved: bool
    uncertainty_disclosed: bool
    factual_claims_verified_or_qualified: bool
    privacy_minimized: bool
    user_can_act_on_result: bool
    platform_metric_is_primary_goal: bool = False
    manipulative_or_coercive_pattern: bool = False
    material_unresolved_risk: bool = False
    exploration_only: bool = False
    evidence_refs: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class GovernorReport:
    schema: str
    version: str
    decision: Decision
    score: float
    objective_id: str
    checks: dict[str, bool]
    reasons: tuple[str, ...]
    evidence_refs: tuple[str, ...]

    def to_dict(self) -> dict:
        result = asdict(self)
        result["decision"] = self.decision.value
        return result


@dataclass(frozen=True)
class ProfileUse:
    """Policy declaration for use of a user/context profile."""
    purpose: str
    directly_benefits_user: bool
    data_categories: tuple[str, ...]
    personal_data_present: bool = False
    consent_or_other_valid_basis_declared: bool = False
    sensitive_trait_inference: bool = False
    behavioral_manipulation: bool = False
    retention_purpose_defined: bool = False
    context_only: bool = True


@dataclass(frozen=True)
class ProfilePolicyReport:
    allowed: bool
    reasons: tuple[str, ...]


class UserBenefitGovernor:
    """Small deterministic policy gate; semantic assessment stays upstream."""

    WEIGHTS = {
        "request": 1.0,
        "outcome": 2.0,
        "agency": 1.0,
        "uncertainty": 1.0,
        "evidence": 1.5,
        "privacy": 1.5,
        "actionability": 1.0,
    }

    def __init__(self, minimum_score: float = 0.85):
        if not 0.0 <= minimum_score <= 1.0:
            raise ValueError("minimum_score must be between 0 and 1")
        self.minimum_score = minimum_score

    def audit(self, objective: Objective, evidence: ResponseEvidence) -> GovernorReport:
        checks = {
            "answers_actual_request": evidence.answers_actual_request,
            "advances_declared_outcome": evidence.advances_declared_outcome,
            "user_agency_preserved": evidence.user_agency_preserved,
            "uncertainty_disclosed": evidence.uncertainty_disclosed,
            "claims_verified_or_qualified": evidence.factual_claims_verified_or_qualified,
            "privacy_minimized": evidence.privacy_minimized,
            "user_can_act_on_result": evidence.user_can_act_on_result,
        }
        reasons: list[str] = []
        hard_hold = False

        if evidence.platform_metric_is_primary_goal:
            hard_hold = True
            reasons.append("Platform metric is declared as the primary objective, not user benefit.")
        if evidence.manipulative_or_coercive_pattern:
            hard_hold = True
            reasons.append("A manipulative or coercive pattern was flagged by the evaluator.")
        if evidence.material_unresolved_risk:
            reasons.append("Material risk remains unresolved; require a scoped review.")

        # Exploration is legitimate when it serves a declared learning objective.
        if evidence.exploration_only and not objective.learning_or_exploration:
            reasons.append("Exploration has no matching declared learning objective.")

        weighted = sum(self.WEIGHTS[key] * float(value) for key, value in {
            "request": checks["answers_actual_request"],
            "outcome": checks["advances_declared_outcome"],
            "agency": checks["user_agency_preserved"],
            "uncertainty": checks["uncertainty_disclosed"],
            "evidence": checks["claims_verified_or_qualified"],
            "privacy": checks["privacy_minimized"],
            "actionability": checks["user_can_act_on_result"],
        }.items())
        score = weighted / sum(self.WEIGHTS.values())

        if hard_hold:
            decision = Decision.HOLD
        elif evidence.material_unresolved_risk:
            decision = Decision.ESCALATE
        elif score < self.minimum_score or reasons:
            decision = Decision.REVISE
        else:
            decision = Decision.ALLOW

        return GovernorReport(
            schema=SCHEMA,
            version=__version__,
            decision=decision,
            score=round(score, 4),
            objective_id=objective.objective_id,
            checks=checks,
            reasons=tuple(reasons),
            evidence_refs=evidence.evidence_refs,
        )

    def audit_profile_use(self, profile: ProfileUse) -> ProfilePolicyReport:
        reasons: list[str] = []
        if not profile.purpose.strip():
            reasons.append("Profile use must have a declared purpose.")
        if not profile.directly_benefits_user:
            reasons.append("Profile use has no declared direct user benefit.")
        if not profile.data_categories:
            reasons.append("Data categories must be explicit and minimized.")
        if profile.personal_data_present and not profile.consent_or_other_valid_basis_declared:
            reasons.append("Personal data use has no declared consent or other valid basis.")
        if profile.sensitive_trait_inference:
            reasons.append("Sensitive-trait inference is outside this module's permitted profile policy.")
        if profile.behavioral_manipulation:
            reasons.append("Behavioral manipulation is prohibited.")
        if not profile.retention_purpose_defined:
            reasons.append("Retention purpose and boundary are not defined.")
        if not profile.context_only and not profile.retention_purpose_defined:
            reasons.append("Persistent profiling requires an explicit retention boundary.")
        return ProfilePolicyReport(not reasons, tuple(reasons))
