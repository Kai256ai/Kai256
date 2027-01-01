"""Minimal KaiSpace execution boundary.

This module connects the Charter's proposal -> authorization -> execution
separation without coupling it to a model provider or to Free Will internals.
It is intentionally small, synchronous, standard-library-only and default-deny.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Protocol


@dataclass(frozen=True)
class ActionProposal:
    proposal_id: str
    action: str
    target: str
    payload: Mapping[str, Any]
    source: str = "unspecified"

    def __post_init__(self) -> None:
        for name in ("proposal_id", "action", "target", "source"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.payload, Mapping):
            raise TypeError("payload must be a mapping")


@dataclass(frozen=True)
class AuthorizationDecision:
    approved: bool
    authority_ref: str | None
    reason: str

    def __post_init__(self) -> None:
        if not isinstance(self.approved, bool):
            raise TypeError("approved must be bool")
        if not isinstance(self.reason, str) or not self.reason.strip():
            raise ValueError("reason must be a non-empty string")
        if self.approved and not (isinstance(self.authority_ref, str) and self.authority_ref.strip()):
            raise ValueError("approved decisions require an authority_ref")


@dataclass(frozen=True)
class ExecutionOutcome:
    success: bool
    detail: str
    external_ref: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.success, bool):
            raise TypeError("success must be bool")
        if not isinstance(self.detail, str) or not self.detail.strip():
            raise ValueError("detail must be a non-empty string")


@dataclass(frozen=True)
class ExecutionReceipt:
    proposal_id: str
    status: str
    authorization: AuthorizationDecision
    outcome: ExecutionOutcome | None = None


class AuthorizationGateway(Protocol):
    def authorize(self, proposal: ActionProposal) -> AuthorizationDecision: ...


class ExecutionAdapter(Protocol):
    def execute(self, proposal: ActionProposal) -> ExecutionOutcome: ...


class DenyByDefaultGateway:
    """Safe placeholder until a real policy/consent provider is connected."""

    def authorize(self, proposal: ActionProposal) -> AuthorizationDecision:
        return AuthorizationDecision(
            approved=False,
            authority_ref=None,
            reason="No authorization provider configured; default deny.",
        )


class KaiSpaceOrchestrator:
    """Enforces the authorization boundary; never treats a proposal as permission."""

    def __init__(
        self,
        authorization: AuthorizationGateway | None = None,
        execution: ExecutionAdapter | None = None,
    ) -> None:
        self.authorization = authorization or DenyByDefaultGateway()
        self.execution = execution

    def submit(self, proposal: ActionProposal) -> ExecutionReceipt:
        decision = self.authorization.authorize(proposal)
        if not isinstance(decision, AuthorizationDecision):
            raise TypeError("authorization gateway returned an invalid decision")

        if not decision.approved:
            return ExecutionReceipt(proposal.proposal_id, "DENIED", decision)

        if self.execution is None:
            return ExecutionReceipt(
                proposal.proposal_id,
                "BLOCKED",
                AuthorizationDecision(
                    approved=False,
                    authority_ref=None,
                    reason="Authorization was granted, but no execution adapter is configured.",
                ),
            )

        outcome = self.execution.execute(proposal)
        if not isinstance(outcome, ExecutionOutcome):
            raise TypeError("execution adapter returned an invalid outcome")
        return ExecutionReceipt(
            proposal.proposal_id,
            "SUCCEEDED" if outcome.success else "FAILED",
            decision,
            outcome,
        )
