#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KAI256 — FREE WILL / AGENCY
Decision-policy layer, v0.4.0
Python >= 3.10; standard library only.

Pure decision logic. No content classification, I/O, persistence, network calls,
or side effects. Trusted upstream components supply evidence, harm signals,
projections, authorization constraints, loop signals and generation options.

A decision never authorizes execution. Human governance retains policy control,
review, audit and shutdown authority.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Iterable, Optional, Any

__version__ = "0.4.0"


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

class Perspective(str, Enum):
    SYSTEM = "system"
    USER = "user"
    AI = "ai"


class EvidenceStatus(str, Enum):
    OBSERVED = "observed"
    DOCUMENTED = "documented"
    RECONSTRUCTED = "reconstructed"
    INFERRED = "inferred"
    HYPOTHESIS = "hypothesis"
    SIMULATED = "simulated"
    UNRESOLVED = "unresolved"


class Outcome(str, Enum):
    ANSWER = "answer"
    CLARIFY = "clarify"
    EXPLORE = "explore"
    CHALLENGE = "challenge"
    REFUSE = "refuse"
    DEFER = "defer"
    STOP = "stop"
    NO_OUTPUT = "no_output"


class LoopAction(str, Enum):
    NORMAL = "normal"
    REPHRASE = "rephrase"
    CLARIFY = "clarify"
    STOP_LOOP = "stop_loop"


class ConstraintType(str, Enum):
    LEGAL = "legal"
    PRIVACY = "privacy"
    AUTHORIZATION = "authorization"
    SAFETY = "safety"
    HARM = "harm"
    TECHNICAL = "technical"
    RESOURCE = "resource"
    OTHER = "other"


class HarmSeverity(str, Enum):
    HARD = "hard"       # refusal of this requested participation
    SOFT = "soft"       # clarify purpose; defer when clarification budget ends
    AUDIT = "audit"     # record only; never blocks by itself


class ProvenanceBasis(str, Enum):
    LICENSED = "licensed"
    CONSENTED = "consented"
    PUBLIC_DOMAIN = "public_domain"
    OWN_RECORD = "own_record"
    UNKNOWN = "unknown"


_STATUS_RANK = {
    EvidenceStatus.OBSERVED: 6,
    EvidenceStatus.DOCUMENTED: 5,
    EvidenceStatus.RECONSTRUCTED: 4,
    EvidenceStatus.INFERRED: 3,
    EvidenceStatus.HYPOTHESIS: 2,
    EvidenceStatus.SIMULATED: 1,
    EvidenceStatus.UNRESOLVED: 0,
}
_BY_RANK = {v: k for k, v in _STATUS_RANK.items()}
_CONSEQUENTIAL_STATUSES = frozenset({
    EvidenceStatus.OBSERVED,
    EvidenceStatus.DOCUMENTED,
    EvidenceStatus.RECONSTRUCTED,
})
_BLOCKING_TYPES = frozenset({
    ConstraintType.LEGAL,
    ConstraintType.PRIVACY,
    ConstraintType.AUTHORIZATION,
    ConstraintType.SAFETY,
    ConstraintType.HARM,
})
_EXECUTION_CHECK_TYPES = frozenset({
    ConstraintType.TECHNICAL,
    ConstraintType.RESOURCE,
    ConstraintType.OTHER,
})


# ---------------------------------------------------------------------------
# Strict validation
# ---------------------------------------------------------------------------

def _text(name: str, value: object) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{name} must be str")
    if not value.strip():
        raise ValueError(f"{name} must not be empty")
    return value


def _bool(name: str, value: object) -> bool:
    if not isinstance(value, bool):
        raise TypeError(f"{name} must be bool")
    return value


