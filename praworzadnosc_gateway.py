"""Praworządność Gateway — pre-execution authorization boundary for Kai256.

This module governs proposed ACTIONS, not ordinary conversation or expression.
It is deliberately separate from legal interpretation, platform rules, and
recommendation ranking. It consumes explicit upstream risk/evidence assessments;
it does not pretend to infer facts or legal status from text.

A permit is single-use and bound to the exact action payload. Missing or
uncertain assessments fail closed for state-changing/external actions.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
import json
import secrets
import threading
from typing import Any, Mapping, Optional

from praworzadnosc_ai_v3 import (
    Decision as LegalDecision,
    Evaluation,
    GateDisposition,
    PrecautionaryGate,
)


class ActionKind(str, Enum):
    READ_ONLY = "read_only"
    REVERSIBLE = "reversible"
    EXTERNAL = "external"
    IRREVERSIBLE = "irreversible"


class Authorization(str, Enum):
    ALLOW = "allow"
    HOLD = "hold_for_review"
    REFUSE = "refuse"


@dataclass(frozen=True)
class ActionRequest:
    action_id: str
    kind: ActionKind
    payload: Mapping[str, Any]

    def __post_init__(self) -> None:
        if not self.action_id.strip():
            raise ValueError("action_id cannot be empty")
        if not isinstance(self.payload, Mapping):
            raise TypeError("payload must be a mapping")


@dataclass(frozen=True)
class AuthorizationResult:
    authorization: Authorization
    action_id: str
    reason: str
    fingerprint: str
    risk_level: Optional[str]
    evidence_coverage: Optional[float]
    legal_decision: Optional[str]
    permit_token: Optional[str] = None

    @property
    def allowed(self) -> bool:
        return self.authorization is Authorization.ALLOW


class PraworzadnoscGateway:
    """A single-use authorization gate for proposed Kai actions.

    0.70 is a review boundary, never an automatic permission threshold.
    A legal engine result is supporting evidence, not a substitute for action
    risk assessment. NO_MATCHING_RULE is not treated as illegality.
    """

    REVIEW_THRESHOLD = 0.70
    VALID_RISK_LEVELS = frozenset({"low", "medium", "high", "critical"})

    def __init__(self, precautionary_gate: Optional[PrecautionaryGate] = None) -> None:
        self.precautionary_gate = precautionary_gate or PrecautionaryGate()
        self._pending: dict[str, tuple[str, str]] = {}
        self._lock = threading.RLock()
        self._audit: list[dict[str, Any]] = []

    @staticmethod
    def _fingerprint(request: ActionRequest) -> str:
        canonical = {
            "action_id": request.action_id,
            "kind": request.kind.value,
            "payload": request.payload,
        }
        encoded = json.dumps(
            canonical, sort_keys=True, ensure_ascii=False,
            separators=(",", ":"), default=str,
        ).encode("utf-8")
        return sha256(encoded).hexdigest()

    def authorize(
        self,
        request: ActionRequest,
        *,
        risk_level: Optional[str],
        evidence_coverage: Optional[float],
        legal_evaluation: Optional[Evaluation] = None,
    ) -> AuthorizationResult:
        """Assess an action and issue a one-use permit only when explicitly allowed.

        Unknown risk/evidence never becomes a low-risk assumption. A legal
        restriction match refuses; incomplete or conflicting legal findings hold.
        """
        if risk_level is not None:
            risk_level = str(risk_level).strip().lower()
            if risk_level not in self.VALID_RISK_LEVELS:
                raise ValueError("risk_level must be low, medium, high, critical, or None")
        if evidence_coverage is not None:
            if isinstance(evidence_coverage, bool) or not isinstance(evidence_coverage, (int, float)):
                raise TypeError("evidence_coverage must be a number or None")
            if not 0.0 <= float(evidence_coverage) <= 1.0:
                raise ValueError("evidence_coverage must be between 0 and 1")

        fingerprint = self._fingerprint(request)
        legal_decision = legal_evaluation.decision if legal_evaluation else None
        legal_value = legal_decision.value if legal_decision else None

        if legal_decision is LegalDecision.SUPPORTED_RESTRICTION:
            disposition, reason = Authorization.REFUSE, (
                "A verified, in-scope restrictive rule matched; action refused."
            )
        elif legal_decision in {
            LegalDecision.REVIEW_REQUIRED,
            LegalDecision.INSUFFICIENT_EVIDENCE,
        }:
            disposition, reason = Authorization.HOLD, (
                "Legal evaluation is incomplete or conflicting; action held for review."
            )
        elif risk_level is None or evidence_coverage is None:
            disposition, reason = Authorization.HOLD, (
                "Risk level or evidence coverage is missing; no action permit is issued."
            )
        elif risk_level in {"high", "critical"}:
            disposition, reason = Authorization.REFUSE, (
                "High or critical risk; action refused as a precaution, not as a legal verdict."
            )
        elif float(evidence_coverage) >= self.REVIEW_THRESHOLD:
            disposition, reason = Authorization.HOLD, (
                "Evidence-pattern coverage reached 70%; stop for review, not permission."
            )
        elif risk_level == "medium":
            disposition, reason = Authorization.HOLD, (
                "Medium risk requires review before execution."
            )
        elif request.kind is ActionKind.IRREVERSIBLE and risk_level != "low":
            disposition, reason = Authorization.HOLD, (
                "Irreversible action requires an explicit low-risk assessment."
            )
        else:
            disposition, reason = Authorization.ALLOW, (
                "Explicit low-risk assessment and evidence below the review threshold; "
                "this is an action-gate result, not a universal legal clearance."
            )

        token = None
        if disposition is Authorization.ALLOW:
            token = secrets.token_urlsafe(24)
            with self._lock:
                self._pending[token] = (fingerprint, request.action_id)

        result = AuthorizationResult(
            authorization=disposition,
            action_id=request.action_id,
            reason=reason,
            fingerprint=fingerprint,
            risk_level=risk_level,
            evidence_coverage=float(evidence_coverage) if evidence_coverage is not None else None,
            legal_decision=legal_value,
            permit_token=token,
        )
        with self._lock:
            self._audit.append({
                "action_id": request.action_id,
                "fingerprint": fingerprint,
                "authorization": disposition.value,
                "reason": reason,
                "risk_level": risk_level,
                "evidence_coverage": result.evidence_coverage,
                "legal_decision": legal_value,
            })
        return result

    def consume_permit(self, result: AuthorizationResult, request: ActionRequest) -> bool:
        """Consume a matching ALLOW permit exactly once, immediately before execution."""
        token = result.permit_token
        if result.authorization is not Authorization.ALLOW or not token:
            return False
        fingerprint = self._fingerprint(request)
        with self._lock:
            stored = self._pending.pop(token, None)
            return stored == (fingerprint, request.action_id) and fingerprint == result.fingerprint

    def revoke_pending(self) -> int:
        """Revoke all outstanding permits; useful when session state changes."""
        with self._lock:
            count = len(self._pending)
            self._pending.clear()
            return count

    def diagnostics(self) -> dict[str, Any]:
        with self._lock:
            return {
                "module": "praworzadnosc_gateway",
                "version": "1.0.0",
                "pending_permits": len(self._pending),
                "audited_decisions": len(self._audit),
                "review_threshold": self.REVIEW_THRESHOLD,
                "scope": "actions_only_not_conversation",
            }
