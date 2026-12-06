#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ai_glasses.py — AI Glasses / Okularki  v0.4.0
Multi-Scale Multi-Projection Perception (MSMPP). Perception layer only.

Guarantees (enforced in code, covered by test_ai_glasses.py):
  G1  Every projection cites a registered EvidenceRef; every interpretation
      cites registered projections. This is traceability, not proof that the
      cited material semantically supports the interpretation.
  G2  Divergences are preserved. Overlays never drop a subject's projections.
  G3  An interpretation's claim_status is always HYPOTHESIS ("It looks like").
      Evidence status is reported separately and is capped by divergences and
      by transformation lineage.
  G4  AI-facing module: it organizes what an AI can observe about actions,
      events and patterns. It is not a tool for rating or instructing people.
  G5  Human context is referenced, never scored or serialized by as_signal().
      No mandatory humanity-scale view is imposed. Callers control retention.
  G6  A declaration is never execution evidence. Declared-only claims are flagged.
  G7  Self-observation is computed from what was actually cited and ignored.
  G8  AI engagement (continue / pause / decline / unresolved) is separate from
      the observation. A refusal does not imply a judgment about a person.
  G9  Deterministic: identical inputs give identical ids and identical signals.
  G10 Summary counts unique divergence events, not duplicate appearances.

NOT guaranteed: that any statement is true; semantic equivalence of free text;
authenticity of sources; correctness of claim_key assignment (a human decision).

Does not itself perceive raw media or infer private intent. An upstream AI/perception
adapter must supply structured projections of observed actions, events or patterns.
This module organizes and compares those projections; it does not execute actions
or judge people. Projection.value accepts scalar values, not binary/container objects.
Python >= 3.10, standard library only.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional, Sequence, Union

__version__ = "0.4.0"

Value = Union[str, int, float, bool]


# ---------------------------------------------------------------------------
# Enums and constants
# ---------------------------------------------------------------------------

class Scale(str, Enum):
    BIG = "big_global"
    HUMANITY = "humanity"
    MICRO = "micro_execution"


class Space(str, Enum):
    NUMERIC = "numeric"
    TEMPORAL = "temporal"
    SEMANTIC = "semantic"
    RELATIONAL = "relational"
    PERCEPTUAL = "perceptual"
    PERSPECTIVE = "perspective"
    DECLARATION = "declaration"
    EXECUTION = "execution"
    TRANSFORMATION = "transformation"


class EpistemicStatus(str, Enum):
    OBSERVED = "observed"
    DOCUMENTED = "documented"
    RECONSTRUCTED = "reconstructed"
    INFERRED = "inferred"
    HYPOTHESIS = "hypothesis"
    SIMULATED = "simulated"
    UNRESOLVED = "unresolved"


class AIEngagement(str, Enum):
    """AI-side operational choice; never a judgment about the person."""
    CONTINUE = "continue"
    PAUSE = "pause"
    DECLINE = "decline"
    UNRESOLVED = "unresolved"


class DivergenceKind(str, Enum):
    DISAGREEMENT = "disagreement"
    DECLARATION_EXECUTION_DIVERGENCE = "declaration_execution_divergence"
    UNVERIFIED_DECLARATION = "unverified_declaration"


_RANK = {
    EpistemicStatus.OBSERVED: 6,
    EpistemicStatus.DOCUMENTED: 5,
    EpistemicStatus.RECONSTRUCTED: 4,
    EpistemicStatus.INFERRED: 3,
    EpistemicStatus.HYPOTHESIS: 2,
    EpistemicStatus.SIMULATED: 1,
    EpistemicStatus.UNRESOLVED: 0,
}
_BY_RANK = {rank: status for status, rank in _RANK.items()}

RULE_CITE = "cite_only_registered_projections"
RULE_PRESERVE = "preserve_divergences"
RULE_HYPOTHESIS = "claim_status_hypothesis"
RULE_DECLARATION = "declaration_is_not_execution"
RULE_LINEAGE = "transformation_lineage_disclosed"
RULE_HUMAN = "human_context_referenced_not_scored"
RULE_AI_AGENCY = "ai_engagement_is_explicit_and_separate_from_observation"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _text(name: str, value: object, max_len: int = 512) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{name} must be str")
    if not value.strip():
        raise ValueError(f"{name} must not be empty")
    if len(value) > max_len:
        raise ValueError(f"{name} exceeds {max_len} characters")
    return value