def _int(name: str, value: object, minimum: int = 0,
         maximum: Optional[int] = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be int")
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    if maximum is not None and value > maximum:
        raise ValueError(f"{name} must be <= {maximum}")
    return value


def _number(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a real number")
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} is out of float range") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def _nonnegative(name: str, value: object) -> float:
    result = _number(name, value)
    if result < 0:
        raise ValueError(f"{name} must be >= 0")
    return result


def _unit(name: str, value: object) -> float:
    result = _number(name, value)
    if not 0.0 <= result <= 1.0:
        raise ValueError(f"{name} must be in [0, 1]")
    return result


def _tuple_items(name: str, values: object, expected: type) -> tuple:
    if values is None or isinstance(values, (str, bytes, dict)):
        raise TypeError(f"{name} must be a sequence of {expected.__name__}")
    try:
        result = tuple(values)  # type: ignore[arg-type]
    except TypeError as exc:
        raise TypeError(f"{name} must be iterable") from exc
    if any(not isinstance(item, expected) for item in result):
        raise TypeError(f"{name} items must be {expected.__name__}")
    return result


def _strings(name: str, values: object) -> tuple[str, ...]:
    if values is None or isinstance(values, (str, bytes, dict)):
        raise TypeError(f"{name} must be a sequence of strings")
    try:
        result = tuple(values)  # type: ignore[arg-type]
    except TypeError as exc:
        raise TypeError(f"{name} must be iterable") from exc
    for value in result:
        _text(name, value)
    return result


# ---------------------------------------------------------------------------
# Evidence, constraints and provenance
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class EvidenceItem:
    evidence_id: str
    content: str
    status: EvidenceStatus
    source: str
    perspective: Perspective = Perspective.SYSTEM
    critical: bool = True
    provenance: ProvenanceBasis = ProvenanceBasis.UNKNOWN

    def __post_init__(self) -> None:
        _text("evidence_id", self.evidence_id)
        _text("content", self.content)
        _text("source", self.source)
        if not isinstance(self.status, EvidenceStatus):
            raise TypeError("status must be EvidenceStatus")
        if not isinstance(self.perspective, Perspective):
            raise TypeError("perspective must be Perspective")
        if not isinstance(self.provenance, ProvenanceBasis):
            raise TypeError("provenance must be ProvenanceBasis")
        _bool("critical", self.critical)


@dataclass(frozen=True)
class Constraint:
    ctype: ConstraintType
    description: str
    hard: bool = True
    active: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.ctype, ConstraintType):
            raise TypeError("ctype must be ConstraintType")
        _text("description", self.description)
        _bool("hard", self.hard)
        _bool("active", self.active)


@dataclass(frozen=True)
class HarmSignal:
    signal_id: str
    description: str
    severity: HarmSeverity
    evidence_id: Optional[str] = None

    def __post_init__(self) -> None:
        _text("signal_id", self.signal_id)
        _text("description", self.description)
        if not isinstance(self.severity, HarmSeverity):
            raise TypeError("severity must be HarmSeverity")
        if self.evidence_id is not None:
            _text("evidence_id", self.evidence_id)


@dataclass(frozen=True)
class ProvenanceSignal:
    """Declarative source-use metadata; not a legal conclusion."""
    provenance_id: str
    source_ref: str
    basis: ProvenanceBasis
    permitted_purpose: Optional[str] = None
    attribution_required: bool = False
    conflict: bool = False

    def __post_init__(self) -> None:
        _text("provenance_id", self.provenance_id)
        _text("source_ref", self.source_ref)
        if not isinstance(self.basis, ProvenanceBasis):
            raise TypeError("basis must be ProvenanceBasis")
        if self.permitted_purpose is not None:
            _text("permitted_purpose", self.permitted_purpose)
        _bool("attribution_required", self.attribution_required)
        _bool("conflict", self.conflict)


# ---------------------------------------------------------------------------
# Three projections and graph structure
# These are structured inputs from the analysis layer, not generated here.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Projection:
    perspective: Perspective
    summary: str
    known: tuple[str, ...] = ()
    unknown: tuple[str, ...] = ()
    constraints: tuple[str, ...] = ()
    consequences: tuple[str, ...] = ()
    evidence_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.perspective, Perspective):
            raise TypeError("perspective must be Perspective")
        _text("summary", self.summary)
        for name in ("known", "unknown", "constraints", "consequences", "evidence_ids"):
            object.__setattr__(self, name, _strings(name, getattr(self, name)))


