#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MPPE — Multi-Projection Pattern Exploration
Version: 0.4.3

Python >= 3.10; standard library only.

Exploratory signals only:
- similarity scores are NOT probabilities;
- low similarity does NOT prove absence of a relationship;
- declared origin groups do NOT prove independence;
- same evidence_id IS shared origin even when origin_group is None;
- provenance checking is NOT reverse projection;
- custom comparators are trusted in-process Python, not sandboxed.

No network, persistence, or writes to caller data.
"""
from __future__ import annotations

import math
import unicodedata
from collections import deque
from dataclasses import asdict, dataclass
from enum import Enum
from typing import Callable, Optional

__version__ = "0.4.3"

LIMITATIONS = (
    "Scores are similarities, not probabilities.",
    "Low similarity does not prove no relationship.",
    "Declared origin groups do not prove independence.",
    "MULTI_PROJECTION_PATTERN_CANDIDATE is descriptive, not significance.",
    "UNEXPECTED requires an explicit reference model and is not inferred here.",
    "2D/3D/5D/7D are analytical perspectives, not physical dimensions.",
    "Provenance is a declaration check, not reverse projection.",
    "INCOMPLETE means data coverage or execution was incomplete; inspect descriptive_signal for features already compared.",
    "MULTI_PROJECTION_PATTERN_CANDIDATE counts high-scoring channels; channels may be dependent or duplicated.",
    "Channels present on only one side are reported as missing coverage, not as negative evidence.",
)


class ProjectionType(str, Enum):
    NUMERIC = "numeric"
    KEYWORD = "keyword"
    PHONETIC = "phonetic"
    SEMANTIC = "semantic"
    COLOR = "color"
    GEOMETRY = "geometry"
    BEHAVIOR = "behavior"
    TEMPORAL = "temporal"
    CUSTOM = "custom"


class Perspective(str, Enum):
    """Analytical viewpoints, not physical dimensions."""
    P360 = "360_global"
    P2D = "2d_relations"
    P3D = "3d_geometry"
    P5D = "5d_dynamics"
    P7D = "7d_layers"


class SignalLabel(str, Enum):
    LOOKS_LIKE = "LOOKS_LIKE"
    SOUNDS_LIKE = "SOUNDS_LIKE"
    MULTI_PROJECTION_PATTERN_CANDIDATE = "MULTI_PROJECTION_PATTERN_CANDIDATE"
    UNCERTAIN = "UNCERTAIN"
    NO_COMPARABLE_DATA = "NO_COMPARABLE_DATA"
    INCOMPLETE = "INCOMPLETE"


class PairStatus(str, Enum):
    COMPLETE = "COMPLETE"
    UNKNOWN = "UNKNOWN"
    INCOMPLETE_DATA = "INCOMPLETE_DATA"
    INCOMPLETE_BUDGET = "INCOMPLETE_BUDGET"
    INCOMPLETE_ERROR = "INCOMPLETE_ERROR"


class SimilarityBand(str, Enum):
    HIGH = "HIGH"
    INTERMEDIATE = "INTERMEDIATE"
    LOW = "LOW"


class ProvenanceStatus(str, Enum):
    SHARED_EVIDENCE_RECORD = "SHARED_EVIDENCE_RECORD"
    SHARED_DECLARED_ORIGIN = "SHARED_DECLARED_ORIGIN"
    DISTINCT_DECLARED_ORIGINS = "DISTINCT_DECLARED_ORIGINS"
    UNKNOWN_ORIGIN = "UNKNOWN_ORIGIN"
    NOT_APPLICABLE = "NOT_APPLICABLE"


def _required_text(name: str, value: object, *, max_length: int = 4096) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a string")
    if not value.strip():
        raise ValueError(f"{name} must not be empty")
    if len(value) > max_length:
        raise ValueError(f"{name} exceeds {max_length} characters")
    return value


def _finite_number(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number, not bool")
    try:
        result = float(value)
    except (OverflowError, ValueError) as exc:
        raise ValueError(f"{name} cannot be represented as a float") from exc
    if isinstance(value, int) and int(result) != value:
        raise ValueError(f"{name} integer cannot be represented exactly as a float")
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def _nonnegative_int(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")
    return value


def _normalized_text(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


@dataclass(frozen=True)
class EvidenceRef:
    """
    origin_group is a USER DECLARATION.
    Identical non-empty groups => declared common origin.
    Different groups do not prove independence.
    None => unknown — unless both sides cite the same evidence_id.
    """
    evidence_id: str
    source_type: str
    locator: str
    origin_group: Optional[str] = None

    def __post_init__(self) -> None:
        _required_text("evidence_id", self.evidence_id, max_length=256)
        _required_text("source_type", self.source_type, max_length=256)
        _required_text("locator", self.locator, max_length=4096)
        if self.origin_group is not None:
            _required_text("origin_group", self.origin_group, max_length=256)


@dataclass(frozen=True)
class Projection:
    """
    One projection per (object_id, channel).
    NUMERIC requires finite value, non-empty unit, scale > 0.
    Both sides of a comparison must share ptype, space, and (if numeric) unit+scale.
    Scale equality is exact float equality — supply the same declared scale.
    """
    projection_id: str
    object_id: str
    channel: str
    ptype: ProjectionType
    value: str | float | int
    evidence_id: str
    space: str
    unit: Optional[str] = None
    scale: Optional[float] = None
    perspective: Perspective = Perspective.P360

    def __post_init__(self) -> None:
        for name in ("projection_id", "object_id", "channel", "evidence_id", "space"):
            _required_text(name, getattr(self, name), max_length=256)
        if not isinstance(self.ptype, ProjectionType):
            raise TypeError("ptype must be ProjectionType")
        if not isinstance(self.perspective, Perspective):
            raise TypeError("perspective must be Perspective")
        if self.ptype == ProjectionType.NUMERIC:
            number = _finite_number("value", self.value)
            _required_text("unit", self.unit, max_length=256)
            if self.scale is None:
                raise ValueError("numeric projection requires scale")
            scale = _finite_number("scale", self.scale)
            if scale <= 0:
                raise ValueError("scale must be > 0")
            object.__setattr__(self, "value", number)
            object.__setattr__(self, "scale", scale)
        else:
            _required_text("value", self.value)
            if self.unit is not None or self.scale is not None:
                raise ValueError("unit and scale are currently supported only for NUMERIC")


@dataclass(frozen=True)
class Relation:
    object_a: str
    object_b: str
    evidence_id: str

    def __post_init__(self) -> None:
        _required_text("object_a", self.object_a, max_length=256)
        _required_text("object_b", self.object_b, max_length=256)
        _required_text("evidence_id", self.evidence_id, max_length=256)
        if self.object_a == self.object_b:
            raise ValueError("self-relations are not supported")


@dataclass(frozen=True)
class MPPEConfig:
    high_threshold: float = 0.75
    low_threshold: float = 0.25
    min_channels_for_pattern: int = 2
    max_objects: int = 10_000
    max_relations: int = 100_000
    max_projections_per_object: int = 128
    max_pairs: int = 200
    max_feature_comparisons: int = 1_000
    max_edges_inspected: int = 2_000
    max_depth: int = 10

    def __post_init__(self) -> None:
        high = _finite_number("high_threshold", self.high_threshold)
        low = _finite_number("low_threshold", self.low_threshold)
        if not 0 <= low < high <= 1:
            raise ValueError("thresholds must satisfy 0 <= low < high <= 1")
        if (
            isinstance(self.min_channels_for_pattern, bool)
            or not isinstance(self.min_channels_for_pattern, int)
            or self.min_channels_for_pattern < 2
        ):
            raise ValueError("min_channels_for_pattern must be an integer >= 2 (bool is not accepted)")
        for name in (
            "max_objects", "max_relations", "max_projections_per_object",
            "max_pairs", "max_feature_comparisons", "max_edges_inspected", "max_depth",
        ):
            _nonnegative_int(name, getattr(self, name))
        if self.max_objects == 0:
            raise ValueError("max_objects must be > 0")
        if self.max_projections_per_object == 0:
            raise ValueError("max_projections_per_object must be > 0")


@dataclass
class _Budget:
    pairs_left: int
    features_left: int
    edges_left: int
    pairs_used: int = 0
    features_used: int = 0
    edges_used: int = 0

    def take_pair(self) -> bool:
        if self.pairs_left == 0:
            return False
        self.pairs_left -= 1
        self.pairs_used += 1
        return True

    def take_feature(self) -> bool:
        if self.features_left == 0:
            return False
        self.features_left -= 1
        self.features_used += 1
        return True

    def take_edge(self) -> bool:
        if self.edges_left == 0:
            return False
        self.edges_left -= 1
        self.edges_used += 1
        return True

    def report(self) -> dict:
        return {
            "pairs_used": self.pairs_used,
            "feature_comparisons_used": self.features_used,
            "edges_inspected": self.edges_used,
            "pairs_left": self.pairs_left,
            "feature_comparisons_left": self.features_left,
            "edges_left": self.edges_left,
        }


@dataclass(frozen=True)
class FeatureResult:
    channel: str
    ptype: str
    space: str
    comparator_id: str
    projection_a: str
    projection_b: str
    evidence_a: str
    evidence_b: str
    score: float
    band: SimilarityBand
    perspective_a: str
    perspective_b: str

    def to_dict(self) -> dict:
        data = asdict(self)
        data["band"] = self.band.value
        return data


def _label_from_features(
    features: tuple[FeatureResult, ...],
    min_channels_for_pattern: int,
) -> SignalLabel:
    if not features:
        return SignalLabel.NO_COMPARABLE_DATA
    high = [f for f in features if f.band is SimilarityBand.HIGH]
    if len({f.channel for f in high}) >= min_channels_for_pattern:
        return SignalLabel.MULTI_PROJECTION_PATTERN_CANDIDATE
    if high and all(f.ptype == ProjectionType.PHONETIC.value for f in high):
        return SignalLabel.SOUNDS_LIKE
    if high:
        return SignalLabel.LOOKS_LIKE
    return SignalLabel.UNCERTAIN


@dataclass(frozen=True)
class PairResult:
    object_a: str
    object_b: str
    status: PairStatus
    reason: str
    features: tuple[FeatureResult, ...]
    skipped: tuple[str, ...]
    provenance_status: ProvenanceStatus
    provenance_note: str
    min_channels_for_pattern: int = 2

    @property
    def descriptive_signal(self) -> SignalLabel:
        """What the compared features say, ignoring run completeness."""
        return _label_from_features(self.features, self.min_channels_for_pattern)

    @property
    def signal_label(self) -> SignalLabel:
        """Conservative label: incompleteness wins over description."""
        if self.status in (
            PairStatus.INCOMPLETE_DATA,
            PairStatus.INCOMPLETE_BUDGET,
            PairStatus.INCOMPLETE_ERROR,
        ):
            return SignalLabel.INCOMPLETE
        return self.descriptive_signal

    def to_it_looks_like(self) -> dict:
        return {
            "schema": "mppe.pair.v2",
            "engine_version": __version__,
            "claim_allowed": False,
            "object_a": self.object_a,
            "object_b": self.object_b,
            "status": self.status.value,
            "reason": self.reason,
            "signal": self.signal_label.value,
            "descriptive_signal": self.descriptive_signal.value,
            "min_channels_for_pattern": self.min_channels_for_pattern,
            "features": [feature.to_dict() for feature in self.features],
            "skipped": list(self.skipped),
            "provenance_status": self.provenance_status.value,
            "provenance_note": self.provenance_note,
            "limitations": list(LIMITATIONS),
        }


@dataclass(frozen=True)
class NeighborhoodResult:
    """Graph traversal and pair-analysis coverage are reported separately.

    all_pair_analyses_complete is None when no pair was analysed, True when
    every returned pair finished with COMPLETE or UNKNOWN, and False when any
    pair had incomplete data, budget exhaustion, or comparator failure.
    """
    root_id: str
    depth: int
    traversal_complete: bool
    all_pair_analyses_complete: Optional[bool]
    reason: str
    pairs: tuple[PairResult, ...]
    traversed_relations: tuple[Relation, ...]
    budget: dict

    @property
    def complete(self) -> bool:
        """Backward-compatible alias: complete refers to graph traversal only."""
        return self.traversal_complete

    def to_dict(self) -> dict:
        return {
            "schema": "mppe.neighborhood.v2",
            "engine_version": __version__,
            "claim_allowed": False,
            "root_id": self.root_id,
            "depth": self.depth,
            "complete": self.traversal_complete,
            "traversal_complete": self.traversal_complete,
            "all_pair_analyses_complete": self.all_pair_analyses_complete,
            "reason": self.reason,
            "pairs": [p.to_it_looks_like() for p in self.pairs],
            "traversed_relations": [asdict(r) for r in self.traversed_relations],
            "budget": dict(self.budget),
            "limitations": list(LIMITATIONS),
        }


Comparator = Callable[[Projection, Projection], float]


def numeric_similarity(a: Projection, b: Projection) -> float:
    """Overflow-safe 1 / (1 + abs(a-b)/scale); a similarity convention."""
    av = float(a.value)
    bv = float(b.value)
    scale = float(a.scale)

    # Same-sign subtraction cannot overflow for finite IEEE-754 operands.
    # Opposite-sign subtraction can; divide each magnitude first instead.
    if (av < 0) != (bv < 0):
        ratio = abs(av) / scale + abs(bv) / scale
    else:
        ratio = abs(av - bv) / scale

    if math.isinf(ratio):
        return 0.0
    return 1.0 / (1.0 + ratio)


def bigram_similarity(a: Projection, b: Projection) -> float:
    """Jaccard of NFKC-casefolded character bigrams. Not phonetics, not embeddings."""
    left = _normalized_text(str(a.value))
    right = _normalized_text(str(b.value))
    if left == right:
        return 1.0

    def bigrams(text: str) -> set[str]:
        if len(text) < 2:
            return {text} if text else set()
        return {text[i:i + 2] for i in range(len(text) - 1)}

    left_set, right_set = bigrams(left), bigrams(right)
    if not left_set or not right_set:
        return 0.0
    return len(left_set & right_set) / len(left_set | right_set)


@dataclass(frozen=True)
class ComparatorSpec:
    comparator_id: str
    function: Comparator


class MultiProjectionExplorer:
    def __init__(self, config: Optional[MPPEConfig] = None):
        self.config = config if config is not None else MPPEConfig()
        if not isinstance(self.config, MPPEConfig):
            raise TypeError("config must be MPPEConfig")
        self._objects: set[str] = set()
        self._evidence: dict[str, EvidenceRef] = {}
        self._projections: dict[str, dict[str, Projection]] = {}
        self._projection_ids: set[str] = set()
        self._graph: dict[str, dict[str, Relation]] = {}
        self._relation_count = 0
        self._comparators: dict[ProjectionType, ComparatorSpec] = {
            ProjectionType.NUMERIC: ComparatorSpec(
                "numeric-scaled-distance-v1", numeric_similarity
            ),
            ProjectionType.KEYWORD: ComparatorSpec(
                "normalized-bigram-jaccard-v1", bigram_similarity
            ),
            ProjectionType.PHONETIC: ComparatorSpec(
                "normalized-bigram-jaccard-on-supplied-transcription-v1",
                bigram_similarity,
            ),
        }

    def add_object(self, object_id: str) -> None:
        _required_text("object_id", object_id, max_length=256)
        if object_id in self._objects:
            raise ValueError(f"duplicate object: {object_id}")
        if len(self._objects) >= self.config.max_objects:
            raise ValueError("object limit reached")
        self._objects.add(object_id)
        self._projections[object_id] = {}
        self._graph[object_id] = {}

    def add_evidence(self, evidence: EvidenceRef) -> None:
        if not isinstance(evidence, EvidenceRef):
            raise TypeError("evidence must be EvidenceRef")
        if evidence.evidence_id in self._evidence:
            raise ValueError(f"duplicate evidence: {evidence.evidence_id}")
        self._evidence[evidence.evidence_id] = evidence

    def add_projection(self, projection: Projection) -> None:
        if not isinstance(projection, Projection):
            raise TypeError("projection must be Projection")
        if projection.object_id not in self._objects:
            raise ValueError(f"unknown object: {projection.object_id}")
        if projection.evidence_id not in self._evidence:
            raise ValueError(f"unknown evidence: {projection.evidence_id}")
        if projection.projection_id in self._projection_ids:
            raise ValueError(f"duplicate projection ID: {projection.projection_id}")
        bucket = self._projections[projection.object_id]
        if projection.channel in bucket:
            raise ValueError(
                f"duplicate channel {projection.channel!r} for object {projection.object_id!r}"
            )
        if len(bucket) >= self.config.max_projections_per_object:
            raise ValueError("projection limit reached for object")
        bucket[projection.channel] = projection
        self._projection_ids.add(projection.projection_id)

    def add_relation(self, relation: Relation) -> None:
        if not isinstance(relation, Relation):
            raise TypeError("relation must be Relation")
        a, b = relation.object_a, relation.object_b
        if a not in self._objects or b not in self._objects:
            raise ValueError("both relation endpoints must be registered objects")
        if relation.evidence_id not in self._evidence:
            raise ValueError(f"unknown evidence: {relation.evidence_id}")
        if b in self._graph[a]:
            raise ValueError(f"duplicate undirected relation: {a}, {b}")
        if self._relation_count >= self.config.max_relations:
            raise ValueError("relation limit reached")
        self._graph[a][b] = relation
        self._graph[b][a] = relation
        self._relation_count += 1

    def register_comparator(
        self, ptype: ProjectionType, comparator_id: str, function: Comparator
    ) -> None:
        if not isinstance(ptype, ProjectionType):
            raise TypeError("ptype must be ProjectionType")
        _required_text("comparator_id", comparator_id, max_length=256)
        if not callable(function):
            raise TypeError("function must be callable")
        self._comparators[ptype] = ComparatorSpec(comparator_id, function)

    def _new_budget(self) -> _Budget:
        return _Budget(
            pairs_left=self.config.max_pairs,
            features_left=self.config.max_feature_comparisons,
            edges_left=self.config.max_edges_inspected,
        )

    def _band(self, score: float) -> SimilarityBand:
        if score >= self.config.high_threshold:
            return SimilarityBand.HIGH
        if score <= self.config.low_threshold:
            return SimilarityBand.LOW
        return SimilarityBand.INTERMEDIATE

    def _pair_result(self, **kwargs) -> PairResult:
        kwargs.setdefault("min_channels_for_pattern", self.config.min_channels_for_pattern)
        return PairResult(**kwargs)

    def _provenance(self, features: list[FeatureResult]) -> tuple[ProvenanceStatus, str]:
        if not features:
            return ProvenanceStatus.NOT_APPLICABLE, "No successful feature comparisons."

        left_ids = {f.evidence_a for f in features}
        right_ids = {f.evidence_b for f in features}

        if left_ids & right_ids:
            return (
                ProvenanceStatus.SHARED_EVIDENCE_RECORD,
                "At least one identical evidence_id is referenced on both sides; "
                "this identifies a shared record, not source authenticity.",
            )

        left_groups = {
            self._evidence[evidence_id].origin_group for evidence_id in left_ids
        }
        right_groups = {
            self._evidence[evidence_id].origin_group for evidence_id in right_ids
        }
        left_known = {group for group in left_groups if group is not None}
        right_known = {group for group in right_groups if group is not None}

        if left_known & right_known:
            note = "At least one declared origin group appears on both sides."
            if None in left_groups or None in right_groups:
                note += " Some other used origins are unknown."
            return ProvenanceStatus.SHARED_DECLARED_ORIGIN, note

        if None in left_groups or None in right_groups:
            return (
                ProvenanceStatus.UNKNOWN_ORIGIN,
                "At least one used evidence record has unknown origin.",
            )

        return (
            ProvenanceStatus.DISTINCT_DECLARED_ORIGINS,
            "Left and right sides declare different origin groups; "
            "this does not prove independence.",
        )

    @staticmethod
    def _compatible(a: Projection, b: Projection) -> Optional[str]:
        if a.ptype != b.ptype:
            return "projection types differ"
        if a.space != b.space:
            return "declared spaces differ"
        if a.ptype == ProjectionType.NUMERIC:
            if a.unit != b.unit:
                return "numeric units differ"
            if a.scale != b.scale:
                return "numeric scales differ"
        return None

    def _compare_pair(self, object_a: str, object_b: str, budget: _Budget) -> PairResult:
        if object_a == object_b:
            raise ValueError("cannot compare an object with itself")
        if object_a not in self._objects or object_b not in self._objects:
            raise ValueError("both objects must be registered")
        if not budget.take_pair():
            return self._pair_result(
                object_a=object_a, object_b=object_b,
                status=PairStatus.INCOMPLETE_BUDGET, reason="pair_budget_exhausted",
                features=(), skipped=(),
                provenance_status=ProvenanceStatus.NOT_APPLICABLE,
                provenance_note="No comparison performed.",
            )

        left = self._projections[object_a]
        right = self._projections[object_b]
        common_channels = sorted(set(left) & set(right))
        only_left = sorted(set(left) - set(right))
        only_right = sorted(set(right) - set(left))
        skipped: list[str] = (
            [f"{channel}: channel missing on right side" for channel in only_left]
            + [f"{channel}: channel missing on left side" for channel in only_right]
        )

        if not common_channels:
            if skipped:
                return self._pair_result(
                    object_a=object_a, object_b=object_b,
                    status=PairStatus.INCOMPLETE_DATA,
                    reason="no_common_channels; channel coverage differs",
                    features=(), skipped=tuple(skipped),
                    provenance_status=ProvenanceStatus.NOT_APPLICABLE,
                    provenance_note="No comparison performed.",
                )
            return self._pair_result(
                object_a=object_a, object_b=object_b,
                status=PairStatus.UNKNOWN, reason="no_common_channels",
                features=(), skipped=(),
                provenance_status=ProvenanceStatus.NOT_APPLICABLE,
                provenance_note="No comparison performed.",
            )

        features: list[FeatureResult] = []
        error_occurred = False

        for channel in common_channels:
            a, b = left[channel], right[channel]
            mismatch = self._compatible(a, b)
            if mismatch is not None:
                skipped.append(f"{channel}: {mismatch}")
                continue
            spec = self._comparators.get(a.ptype)
            if spec is None:
                skipped.append(f"{channel}: no comparator for {a.ptype.value}")
                continue
            if not budget.take_feature():
                provenance, note = self._provenance(features)
                return self._pair_result(
                    object_a=object_a, object_b=object_b,
                    status=PairStatus.INCOMPLETE_BUDGET,
                    reason="feature_comparison_budget_exhausted",
                    features=tuple(features), skipped=tuple(skipped),
                    provenance_status=provenance, provenance_note=note,
                )
            try:
                raw_score = spec.function(a, b)
                if isinstance(raw_score, bool) or not isinstance(raw_score, (int, float)):
                    raise ValueError("comparator must return a numeric score")
                score = float(raw_score)
                if not math.isfinite(score) or not 0.0 <= score <= 1.0:
                    raise ValueError("comparator score must be finite and in [0, 1]")
            except Exception as exc:
                error_occurred = True
                skipped.append(
                    f"{channel}: comparator {spec.comparator_id} failed ({type(exc).__name__})"
                )
                continue
            features.append(FeatureResult(
                channel=channel, ptype=a.ptype.value, space=a.space,
                comparator_id=spec.comparator_id,
                projection_a=a.projection_id, projection_b=b.projection_id,
                evidence_a=a.evidence_id, evidence_b=b.evidence_id,
                score=score, band=self._band(score),
                perspective_a=a.perspective.value, perspective_b=b.perspective.value,
            ))

        provenance, note = self._provenance(features)
        if error_occurred:
            status, reason = PairStatus.INCOMPLETE_ERROR, "one_or_more_comparators_failed"
        elif skipped:
            status, reason = PairStatus.INCOMPLETE_DATA, "one_or_more_channels_not_compared"
        elif not features:
            status, reason = PairStatus.UNKNOWN, "no_comparable_projections"
        else:
            status = PairStatus.COMPLETE
            reason = "all_shared_channels_compared; see individual feature scores"
        return self._pair_result(
            object_a=object_a, object_b=object_b, status=status, reason=reason,
            features=tuple(features), skipped=tuple(skipped),
            provenance_status=provenance, provenance_note=note,
        )

    def explore_pair(self, object_a: str, object_b: str) -> PairResult:
        return self._compare_pair(object_a, object_b, self._new_budget())

    def explore_neighborhood(self, root_id: str, depth: int = 1) -> NeighborhoodResult:
        """
        BFS. Compare each distinct undirected edge whose nearer endpoint
        is at distance < depth from root. depth=0 compares nothing.
        """
        if root_id not in self._objects:
            raise ValueError(f"unknown root object: {root_id}")
        _nonnegative_int("depth", depth)
        if depth > self.config.max_depth:
            raise ValueError("depth exceeds configured max_depth")

        budget = self._new_budget()
        queue = deque([(root_id, 0)])
        visited = {root_id}
        seen_edges: set[tuple[str, str]] = set()
        results: list[PairResult] = []
        traversed: list[Relation] = []
        complete = True
        reason = "traversal_complete"

        while queue and complete:
            current, current_depth = queue.popleft()
            if current_depth >= depth:
                continue
            for neighbor in sorted(self._graph[current]):
                edge = tuple(sorted((current, neighbor)))
                if edge in seen_edges:
                    continue
                if budget.pairs_left == 0:
                    complete = False
                    reason = "pair_budget_exhausted"
                    break
                if not budget.take_edge():
                    complete = False
                    reason = "edge_inspection_budget_exhausted"
                    break
                seen_edges.add(edge)
                traversed.append(self._graph[current][neighbor])
                pair_result = self._compare_pair(current, neighbor, budget)
                results.append(pair_result)
                if pair_result.status is PairStatus.INCOMPLETE_BUDGET:
                    complete = False
                    reason = pair_result.reason
                    break
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, current_depth + 1))

        if complete and depth == 0:
            reason = "depth_zero_no_traversal"
        elif complete and depth > 0 and not self._graph[root_id]:
            reason = "no_edges_incident_to_root"

        pair_complete = (
            None if not results
            else all(
                pair.status in (PairStatus.COMPLETE, PairStatus.UNKNOWN)
                for pair in results
            )
        )
        return NeighborhoodResult(
            root_id=root_id, depth=depth,
            traversal_complete=complete,
            all_pair_analyses_complete=pair_complete,
            reason=reason,
            pairs=tuple(results), traversed_relations=tuple(traversed),
            budget=budget.report(),
        )

    def get_evidence(self, evidence_id: str) -> EvidenceRef:
        try:
            return self._evidence[evidence_id]
        except KeyError as exc:
            raise ValueError(f"unknown evidence: {evidence_id}") from exc

    def get_projection(self, object_id: str, channel: str) -> Projection:
        try:
            return self._projections[object_id][channel]
        except KeyError as exc:
            raise ValueError(
                f"unknown projection for object={object_id!r}, channel={channel!r}"
            ) from exc

    def signals_by_type(self, results: tuple[PairResult, ...]) -> dict[str, int]:
        out: dict[str, int] = {}
        for r in results:
            label = r.signal_label.value
            out[label] = out.get(label, 0) + 1
        return out

    def summary(self) -> dict:
        registered = set(self._comparators)
        return {
            "version": __version__,
            "objects": len(self._objects),
            "evidence_records": len(self._evidence),
            "projections": len(self._projection_ids),
            "relations": self._relation_count,
            "comparators": {
                ptype.value: spec.comparator_id
                for ptype, spec in sorted(self._comparators.items(), key=lambda i: i[0].value)
            },
            "types_without_comparator": sorted(
                p.value for p in ProjectionType if p not in registered
            ),
            "limitations": list(LIMITATIONS),
        }


def demo() -> None:
    import json

    engine = MultiProjectionExplorer()
    engine.add_object("duck_a")
    engine.add_object("duck_b")
    engine.add_object("car_a")
    engine.add_evidence(EvidenceRef("source_a", "observation", "record:duck-a", "observer-a"))
    engine.add_evidence(EvidenceRef("source_b", "observation", "record:duck-b", "observer-b"))
    engine.add_evidence(EvidenceRef("source_c", "observation", "record:car-a", "observer-c"))
    engine.add_evidence(EvidenceRef("relation_source", "document", "record:relation", "registry"))

    engine.add_projection(Projection(
        "p_a_name", "duck_a", "label", ProjectionType.KEYWORD, "duck",
        "source_a", "english-label-v1",
    ))
    engine.add_projection(Projection(
        "p_b_name", "duck_b", "label", ProjectionType.KEYWORD, "duck",
        "source_b", "english-label-v1",
    ))
    engine.add_projection(Projection(
        "p_a_weight", "duck_a", "weight", ProjectionType.NUMERIC, 2.0,
        "source_a", "measured-mass-v1", unit="kg", scale=1.0,
    ))
    engine.add_projection(Projection(
        "p_b_weight", "duck_b", "weight", ProjectionType.NUMERIC, 2.5,
        "source_b", "measured-mass-v1", unit="kg", scale=1.0,
    ))
    engine.add_projection(Projection(
        "p_c_wheels", "car_a", "wheels", ProjectionType.NUMERIC, 4.0,
        "source_c", "count-v1", unit="count", scale=1.0,
    ))
    engine.add_relation(Relation("duck_a", "duck_b", "relation_source"))
    engine.add_relation(Relation("duck_a", "car_a", "relation_source"))
    print(json.dumps(engine.explore_neighborhood("duck_a", depth=1).to_dict(),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    demo()