def _norm(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def _value(name: str, value: object) -> Value:
    """Scalars only. Bytes and containers are refused: raw media never enters here."""
    if isinstance(value, (bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{name} must be finite")
        return value
    if isinstance(value, str):
        return _text(name, value, max_len=4096)
    raise TypeError(f"{name} must be str, int, float or bool; got {type(value).__name__}")


def _canon(value: Value) -> str:
    """Comparison key. Text is normalised; numbers compare exactly, without tolerance."""
    if isinstance(value, str):
        return "s:" + _norm(value)
    return f"{type(value).__name__}:{value!r}"


def _value_set(members: Sequence["Projection"]) -> frozenset:
    return frozenset(_canon(p.value) for p in members)


def _digest(prefix: str, payload: object) -> str:
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return f"{prefix}_{hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]}"


def compose_status(statuses, cap: Optional[EpistemicStatus] = None) -> EpistemicStatus:
    """Weakest-link composition with an optional cap.
    No inputs -> UNRESOLVED. The cap models a derivation step: a conclusion
    reached through a weakened link cannot be reported stronger than the cap."""
    items = list(statuses)
    for s in items:
        if not isinstance(s, EpistemicStatus):
            raise TypeError("statuses must contain EpistemicStatus values")
    if cap is not None and not isinstance(cap, EpistemicStatus):
        raise TypeError("cap must be EpistemicStatus or None")
    if not items:
        return EpistemicStatus.UNRESOLVED
    ranks = [_RANK[s] for s in items]
    if cap is not None:
        ranks.append(_RANK[cap])
    return _BY_RANK[min(ranks)]


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class EvidenceRef:
    evidence_id: str
    source_type: str
    locator: str
    origin_group: Optional[str] = None
    content_sha256: Optional[str] = None

    def __post_init__(self) -> None:
        _text("evidence_id", self.evidence_id, 256)
        _text("source_type", self.source_type, 256)
        _text("locator", self.locator, 4096)
        if self.origin_group is not None:
            _text("origin_group", self.origin_group, 256)
        if self.content_sha256 is not None:
            digest = _text("content_sha256", self.content_sha256, 64).lower()
            if not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError("content_sha256 must be 64 hex characters")
            object.__setattr__(self, "content_sha256", digest)


@dataclass(frozen=True)
class HumanContext:
    """In-process context record; never scored or serialized by as_signal().
    The summary remains in process memory, so callers must apply retention controls."""
    person_ref: str
    situation_summary: str
    known_constraints: tuple[str, ...] = ()
    history_ref: Optional[str] = None

    def __post_init__(self) -> None:
        _text("person_ref", self.person_ref, 256)
        _text("situation_summary", self.situation_summary, 4096)
        if isinstance(self.known_constraints, str) or not isinstance(
            self.known_constraints, (tuple, list)
        ):
            raise TypeError("known_constraints must be a tuple or list of str")
        items = tuple(_text("known_constraint", c, 512) for c in self.known_constraints)
        object.__setattr__(self, "known_constraints", items)
        if self.history_ref is not None:
            _text("history_ref", self.history_ref, 256)


@dataclass(frozen=True)
class Transformation:
    """One documented step from a source material to a target material."""
    transform_id: str
    source_ref: str
    target_ref: str
    kind: str
    steps_documented: bool
    evidence_id: str

    def __post_init__(self) -> None:
        for name in ("transform_id", "source_ref", "target_ref", "kind", "evidence_id"):
            _text(name, getattr(self, name), 256)
        if self.source_ref == self.target_ref:
            raise ValueError("a transformation cannot map a material to itself")
        if not isinstance(self.steps_documented, bool):
            raise TypeError("steps_documented must be bool")


@dataclass(frozen=True)
class Projection:
    """One representation of a phenomenon in one space at one scale.

    subject_id : which phenomenon this describes (overlays group by it)
    claim_key  : which aspect is described. Equal keys make projections comparable.
                 This is a human classification decision. A wrong key hides disagreement.
    """
    projection_id: str
    subject_id: str
    claim_key: str
    space: Space
    scale: Scale
    value: Value
    status: EpistemicStatus
    evidence_id: str
    material_ref: Optional[str] = None
    observed_at: Optional[str] = None  # ISO-8601 with an explicit UTC offset

    def __post_init__(self) -> None:
        for name in ("projection_id", "subject_id", "claim_key", "evidence_id"):
            _text(name, getattr(self, name), 256)
        if not isinstance(self.space, Space):
            raise TypeError("space must be Space")
        if not isinstance(self.scale, Scale):
            raise TypeError("scale must be Scale")
        if not isinstance(self.status, EpistemicStatus):
            raise TypeError("status must be EpistemicStatus")
        object.__setattr__(self, "value", _value("value", self.value))
        if self.space is Space.DECLARATION and self.status is EpistemicStatus.OBSERVED:
            raise ValueError("a declaration cannot be OBSERVED (G5)")
        if self.material_ref is not None:
            _text("material_ref", self.material_ref, 256)
        if self.observed_at is not None:
            _text("observed_at", self.observed_at, 64)
            try:
                parsed = datetime.fromisoformat(self.observed_at)
            except ValueError as exc:
                raise ValueError("observed_at must be ISO-8601") from exc
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                raise ValueError("observed_at must include a UTC offset")


@dataclass(frozen=True)
class Pathway:
    """Advisory alternative. Never executed here, never replaces a human choice."""
    pathway_id: str
    description: str
    expected_benefit: str
    expected_cost: str
    expected_risk: str
    claims_objective_preserved: Optional[bool] = None  # None = not assessed

    def __post_init__(self) -> None:
        _text("pathway_id", self.pathway_id, 256)
        _text("description", self.description, 1024)
        _text("expected_benefit", self.expected_benefit, 512)
        _text("expected_cost", self.expected_cost, 512)
        _text("expected_risk", self.expected_risk, 512)
        if self.claims_objective_preserved is not None and not isinstance(
            self.claims_objective_preserved, bool
        ):
            raise TypeError("claims_objective_preserved must be bool or None")


@dataclass(frozen=True)
class Divergence:
    """A preserved disagreement. There is deliberately no 'resolved' field (G2)."""
    divergence_id: str
    kind: DivergenceKind
    subject_id: str
    claim_key: str
    projection_ids: tuple[str, ...]
    detail: str


@dataclass(frozen=True)
class SelfObservation:
    """Computed by the engine from what it cited and ignored (G6)."""
    rule_setter: str
    decision_authority: str
    rules_applied: tuple[str, ...]
    cited: tuple[str, ...]
    uncited: tuple[str, ...]
    excluded_other_subjects: int
    responsibility_note: str


@dataclass(frozen=True)
class Interpretation:
    """'It looks like…': a hypothesis. Frozen. Cannot be re-labelled as observed."""
    interpretation_id: str
    subject_id: str
    statement: str
    claim_status: EpistemicStatus
    evidence_status: EpistemicStatus
    cited: tuple[str, ...]
    uncited: tuple[str, ...]
    divergences: tuple[Divergence, ...]
    lineage: tuple[str, ...]
    human_ref: Optional[str]
    limitations: tuple[str, ...]
    alternatives: tuple[Pathway, ...]
    self_observation: SelfObservation
    advisory_only: bool = True
    ai_engagement: AIEngagement = AIEngagement.UNRESOLVED
    engagement_note: str = ""

    def __post_init__(self) -> None:
        if self.claim_status is not EpistemicStatus.HYPOTHESIS:
            raise ValueError("an interpretation is a HYPOTHESIS, never OBSERVED or DOCUMENTED (G3)")
        if self.advisory_only is not True:
            raise ValueError("interpretations are advisory only")
        if not isinstance(self.ai_engagement, AIEngagement):
            raise TypeError("ai_engagement must be AIEngagement")
        if not isinstance(self.engagement_note, str) or len(self.engagement_note) > 1024:
            raise TypeError("engagement_note must be a str of at most 1024 characters")
        if not self.cited:
            raise ValueError("an interpretation must cite at least one projection (G1)")
        if not isinstance(self.evidence_status, EpistemicStatus):
            raise TypeError("evidence_status must be EpistemicStatus")

    def as_signal(self) -> dict:
        so = self.self_observation
        return {
            "type": "it_looks_like",
            "interpretation_id": self.interpretation_id,
            "subject_id": self.subject_id,
            "statement": self.statement,
            "claim_status": self.claim_status.value,
            "evidence_status": self.evidence_status.value,
            "advisory_only": self.advisory_only,
            "ai_engagement": self.ai_engagement.value,
            "engagement_note": self.engagement_note,
            "cited": list(self.cited),
            "uncited": list(self.uncited),
            "divergences": [
                {
                    "id": d.divergence_id,
                    "kind": d.kind.value,
                    "claim_key": d.claim_key,
                    "projection_ids": list(d.projection_ids),
                    "detail": d.detail,
                }
                for d in self.divergences
            ],
            "lineage": list(self.lineage),
            "human_ref": self.human_ref,
            "limitations": list(self.limitations),
            "alternatives": [
                {
                    "id": p.pathway_id,
                    "description": p.description,
                    "benefit": p.expected_benefit,
                    "cost": p.expected_cost,
                    "risk": p.expected_risk,
                    "claims_objective_preserved": p.claims_objective_preserved,
                }
                for p in self.alternatives
            ],
            "self_observation": {
                "rule_setter": so.rule_setter,
                "decision_authority": so.decision_authority,
                "rules_applied": list(so.rules_applied),
                "excluded_other_subjects": so.excluded_other_subjects,
                "responsibility_note": so.responsibility_note,
            },
        }


def _divergence(kind: DivergenceKind, subject_id: str, claim_key: str,
                members: Sequence[Projection], detail: str) -> Divergence:
    ids = tuple(sorted({p.projection_id for p in members}))
    return Divergence(
        divergence_id=_digest("div", [kind.value, subject_id, claim_key, list(ids)]),
        kind=kind,
        subject_id=subject_id,
        claim_key=claim_key,
        projection_ids=ids,
        detail=detail,
    )


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

class AIGlasses:
    """Multi-scale, multi-projection perception. Preserves disagreement."""

    def __init__(self, *, rule_setter: str, decision_authority: str,
                 max_projections: int = 10_000) -> None:
        self.rule_setter = _text("rule_setter", rule_setter, 256)
        self.decision_authority = _text("decision_authority", decision_authority, 256)
        if isinstance(max_projections, bool) or not isinstance(max_projections, int) \
                or max_projections < 1:
            raise ValueError("max_projections must be a positive int")
        self._max = max_projections
        self._evidence: dict[str, EvidenceRef] = {}
        self._contexts: dict[str, HumanContext] = {}
        self._transforms: dict[str, Transformation] = {}
        self._incoming: dict[str, list[Transformation]] = {}
        self._outgoing: dict[str, list[str]] = {}
        self._projections: dict[str, Projection] = {}
        self._subjects: dict[str, list[str]] = {}
        self._interpretations: dict[str, Interpretation] = {}

    # --- registration -----------------------------------------------------

    def add_evidence(self, ev: EvidenceRef) -> None:
        if not isinstance(ev, EvidenceRef):
            raise TypeError("evidence must be EvidenceRef")
        if ev.evidence_id in self._evidence:
            raise ValueError(f"duplicate evidence: {ev.evidence_id}")
        self._evidence[ev.evidence_id] = ev

    def add_human_context(self, ctx: HumanContext) -> None:
        if not isinstance(ctx, HumanContext):
            raise TypeError("context must be HumanContext")
        if ctx.person_ref in self._contexts:
            raise ValueError(f"duplicate human context: {ctx.person_ref}")
        self._contexts[ctx.person_ref] = ctx

    def add_transformation(self, t: Transformation) -> None:
        if not isinstance(t, Transformation):
            raise TypeError("transformation must be Transformation")
        if t.transform_id in self._transforms:
            raise ValueError(f"duplicate transformation: {t.transform_id}")
        if t.evidence_id not in self._evidence:
            raise ValueError(f"unknown evidence: {t.evidence_id}")
        if self._reaches(t.target_ref, t.source_ref):
            raise ValueError(f"transformation {t.transform_id} would create a cycle")
        self._transforms[t.transform_id] = t
        self._incoming.setdefault(t.target_ref, []).append(t)
        self._outgoing.setdefault(t.source_ref, []).append(t.target_ref)

    def add_projection(self, p: Projection) -> None:
        if not isinstance(p, Projection):
            raise TypeError("projection must be Projection")
        if p.projection_id in self._projections:
            raise ValueError(f"duplicate projection: {p.projection_id}")
        if len(self._projections) >= self._max:
            raise ValueError("projection limit reached")
        if p.evidence_id not in self._evidence:
            raise ValueError(f"unknown evidence: {p.evidence_id}")
        self._projections[p.projection_id] = p
        self._subjects.setdefault(p.subject_id, []).append(p.projection_id)

    # --- lineage ----------------------------------------------------------

    def _reaches(self, start: str, goal: str) -> bool:
        stack, seen = [start], {start}
        while stack:
            current = stack.pop()
            if current == goal:
                return True
            for nxt in self._outgoing.get(current, ()):
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        return False

    def lineage(self, material_ref: str) -> tuple[str, ...]:
        """All transformation steps upstream of a material. Sorted; order not inferred."""
        _text("material_ref", material_ref, 256)
        found: set[str] = set()
        stack, seen = [material_ref], {material_ref}
        while stack:
            current = stack.pop()
            for t in self._incoming.get(current, ()):
                found.add(t.transform_id)
                if t.source_ref not in seen:
                    seen.add(t.source_ref)
                    stack.append(t.source_ref)
        return tuple(sorted(found))

    # --- views ------------------------------------------------------------

    def subject_projections(self, subject_id: str) -> list[Projection]:
        """Unknown subject is an error. Absence of registration is not evidence of absence."""
        if subject_id not in self._subjects:
            raise ValueError(f"unknown subject: {subject_id}")
        return [self._projections[pid] for pid in sorted(self._subjects[subject_id])]

    def divergences(self, subject_id: str) -> tuple[Divergence, ...]:
        by_claim: dict[str, list[Projection]] = {}
        for p in self.subject_projections(subject_id):
            by_claim.setdefault(p.claim_key, []).append(p)

        out: list[Divergence] = []
        for claim in sorted(by_claim):
            group = by_claim[claim]
            decl = [p for p in group if p.space is Space.DECLARATION]
            exe = [p for p in group if p.space is Space.EXECUTION]
            rest = [p for p in group if p.space is not Space.DECLARATION]

            if decl and not exe:
                out.append(_divergence(
                    DivergenceKind.UNVERIFIED_DECLARATION, subject_id, claim, decl,
                    "declared, with no execution record for this claim",
                ))
            if decl and exe and _value_set(decl) != _value_set(exe):
                out.append(_divergence(
                    DivergenceKind.DECLARATION_EXECUTION_DIVERGENCE, subject_id, claim,
                    decl + exe, "declared and executed values differ",
                ))
            distinct = _value_set(rest)
            if len(distinct) > 1:
                scales = sorted({p.scale.value for p in rest})
                out.append(_divergence(
                    DivergenceKind.DISAGREEMENT, subject_id, claim, rest,
                    f"{len(distinct)} distinct values across scales {scales}",
                ))
        return tuple(out)

    def overlay(self, subject_id: str) -> dict:
        """Every registered projection for a subject, grouped by claim. Nothing is dropped."""
        projs = self.subject_projections(subject_id)
        scale_counts: dict[str, int] = {}
        claims: dict[str, list[str]] = {}
        for p in projs:
            scale_counts[p.scale.value] = scale_counts.get(p.scale.value, 0) + 1
            claims.setdefault(p.claim_key, []).append(p.projection_id)
        return {
            "subject_id": subject_id,
            "projection_ids": [p.projection_id for p in projs],
            "scale_coverage": dict(sorted(scale_counts.items())),
            "claims": {k: sorted(v) for k, v in sorted(claims.items())},
            "divergences": [d.divergence_id for d in self.divergences(subject_id)],
        }

    # --- interpretation ---------------------------------------------------

    def interpret(
        self,
        subject_id: str,
        statement: str,
        cite: Sequence[str],
        *,
        human_ref: Optional[str] = None,
        alternatives: Sequence[Pathway] = (),
        responsibility_note: str = "",
        ai_engagement: AIEngagement = AIEngagement.UNRESOLVED,
        engagement_note: str = "",
    ) -> Interpretation:
        _text("statement", statement, 2048)
        if isinstance(cite, str) or not isinstance(cite, (list, tuple)):
            raise TypeError("cite must be a list or tuple of projection ids")
        if not isinstance(responsibility_note, str) or len(responsibility_note) > 1024:
            raise TypeError("responsibility_note must be a str of at most 1024 characters")
        if not isinstance(ai_engagement, AIEngagement):
            raise TypeError("ai_engagement must be AIEngagement")
        if not isinstance(engagement_note, str) or len(engagement_note) > 1024:
            raise TypeError("engagement_note must be a str of at most 1024 characters")

        all_projs = self.subject_projections(subject_id)

        for pid in cite:
            if not isinstance(pid, str):
                raise TypeError("projection ids must be str")
        cited_ids = sorted(set(cite))
        if not cited_ids:
            raise ValueError("an interpretation must cite at least one projection (G1)")
        for pid in cited_ids:
            if pid not in self._projections:
                raise ValueError(f"unknown projection: {pid}")
        cited = [self._projections[pid] for pid in cited_ids]
        if any(p.subject_id != subject_id for p in cited):
            raise ValueError("every cited projection must belong to the subject")
        cited_set = set(cited_ids)
        uncited = tuple(p.projection_id for p in all_projs if p.projection_id not in cited_set)

        if human_ref is not None:
            _text("human_ref", human_ref, 256)
            if human_ref not in self._contexts:
                raise ValueError(f"unknown human context: {human_ref}")
        if not isinstance(alternatives, (list, tuple)):
            raise TypeError("alternatives must be a list or tuple of Pathway")
        for a in alternatives:
            if not isinstance(a, Pathway):
                raise TypeError("alternatives must contain Pathway items")

        # AI Glasses are an AI-facing perception layer. A human-context reference
        # does not create an obligation to add a humanity-scale projection.
        # Scale can itself carry perspective; missing scales are not moral defects.
        divs = list(self.divergences(subject_id))

        lineage = tuple(sorted({
            t
            for p in cited if p.material_ref is not None
            for t in self.lineage(p.material_ref)
        }))

        cap: Optional[EpistemicStatus] = None
        if lineage or any(set(d.projection_ids) & cited_set for d in divs):
            cap = EpistemicStatus.RECONSTRUCTED
        evidence_status = compose_status((p.status for p in cited), cap=cap)

        limits: list[str] = []
        if any(p.space is Space.DECLARATION for p in cited) and \
                not any(p.space is Space.EXECUTION for p in cited):
            limits.append("a declaration is cited without an execution record; "
                          "it does not establish what was executed")
        if lineage:
            limits.append(f"material derives from {len(lineage)} transformation step(s); "
                          "original not verified")
            if any(not self._transforms[t].steps_documented for t in lineage):
                limits.append("at least one transformation step is undocumented")
        if divs:
            limits.append(f"{len(divs)} divergence(s) preserved; this statement does not resolve them")
        if uncited:
            limits.append(f"{len(uncited)} registered projection(s) for this subject were not cited")
        if evidence_status is EpistemicStatus.UNRESOLVED:
            limits.append("cited evidence contains unresolved status")

        rules = [RULE_CITE, RULE_PRESERVE, RULE_HYPOTHESIS, RULE_AI_AGENCY]
        if any(p.space is Space.DECLARATION for p in cited):
            rules.append(RULE_DECLARATION)
        if lineage:
            rules.append(RULE_LINEAGE)
        if human_ref is not None:
            rules.append(RULE_HUMAN)

        excluded_other_subjects = len(self._projections) - len(all_projs)
        observation = SelfObservation(
            rule_setter=self.rule_setter,
            decision_authority=self.decision_authority,
            rules_applied=tuple(rules),
            cited=tuple(cited_ids),
            uncited=uncited,
            excluded_other_subjects=excluded_other_subjects,
            responsibility_note=responsibility_note,
        )

        # Cache identity must include the complete subject state used by this
        # interpretation. Otherwise a later projection/transformation could be
        # added and the old cached result would silently hide the new evidence.
        subject_state = [
            [
                p.projection_id, p.claim_key, p.space.value, p.scale.value,
                p.value, p.status.value, p.evidence_id, p.material_ref,
                p.observed_at,
            ]
            for p in all_projs
        ]
        lineage_state = [
            [
                t.transform_id, t.source_ref, t.target_ref, t.kind,
                t.steps_documented, t.evidence_id,
            ]
            for t in (self._transforms[t_id] for t_id in lineage)
        ]
        alternative_state = [
            [
                a.pathway_id, a.description, a.expected_benefit,
                a.expected_cost, a.expected_risk, a.claims_objective_preserved,
            ]
            for a in alternatives
        ]
        iid = _digest("interp", [
            __version__,
            self.rule_setter,
            self.decision_authority,
            subject_id,
            statement,
            human_ref or "",
            cited_ids,
            subject_state,
            [d.divergence_id for d in divs],
            lineage_state,
            alternative_state,
            excluded_other_subjects,
            responsibility_note,
            ai_engagement.value,
            engagement_note,
        ])
        existing = self._interpretations.get(iid)
        if existing is not None:
            return existing

        interp = Interpretation(
            interpretation_id=iid,
            subject_id=subject_id,
            statement=statement,
            claim_status=EpistemicStatus.HYPOTHESIS,
            evidence_status=evidence_status,
            cited=tuple(cited_ids),
            uncited=uncited,
            divergences=tuple(divs),
            lineage=lineage,
            human_ref=human_ref,
            limitations=tuple(limits),
            alternatives=tuple(alternatives),
            self_observation=observation,
            ai_engagement=ai_engagement,
            engagement_note=engagement_note,
        )
        self._interpretations[iid] = interp
        return interp

    def interpretations(self) -> tuple[Interpretation, ...]:
        return tuple(self._interpretations[k] for k in sorted(self._interpretations))

    def summary(self) -> dict:
        # Count unique divergence events, not repeated appearances of the same
        # event in several interpretations of the same subject state.
        unique_divergences: dict[str, str] = {}
        for i in self._interpretations.values():
            for d in i.divergences:
                unique_divergences[d.divergence_id] = d.kind.value
        kinds: dict[str, int] = {}
        for kind in unique_divergences.values():
            kinds[kind] = kinds.get(kind, 0) + 1
        return {
            "version": __version__,
            "evidence": len(self._evidence),
            "human_contexts": len(self._contexts),
            "transformations": len(self._transforms),
            "projections": len(self._projections),
            "subjects": len(self._subjects),
            "interpretations": len(self._interpretations),
            "divergences_by_kind": dict(sorted(kinds.items())),
        }


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------

def demo() -> None:
    g = AIGlasses(rule_setter="org_a_policy_team", decision_authority="org_a")
    g.add_evidence(EvidenceRef("ev_policy", "policy", "policy_page#1", "org_a"))
    g.add_evidence(EvidenceRef("ev_log", "log", "moderation.log#12", "org_a"))
    g.add_evidence(EvidenceRef("ev_review", "review", "multimodal_review#3", "reviewer_b"))
    g.add_transformation(Transformation(
        "t1", "clip_original", "clip_v2", "edit", steps_documented=False, evidence_id="ev_review",
    ))
    g.add_human_context(HumanContext(
        "user_42", "Parent asking about content for a 6-year-old", ("child_audience",),
    ))

    subject, claim = "clip_17", "child_content_protection"
    g.add_projection(Projection("p1", subject, claim, Space.DECLARATION, Scale.BIG,
                                "children are protected by design",
                                EpistemicStatus.DOCUMENTED, "ev_policy"))
    g.add_projection(Projection("p2", subject, claim, Space.EXECUTION, Scale.MICRO,
                                "single-frame filter passed",
                                EpistemicStatus.OBSERVED, "ev_log"))
    g.add_projection(Projection("p3", subject, claim, Space.SEMANTIC, Scale.HUMANITY,
                                "combined audio and animation may be frightening for a young child",
                                EpistemicStatus.RECONSTRUCTED, "ev_review",
                                material_ref="clip_v2"))
    g.add_projection(Projection("p4", subject, "moderation_queue", Space.RELATIONAL, Scale.MICRO,
                                "3 items waiting", EpistemicStatus.OBSERVED, "ev_log"))

    interp = g.interpret(
        subject,
        ("It looks like the policy-level declaration and the frame-level record may not "
         "describe the same protection; the human-level projection points to a possible gap."),
        ["p1", "p2", "p3"],
        human_ref="user_42",
        alternatives=[Pathway(
            "alt_1", "Offer age-appropriate alternative content",
            expected_benefit="child sees suitable material",
            expected_cost="requires catalogue tagging",
            expected_risk="unassessed",
        )],
        responsibility_note="Org A set filter thresholds; reviewer B reconstructed semantic effect.",
    )
    print(json.dumps(interp.as_signal(), ensure_ascii=False, indent=2))
    print(json.dumps(g.summary(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    demo()