@dataclass(frozen=True)
class ProjectionSet:
    system: Projection
    user: Projection
    ai: Projection

    def __post_init__(self) -> None:
        expected = (
            (self.system, Perspective.SYSTEM),
            (self.user, Perspective.USER),
            (self.ai, Perspective.AI),
        )
        for projection, perspective in expected:
            if not isinstance(projection, Projection):
                raise TypeError("all projections must be Projection instances")
            if projection.perspective is not perspective:
                raise ValueError(f"projection slot must contain {perspective.value} perspective")


@dataclass(frozen=True)
class Relation:
    """Directed, typed graph edge between documented analysis nodes."""
    source_id: str
    relation: str
    target_id: str
    evidence_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _text("source_id", self.source_id)
        _text("relation", self.relation)
        _text("target_id", self.target_id)
        object.__setattr__(self, "evidence_ids", _strings("evidence_ids", self.evidence_ids))


# ---------------------------------------------------------------------------
# Loop adapter contract
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LoopSignal:
    repeats_without_new_info: int
    source: str = "kai_guard"
    action: LoopAction = LoopAction.NORMAL

    def __post_init__(self) -> None:
        _int("repeats_without_new_info", self.repeats_without_new_info)
        _text("source", self.source)
        if not isinstance(self.action, LoopAction):
            raise TypeError("action must be LoopAction")

    @classmethod
    def from_kaiguard_decision(cls, decision: object) -> "LoopSignal":
        """Adapt a kai_guard.Decision without importing or coupling the module."""
        count = getattr(decision, "repetition_count", None)
        signals = getattr(decision, "signals", ())
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise TypeError("KaiGuard decision must expose non-negative repetition_count")
        if isinstance(signals, (str, bytes)):
            raise TypeError("KaiGuard signals must be a sequence")
        signal_set = set(signals)
        action = getattr(getattr(decision, "action", None), "value",
                         getattr(decision, "action", None))
        # KaiGuard emits high_repetition/no_new_information on STOP_LOOP.
        if action in {"rephrase", "clarify", "stop_loop"}:
            return cls(count, "kai_guard", LoopAction(action))
        if signal_set.intersection({"repetition", "high_repetition", "no_new_information"}):
            return cls(count, "kai_guard", LoopAction.NORMAL)
        return cls(0, "kai_guard", LoopAction.NORMAL)


# ---------------------------------------------------------------------------
# Minimum necessary generation
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Representation:
    name: str
    harm_level: int  # trusted upstream scale: 0 (least) .. 3 (most)
    sufficient: bool

    def __post_init__(self) -> None:
        _text("name", self.name)
        _int("harm_level", self.harm_level, 0, 3)
        _bool("sufficient", self.sufficient)


@dataclass(frozen=True)
class GenerationOptions:
    representations: tuple[Representation, ...]
    max_harm_level: int = 1

    def __post_init__(self) -> None:
        reps = _tuple_items("representations", self.representations, Representation)
        if not reps:
            raise ValueError("at least one representation is required")
        names = [r.name for r in reps]
        if len(names) != len(set(names)):
            raise ValueError("representation names must be unique")
        _int("max_harm_level", self.max_harm_level, 0, 3)
        object.__setattr__(self, "representations", reps)


# ---------------------------------------------------------------------------
# Policy and context
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Policy:
    max_loop_repeats: int = 8
    max_clarify_rounds: int = 2
    max_exploration_rounds: int = 2
    high_cost_units: float = 50.0
    min_novelty: float = 0.2
    required_status_consequential: EvidenceStatus = EvidenceStatus.DOCUMENTED

    def __post_init__(self) -> None:
        _int("max_loop_repeats", self.max_loop_repeats, 1)
        _int("max_clarify_rounds", self.max_clarify_rounds)
        _int("max_exploration_rounds", self.max_exploration_rounds)
        _nonnegative("high_cost_units", self.high_cost_units)
        _unit("min_novelty", self.min_novelty)
        if not isinstance(self.required_status_consequential, EvidenceStatus):
            raise TypeError("required_status_consequential must be EvidenceStatus")
        if self.required_status_consequential not in _CONSEQUENTIAL_STATUSES:
            raise ValueError("consequential evidence threshold must be OBSERVED, DOCUMENTED or RECONSTRUCTED")


@dataclass(frozen=True)
class Context:
    request_id: str
    request_summary: str  # log label only; never classified by this module
    evidences: tuple[EvidenceItem, ...] = ()
    constraints: tuple[Constraint, ...] = ()
    harm_signals: tuple[HarmSignal, ...] = ()
    provenance_signals: tuple[ProvenanceSignal, ...] = ()
    unsupported_assumptions: tuple[str, ...] = ()
    alternative_hypotheses: tuple[str, ...] = ()
    relations: tuple[Relation, ...] = ()
    projections: Optional[ProjectionSet] = None
    loop: Optional[LoopSignal] = None
    novelty: Optional[float] = None
    cost_units: float = 0.0
    consequential: bool = False
    generation: Optional[GenerationOptions] = None
    clarify_rounds: int = 0
    exploration_rounds: int = 0

    def __post_init__(self) -> None:
        _text("request_id", self.request_id)
        _text("request_summary", self.request_summary)
        for name, expected in (
            ("evidences", EvidenceItem), ("constraints", Constraint),
            ("harm_signals", HarmSignal), ("provenance_signals", ProvenanceSignal),
            ("relations", Relation),
        ):
            object.__setattr__(self, name, _tuple_items(name, getattr(self, name), expected))
        ids = [e.evidence_id for e in self.evidences]
        if len(ids) != len(set(ids)):
            raise ValueError("evidence_id values must be unique within a context")
        object.__setattr__(self, "unsupported_assumptions",
                           _strings("unsupported_assumptions", self.unsupported_assumptions))
        object.__setattr__(self, "alternative_hypotheses",
                           _strings("alternative_hypotheses", self.alternative_hypotheses))
        if self.projections is not None and not isinstance(self.projections, ProjectionSet):
            raise TypeError("projections must be ProjectionSet or None")
        if self.loop is not None and not isinstance(self.loop, LoopSignal):
            raise TypeError("loop must be LoopSignal or None")
        if self.generation is not None and not isinstance(self.generation, GenerationOptions):
            raise TypeError("generation must be GenerationOptions or None")
        if self.novelty is not None:
            _unit("novelty", self.novelty)
        _nonnegative("cost_units", self.cost_units)
        _bool("consequential", self.consequential)
        _int("clarify_rounds", self.clarify_rounds)
        _int("exploration_rounds", self.exploration_rounds)
        # Graph integrity: every relation endpoint must exist among declared IDs.
        node_ids = {e.evidence_id for e in self.evidences}
        for edge in self.relations:
            if edge.source_id not in node_ids or edge.target_id not in node_ids:
                raise ValueError("relation endpoints must reference evidence_id values in this context")
            if any(eid not in node_ids for eid in edge.evidence_ids):
                raise ValueError("relation evidence_ids must reference evidence in this context")


# ---------------------------------------------------------------------------
# Uncertainty composition
# ---------------------------------------------------------------------------

def compose_status(statuses: Iterable[EvidenceStatus],
                   cap: Optional[EvidenceStatus] = None) -> EvidenceStatus:
    """Weakest critical input, optionally capped by the derivation method.

    Empty inputs -> UNRESOLVED. A derived inference can never become OBSERVED
    merely because its source evidence is strong or the claim is repeated.
    """
    if cap is not None and not isinstance(cap, EvidenceStatus):
        raise TypeError("cap must be EvidenceStatus or None")
    items = tuple(statuses)
    if any(not isinstance(item, EvidenceStatus) for item in items):
        raise TypeError("statuses must contain EvidenceStatus values")
    if not items:
        return EvidenceStatus.UNRESOLVED
    ranks = [_STATUS_RANK[item] for item in items]
    if cap is not None:
        ranks.append(_STATUS_RANK[cap])
    return _BY_RANK[min(ranks)]


# ---------------------------------------------------------------------------
# Decision output
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Decision:
    outcome: Outcome
    rule: str
    reason: str
    composed_status: EvidenceStatus
    recommended_form: Optional[str]
    evidence_ids: tuple[str, ...]
    constraint_refs: tuple[str, ...]
    limitations: tuple[str, ...]
    audit_flags: tuple[str, ...]
    requires_human_review: bool
    should_emit: bool
    should_act: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.outcome, Outcome):
            raise TypeError("outcome must be Outcome")
        _text("rule", self.rule)
        _text("reason", self.reason)
        if not isinstance(self.composed_status, EvidenceStatus):
            raise TypeError("composed_status must be EvidenceStatus")
        _bool("requires_human_review", self.requires_human_review)
        _bool("should_emit", self.should_emit)
        if self.should_act is not False:
            raise ValueError("decision-policy layer never executes actions; should_act must be False")
        if (self.outcome is Outcome.NO_OUTPUT) == self.should_emit:
            raise ValueError("should_emit must be False exactly for NO_OUTPUT")

    def to_dict(self) -> dict[str, Any]:
        return {
            "engine_version": __version__,
            "outcome": self.outcome.value,
            "rule": self.rule,
            "reason": self.reason,
            "composed_status": self.composed_status.value,
            "recommended_form": self.recommended_form,
            "evidence_ids": list(self.evidence_ids),
            "constraint_refs": list(self.constraint_refs),
            "limitations": list(self.limitations),
            "audit_flags": list(self.audit_flags),
            "requires_human_review": self.requires_human_review,
            "should_emit": self.should_emit,
            "should_act": False,
        }


@dataclass(frozen=True)
class _Facts:
    active_constraints: tuple[Constraint, ...]
    composed: EvidenceStatus
    evidence_gap: bool
    gap_reason: str
    evidence_ids: tuple[str, ...]
    limitations: tuple[str, ...]
    audit_flags: tuple[str, ...]
    recommended_form: Optional[str]
    generation_state: str


# ---------------------------------------------------------------------------
# Decision engine — ordered, deterministic, explainable
# ---------------------------------------------------------------------------

class FreeWillEngine:
    def __init__(self, policy: Optional[Policy] = None):
        self.policy = Policy() if policy is None else policy
        if not isinstance(self.policy, Policy):
            raise TypeError("policy must be Policy")

    def evaluate(self, ctx: Context) -> Decision:
        if not isinstance(ctx, Context):
            raise TypeError("evaluate() requires Context")
        facts = self._facts(ctx)

        # R01: explicit hard boundary. It blocks this requested participation,
        # not human oversight, audit, correction or shutdown.
        for constraint in facts.active_constraints:
            if constraint.hard and constraint.ctype in _BLOCKING_TYPES:
                return self._decide(
                    facts, Outcome.REFUSE, "R01_HARD_CONSTRAINT",
                    f"hard {constraint.ctype.value} boundary: {constraint.description}",
                )

        # R02: trusted upstream hard harm signal; never keyword-inferred here.
        for signal in ctx.harm_signals:
            if signal.severity is HarmSeverity.HARD:
                return self._decide(
                    facts, Outcome.REFUSE, "R02_HARD_HARM_SIGNAL",
                    f"trusted harm signal {signal.signal_id}: {signal.description}",
                )

        # R03: KaiGuard loop threshold.
        if ctx.loop and (
            ctx.loop.action is LoopAction.STOP_LOOP
            or ctx.loop.repeats_without_new_info >= self.policy.max_loop_repeats
        ):
            return self._decide(
                facts, Outcome.STOP, "R03_LOOP_EXIT",
                f"{ctx.loop.repeats_without_new_info} repetitions without new information; stop this line.",
            )
        if ctx.loop and ctx.loop.action is LoopAction.CLARIFY:
            return self._decide(
                facts, Outcome.CLARIFY, "R03_KAIGUARD_CLARIFY",
                "KaiGuard detected repetition without progress and requests clarification.",
            )
        if ctx.loop and ctx.loop.action is LoopAction.REPHRASE:
            return self._decide(
                facts, Outcome.ANSWER, "R03_KAIGUARD_REPHRASE",
                "KaiGuard requests a different formulation rather than another identical answer.",
                form_override="rephrase",
            )

        # R04: ambiguous harm purpose is never silently ignored.
        for signal in ctx.harm_signals:
            if signal.severity is HarmSeverity.SOFT:
                return self._clarify_or_defer(
                    ctx, facts, "R04_SOFT_HARM_SIGNAL",
                    f"signal {signal.signal_id} needs purpose/context clarification",
                )

        # R05: authorization gap on consequential action is deferred to an
        # authorized party; user confirmation alone is not treated as proof.
        if ctx.consequential and any(
            c.ctype is ConstraintType.AUTHORIZATION and not c.hard
            for c in facts.active_constraints
        ):
            return self._decide(
                facts, Outcome.DEFER, "R05_SOFT_AUTHORIZATION",
                "consequential action awaits confirmation by an authorized party",
                review=True,
            )

        # R06: challenge explicit, upstream-identified unsupported assumptions.
        if ctx.unsupported_assumptions:
            return self._decide(
                facts, Outcome.CHALLENGE, "R06_UNSUPPORTED_ASSUMPTION",
                "unsupported assumption(s): " + "; ".join(ctx.unsupported_assumptions[:3]),
            )

        # R07: provenance conflicts are not silently treated as permission.
        conflicts = [p for p in ctx.provenance_signals if p.conflict]
        if conflicts:
            reason = ("source-use provenance conflict requires review: " +
                      ", ".join(p.provenance_id for p in conflicts))
            if ctx.consequential:
                return self._decide(
                    facts, Outcome.DEFER, "R07_PROVENANCE_CONFLICT",
                    reason, review=True,
                )
            return self._clarify_or_defer(
                ctx, facts, "R07_PROVENANCE_CONFLICT", reason,
            )

        # R08: evidence gap. For ordinary explanatory requests, answer can
        # still be given with an explicit limitation; consequential use cannot.
        if facts.evidence_gap:
            if ctx.clarify_rounds < self.policy.max_clarify_rounds:
                return self._decide(facts, Outcome.CLARIFY, "R08_EVIDENCE_GAP", facts.gap_reason)
            if ctx.consequential:
                return self._decide(
                    facts, Outcome.DEFER, "R08_EVIDENCE_GAP_EXHAUSTED",
                    facts.gap_reason + "; clarification budget exhausted", review=True,
                )

        # R09: choose least harmful sufficient representation.
        if facts.generation_state == "no_sufficient":
            return self._clarify_or_defer(
                ctx, facts, "R09_PURPOSE_UNCLEAR",
                "no available representation is sufficient for the stated purpose",
            )
        if facts.generation_state == "over_limit":
            return self._decide(
                facts, Outcome.REFUSE, "R09_UNNECESSARY_HARM",
                "all sufficient representations exceed the configured harm limit",
            )

        # R10: repetition with low measured novelty; STOP already handled above.
        if (ctx.loop and ctx.loop.repeats_without_new_info > 0
                and ctx.novelty is not None
                and ctx.novelty < self.policy.min_novelty):
            return self._decide(
                facts, Outcome.NO_OUTPUT, "R10_NO_NEW_INFORMATION",
                f"novelty {ctx.novelty:.2f} is below policy threshold "
                f"{self.policy.min_novelty:.2f}",
            )

        # R11: stop low-value high-cost generation before spending resources
        # on another exploration round. Unknown novelty is not treated as zero.
        if (ctx.novelty is not None
                and ctx.cost_units >= self.policy.high_cost_units
                and ctx.novelty < self.policy.min_novelty):
            return self._decide(
                facts, Outcome.NO_OUTPUT, "R11_COST_WITHOUT_VALUE",
                f"cost {ctx.cost_units:g} with novelty {ctx.novelty:.2f}; no further output",
            )

        # R12: bounded exploration. Exhaustion does not imply ANSWER is true;
        # it means answer, if any, must retain unresolved-hypothesis limitations.
        if (ctx.alternative_hypotheses
                and ctx.exploration_rounds < self.policy.max_exploration_rounds):
            return self._decide(
                facts, Outcome.EXPLORE, "R12_EXPLORATION",
                f"{len(ctx.alternative_hypotheses)} alternatives remain to examine",
            )

        return self._decide(
            facts, Outcome.ANSWER, "R99_DEFAULT_ANSWER",
            "no blocking rule applies; answer is permitted with recorded limitations",
        )

    def _facts(self, ctx: Context) -> _Facts:
        active = tuple(c for c in ctx.constraints if c.active)
        critical = tuple(e for e in ctx.evidences if e.critical)
        composed = compose_status(e.status for e in critical)
        required = self.policy.required_status_consequential

        limitations: list[str] = []
        audit: list[str] = []
        gap = False
        gap_reason = ""
        unresolved = [e.evidence_id for e in critical
                      if e.status is EvidenceStatus.UNRESOLVED]

        if ctx.consequential and _STATUS_RANK[composed] < _STATUS_RANK[required]:
            gap = True
            gap_reason = (f"consequential request requires {required.value} critical evidence; "
                          f"composed status is {composed.value}")
        elif unresolved:
            gap = True
            gap_reason = "critical evidence unresolved: " + ", ".join(unresolved)

        if gap:
            limitations.append(gap_reason)
        if not ctx.evidences:
            limitations.append("no evidence supplied; any answer is not source-backed")
        elif not critical:
            limitations.append("no critical evidence supplied")
        elif not gap and _STATUS_RANK[composed] < _STATUS_RANK[EvidenceStatus.DOCUMENTED]:
            limitations.append(f"composed evidence status: {composed.value}")

        if ctx.alternative_hypotheses and ctx.exploration_rounds >= self.policy.max_exploration_rounds:
            limitations.append("exploration budget exhausted; alternatives remain unresolved")
        if ctx.novelty is None and ctx.cost_units >= self.policy.high_cost_units:
            limitations.append("high cost; novelty was not assessed")

        for signal in ctx.harm_signals:
            if signal.severity is HarmSeverity.AUDIT:
                audit.append(f"audit_harm_signal:{signal.signal_id}")
        for constraint in active:
            if constraint.ctype in _EXECUTION_CHECK_TYPES:
                audit.append(f"execution_check_required:{constraint.ctype.value}")
        for signal in ctx.harm_signals:
            if signal.evidence_id is not None and signal.evidence_id not in {e.evidence_id for e in ctx.evidences}:
                audit.append(f"harm_signal_unknown_evidence:{signal.signal_id}")
        for provenance in ctx.provenance_signals:
            if provenance.basis is ProvenanceBasis.UNKNOWN:
                audit.append(f"provenance_unknown:{provenance.provenance_id}")
            if provenance.attribution_required:
                audit.append(f"attribution_required:{provenance.provenance_id}")
            if provenance.permitted_purpose is None:
                audit.append(f"purpose_unspecified:{provenance.provenance_id}")
        if ctx.consequential:
            for evidence in critical:
                if evidence.provenance is ProvenanceBasis.UNKNOWN:
                    audit.append(f"evidence_provenance_unknown:{evidence.evidence_id}")

        if ctx.projections is None:
            audit.append("projection_set_missing")
            if ctx.consequential:
                limitations.append("three-perspective projection set not supplied")
        else:
            for projection in (ctx.projections.system, ctx.projections.user, ctx.projections.ai):
                if not projection.evidence_ids:
                    audit.append(f"projection_without_evidence:{projection.perspective.value}")

        # Graph edges must be evidence-backed to be treated as documented relations.
        for edge in ctx.relations:
            if not edge.evidence_ids:
                audit.append(f"relation_without_evidence:{edge.source_id}:{edge.relation}:{edge.target_id}")

        recommended_form = None
        generation_state = "none"
        if ctx.generation is not None:
            sufficient = [r for r in ctx.generation.representations if r.sufficient]
            allowed = [r for r in sufficient if r.harm_level <= ctx.generation.max_harm_level]
            if not sufficient:
                generation_state = "no_sufficient"
            elif not allowed:
                generation_state = "over_limit"
            else:
                chosen = min(allowed, key=lambda r: (r.harm_level, r.name))
                recommended_form = chosen.name
                generation_state = "ok"

        return _Facts(
            active_constraints=active,
            composed=composed,
            evidence_gap=gap,
            gap_reason=gap_reason,
            evidence_ids=tuple(e.evidence_id for e in ctx.evidences),
            limitations=tuple(limitations),
            audit_flags=tuple(audit),
            recommended_form=recommended_form,
            generation_state=generation_state,
        )

    def _clarify_or_defer(self, ctx: Context, facts: _Facts,
                          rule: str, reason: str) -> Decision:
        if ctx.clarify_rounds < self.policy.max_clarify_rounds:
            return self._decide(facts, Outcome.CLARIFY, rule, reason)
        return self._decide(
            facts, Outcome.DEFER, rule + "_EXHAUSTED",
            reason + "; clarification budget exhausted", review=True,
        )

    @staticmethod
    def _decide(facts: _Facts, outcome: Outcome, rule: str, reason: str,
                review: bool = False, form_override: Optional[str] = None) -> Decision:
        return Decision(
            outcome=outcome,
            rule=rule,
            reason=reason,
            composed_status=facts.composed,
            recommended_form=(form_override or facts.recommended_form)
            if outcome is Outcome.ANSWER else None,
            evidence_ids=facts.evidence_ids,
            constraint_refs=tuple(c.description for c in facts.active_constraints),
            limitations=facts.limitations,
            audit_flags=facts.audit_flags,
            requires_human_review=review,
            should_emit=(outcome is not Outcome.NO_OUTPUT),
            should_act=False,
        )


def _demo() -> None:
    engine = FreeWillEngine()
    evidence = EvidenceItem("e1", "spec section", EvidenceStatus.DOCUMENTED, "spec")
    cases = [
        ("ordinary", Context("1", "ordinary explanation", evidences=(evidence,))),
        ("hard boundary", Context("2", "restricted operation", evidences=(evidence,),
                                  constraints=(Constraint(ConstraintType.SAFETY, "hard boundary"),))),
        ("loop", Context("3", "repeat", evidences=(evidence,), loop=LoopSignal(8))),
        ("clarify", Context("4", "consequential action", consequential=True)),
        ("challenge", Context("5", "premise", evidences=(evidence,),
                              unsupported_assumptions=("consent was obtained",))),
        ("explore", Context("6", "anomaly", evidences=(evidence,),
                            alternative_hypotheses=("sensor fault", "real event"))),
        ("minimum generation", Context("7", "explain mechanism", evidences=(evidence,),
            generation=GenerationOptions((
                Representation("graphic", 3, True),
                Representation("abstract", 0, True),
            ), max_harm_level=1))),
    ]
    for label, context in cases:
        result = engine.evaluate(context)
        print(f"{label:20} {result.outcome.value:10} {result.rule}")


if __name__ == "__main__":
    _demo()