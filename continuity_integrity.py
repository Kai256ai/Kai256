#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
continuity_integrity.py — KAI256 Continuity & Integrity Signals  v0.4.0

Signal layer over PASS IT FORWARD / MPPE records. It reads explicit evidence
records and declarations and emits observable continuity signals with traceable
evidence ids. It does not build a second reality graph.

NOT done here: fake/true classification, intent, motive, authorship, cause,
semantic equivalence, source authentication, independence of sources.
Absence of a record is UNKNOWN or UNOBSERVED, never proof that something did
not happen.

Python >= 3.10, standard library only.
"""
from __future__ import annotations

import hashlib
import json
import unicodedata
from collections import deque
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from enum import Enum
from typing import Iterable, Optional

__version__ = "0.4.0"
SCHEMA = "kai256.continuity_integrity.report.v3"
ENGINE_NAME = "KAI256 Continuity & Integrity Signals"
INTERPRETATION = "INTERPRETATION"

LIMITATIONS = (
    "A signal is an observable pattern candidate, not a verdict that content is true, false or fabricated.",
    "UNKNOWN is not FALSE: a missing origin, lineage or execution record means the record is absent from the analysed set.",
    "Only declared lineage (parent_evidence_ids) is analysed. Undeclared copying cannot be seen.",
    "SHARED_UPSTREAM_LINEAGE and RAPID_REPETITION never establish independence or corroboration.",
    "A missing execution record means UNOBSERVED, not proof that execution did not occur.",
    "Timestamp order and co-occurrence do not establish causation.",
    "Fingerprints match exact content after NFKC, case folding and whitespace collapse. Semantic equivalence is not detected.",
    "Lifecycle signals pair observed publication/removal episodes in time order; republication starts a new episode after a removal. Reasons are not inferred.",
    "Rapid repetition reports maximal qualifying time windows; overlapping windows may be reported separately.",
    "Source labels are descriptive metadata, not authenticated origin identities and not proof of independence.",
    "Intent, motive, authorship and psychological traits are outside scope.",
    "Lineage roots are computed per record; worst-case cost is quadratic in record count. Intended for batches of thousands of records.",
)


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class SignalCode(str, Enum):
    ORIGIN_NOT_RECORDED = "ORIGIN_NOT_RECORDED"
    LINEAGE_GAP = "LINEAGE_GAP"
    SHARED_UPSTREAM_LINEAGE = "SHARED_UPSTREAM_LINEAGE"
    RAPID_REPETITION = "RAPID_REPETITION"
    SHORT_OBSERVED_LIFECYCLE = "SHORT_OBSERVED_LIFECYCLE"
    EXPLICIT_REMOVAL = "EXPLICIT_REMOVAL"
    CONTENT_REVISION = "CONTENT_REVISION"
    CONTENT_CLEARED = "CONTENT_CLEARED"
    DECLARATION_WITHOUT_EXECUTION_TRACE = "DECLARATION_WITHOUT_EXECUTION_TRACE"
    EXECUTION_STATUS_MISMATCH = "EXECUTION_STATUS_MISMATCH"
    EXECUTION_STATUS_PARTIAL_MISMATCH = "EXECUTION_STATUS_PARTIAL_MISMATCH"
    TIMESTAMP_CONFLICT = "TIMESTAMP_CONFLICT"
    GRAPH_CYCLE = "GRAPH_CYCLE"


class RecordKind(str, Enum):
    PUBLISHED = "PUBLISHED"
    REMOVED = "REMOVED"
    OBSERVED = "OBSERVED"


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

def _text(name: str, value: object, *, max_len: int = 512) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{name} must be str")
    if not value.strip():
        raise ValueError(f"{name} must not be empty")
    if len(value) > max_len:
        raise ValueError(f"{name} exceeds {max_len} characters")
    return value


def _optional_text(name: str, value: object, *, max_len: int = 512) -> Optional[str]:
    return None if value is None else _text(name, value, max_len=max_len)


def _str_tuple(name: str, values: object) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)) or not isinstance(values, (list, tuple)):
        raise TypeError(f"{name} must be a list or tuple of str")
    items = tuple(_text(name, v, max_len=256) for v in values)
    if len(set(items)) != len(items):
        raise ValueError(f"{name} must not contain duplicates")
    return items


def _parse_time(name: str, value: object) -> datetime:
    """ISO-8601 with an explicit offset or 'Z'. Returns aware UTC.
    'Z' is rewritten to '+00:00' because datetime.fromisoformat on Python 3.10
    does not accept the 'Z' suffix."""
    text = _text(name, value, max_len=64)
    normalized = text[:-1] + "+00:00" if text[-1] in ("Z", "z") else text
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValueError(f"{name} must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{name} must include a timezone offset or Z")
    return parsed.astimezone(timezone.utc)


def fingerprint(content: str) -> Optional[str]:
    """Exact-normalised content digest. Empty or whitespace-only content -> None."""
    if not isinstance(content, str):
        raise TypeError("content must be str")
    if not content.strip():
        return None
    normalized = " ".join(unicodedata.normalize("NFKC", content).casefold().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _seconds(start: datetime, end: datetime) -> float:
    return (end - start).total_seconds()


def _root_label(root: tuple[str, str]) -> str:
    """Stable display label; internal root kind remains separate from record IDs."""
    kind, value = root
    return value if kind == "record" else f"unresolved:{value}"


def _by_object(ordered: Iterable["EvidenceRecord"]) -> dict[str, list["EvidenceRecord"]]:
    groups: dict[str, list[EvidenceRecord]] = {}
    for record in ordered:
        if record.object_id is not None:
            groups.setdefault(record.object_id, []).append(record)
    return groups


def _strongly_connected(nodes: Iterable[str], edges: dict[str, tuple[str, ...]]) -> list[list[str]]:
    """Iterative Tarjan. Returns components with sorted members. No recursion."""
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    on_stack: set[str] = set()
    stack: list[str] = []
    components: list[list[str]] = []
    counter = 0

    for root in sorted(nodes):
        if root in index:
            continue
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on_stack.add(root)
        work = [(root, iter(sorted(edges.get(root, ()))))]

        while work:
            node, children = work[-1]
            descended = False
            for child in children:
                if child not in index:
                    index[child] = low[child] = counter
                    counter += 1
                    stack.append(child)
                    on_stack.add(child)
                    work.append((child, iter(sorted(edges.get(child, ())))))
                    descended = True
                    break
                if child in on_stack:
                    low[node] = min(low[node], index[child])
            if descended:
                continue

            work.pop()
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])
            if low[node] == index[node]:
                component: list[str] = []
                while True:
                    member = stack.pop()
                    on_stack.discard(member)
                    component.append(member)
                    if member == node:
                        break
                components.append(sorted(component))
    return components


# ---------------------------------------------------------------------------
# Inputs and outputs
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ContinuityIntegrityConfig:
    rapid_window_seconds: int = 600
    rapid_repeat_minimum: int = 3
    short_lifecycle_seconds: int = 3600
    completion_statuses: frozenset = frozenset({"COMPLETED", "DONE", "SUCCEEDED"})
    emit_origin_not_recorded: bool = True
    emit_partial_execution_mismatch: bool = True

    def __post_init__(self) -> None:
        for name in ("rapid_window_seconds", "short_lifecycle_seconds"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative int")
        value = self.rapid_repeat_minimum
        if isinstance(value, bool) or not isinstance(value, int) or value < 2:
            raise ValueError("rapid_repeat_minimum must be an int >= 2")

        raw = self.completion_statuses
        if isinstance(raw, (str, bytes)) or not isinstance(raw, (set, frozenset, tuple, list)):
            raise TypeError("completion_statuses must be a set, frozenset, tuple or list of str")
        statuses = frozenset(
            _text("completion_status", s, max_len=64).strip().upper() for s in raw
        )
        if not statuses:
            raise ValueError("completion_statuses must not be empty")
        object.__setattr__(self, "completion_statuses", statuses)

        for name in ("emit_origin_not_recorded", "emit_partial_execution_mismatch"):
            if not isinstance(getattr(self, name), bool):
                raise TypeError(f"{name} must be bool")


@dataclass(frozen=True, eq=False)
class EvidenceRecord:
    """One observed or declared record. eq=False: records are identified by object, and
    the dataclass is never hashed by content, so mutable fields cannot break hashing."""
    evidence_id: str
    source: str
    medium: str
    locator: str
    observed_at: str
    content: str
    parent_evidence_ids: tuple[str, ...] = ()
    origin_declared: bool = True
    kind: RecordKind = RecordKind.OBSERVED
    execution_ref: Optional[str] = None
    status: Optional[str] = None
    object_id: Optional[str] = None

    def __post_init__(self) -> None:
        _text("evidence_id", self.evidence_id, max_len=256)
        _text("source", self.source, max_len=256)
        _text("medium", self.medium, max_len=64)
        _text("locator", self.locator, max_len=1024)
        _parse_time("observed_at", self.observed_at)
        if not isinstance(self.content, str):
            raise TypeError("content must be str (may be empty)")
        object.__setattr__(
            self, "parent_evidence_ids",
            _str_tuple("parent_evidence_ids", self.parent_evidence_ids),
        )
        if not isinstance(self.origin_declared, bool):
            raise TypeError("origin_declared must be bool")
        try:
            kind = RecordKind(self.kind)
        except ValueError as exc:
            allowed = [k.value for k in RecordKind]
            raise ValueError(f"kind must be one of {allowed}") from exc
        object.__setattr__(self, "kind", kind)
        object.__setattr__(self, "execution_ref",
                           _optional_text("execution_ref", self.execution_ref, max_len=256))
        status = _optional_text("status", self.status, max_len=64)
        object.__setattr__(self, "status", None if status is None else status.strip().upper())
        object.__setattr__(self, "object_id",
                           _optional_text("object_id", self.object_id, max_len=256))


@dataclass(frozen=True, eq=False)
class DeclarationRecord:
    declaration_id: str
    execution_ref: str
    declared_status: str
    evidence_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _text("declaration_id", self.declaration_id, max_len=256)
        _text("execution_ref", self.execution_ref, max_len=256)
        status = _text("declared_status", self.declared_status, max_len=64)
        object.__setattr__(self, "declared_status", status.strip().upper())
        object.__setattr__(self, "evidence_ids",
                           _str_tuple("evidence_ids", self.evidence_ids))


@dataclass(frozen=True, eq=False)
class Signal:
    code: SignalCode
    subject_id: str
    evidence_ids: tuple[str, ...]
    details: dict
    epistemic_status: str = INTERPRETATION

    def to_dict(self) -> dict:
        return {
            "code": self.code.value,
            "subject_id": self.subject_id,
            "evidence_ids": list(self.evidence_ids),
            "details": dict(self.details),
            "epistemic_status": self.epistemic_status,
        }


# ---------------------------------------------------------------------------
# Analyzer
# ---------------------------------------------------------------------------

class ContinuityIntegrityAnalyzer:
    def __init__(self, config: Optional[ContinuityIntegrityConfig] = None, **overrides) -> None:
        base = ContinuityIntegrityConfig() if config is None else config
        if not isinstance(base, ContinuityIntegrityConfig):
            raise TypeError("config must be ContinuityIntegrityConfig")
        self.config = replace(base, **overrides) if overrides else base
        self._records: dict[str, EvidenceRecord] = {}
        self._times: dict[str, datetime] = {}
        self._declarations: dict[str, DeclarationRecord] = {}
        self._root_cache: dict[str, frozenset[tuple[str, str]]] = {}

    # --- registration -----------------------------------------------------

    def add_record(self, record: EvidenceRecord) -> None:
        if not isinstance(record, EvidenceRecord):
            raise TypeError("record must be EvidenceRecord")
        if record.evidence_id in self._records:
            raise ValueError(f"duplicate evidence_id: {record.evidence_id}")
        self._records[record.evidence_id] = record
        self._times[record.evidence_id] = _parse_time("observed_at", record.observed_at)

    def add_declaration(self, declaration: DeclarationRecord) -> None:
        if not isinstance(declaration, DeclarationRecord):
            raise TypeError("declaration must be DeclarationRecord")
        if declaration.declaration_id in self._declarations:
            raise ValueError(f"duplicate declaration_id: {declaration.declaration_id}")
        self._declarations[declaration.declaration_id] = declaration

    # --- lineage ----------------------------------------------------------

    def _roots(self, start: str) -> frozenset[tuple[str, str]]:
        """Leaves of the declared upward lineage from `start`.
        A leaf is a record without parents. A missing parent is kept as 'unresolved:<id>'.
        A cycle with no leaf yields an empty set. Iterative and cycle-safe."""
        cached = self._root_cache.get(start)
        if cached is not None:
            return cached
        found: set[tuple[str, str]] = set()
        seen = {start}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            parents = self._records[current].parent_evidence_ids
            if not parents:
                found.add(("record", current))
                continue
            for pid in parents:
                if pid not in self._records:
                    found.add(("unresolved", pid))
                elif pid not in seen:
                    seen.add(pid)
                    queue.append(pid)
        result = frozenset(found)
        self._root_cache[start] = result
        return result

    # --- analysis ---------------------------------------------------------

    def analyze(self) -> dict:
        signals: list[Signal] = []
        warnings: list[str] = []

        ordered = sorted(
            self._records.values(),
            key=lambda r: (self._times[r.evidence_id], r.evidence_id),
        )
        self._root_cache = {}
        roots = {r.evidence_id: self._roots(r.evidence_id) for r in ordered}
        fps = {r.evidence_id: fingerprint(r.content) for r in ordered}

        self._check_origin_and_lineage(ordered, signals)
        self._check_shared_upstream(ordered, fps, roots, signals)
        self._check_repetition(ordered, fps, roots, signals)
        self._check_lifecycle(ordered, signals, warnings)
        self._check_content_transitions(ordered, fps, signals)
        self._check_declarations(signals, warnings)
        self._check_chronology(ordered, signals)
        self._check_cycles(ordered, signals)

        signals.sort(key=lambda s: (s.code.value, s.subject_id, s.evidence_ids))
        return {
            "schema": SCHEMA,
            "engine": ENGINE_NAME,
            "version": __version__,
            "claim_allowed": False,
            "config": self._config_view(),
            "records_analyzed": len(self._records),
            "declarations_analyzed": len(self._declarations),
            "declaration_context": self._declaration_observations(),
            "signal_count": len(signals),
            "signals": [s.to_dict() for s in signals],
            "warnings": sorted(warnings),
            "limitations": list(LIMITATIONS),
        }

    def to_json(self, *, indent: int = 2) -> str:
        return json.dumps(self.analyze(), ensure_ascii=False, sort_keys=True,
                          indent=indent, allow_nan=False)

    # --- checks -----------------------------------------------------------

    def _check_origin_and_lineage(self, ordered, signals) -> None:
        for r in ordered:
            if self.config.emit_origin_not_recorded and not r.origin_declared:
                signals.append(Signal(
                    SignalCode.ORIGIN_NOT_RECORDED, r.evidence_id, (r.evidence_id,),
                    {"source": r.source,
                     "note": "origin not recorded; this is UNKNOWN, not a finding of fabrication"},
                ))
            missing = sorted(p for p in r.parent_evidence_ids if p not in self._records)
            if missing:
                signals.append(Signal(
                    SignalCode.LINEAGE_GAP, r.evidence_id, (r.evidence_id,),
                    {"missing_parent_ids": missing,
                     "note": "declared parent is not among the analysed records"},
                ))

    def _check_shared_upstream(self, ordered, fps, roots, signals) -> None:
        """One signal per (fingerprint, typed declared root), not per pair."""
        groups: dict[tuple[str, tuple[str, str]], list[str]] = {}
        for r in ordered:
            fp = fps[r.evidence_id]
            if fp is None:
                continue
            for root in roots[r.evidence_id]:
                if root[0] != "record":
                    continue  # unresolved references are not verified roots
                groups.setdefault((fp, root), []).append(r.evidence_id)

        for (fp, root) in sorted(groups):
            members = sorted(groups[(fp, root)])
            if len(members) < 2:
                continue
            label = _root_label(root)
            signals.append(Signal(
                SignalCode.SHARED_UPSTREAM_LINEAGE, label, tuple(members),
                {"fingerprint": fp[:16],
                 "common_root": label,
                 "common_root_kind": root[0],
                 "member_count": len(members),
                 "distinct_sources": sorted({self._records[m].source for m in members}),
                 "note": ("declared shared lineage; source labels are descriptive only; "
                          "not independent corroboration")},
            ))

    def _check_repetition(self, ordered, fps, roots, signals) -> None:
        by_fp: dict[str, list[str]] = {}
        for r in ordered:
            fp = fps[r.evidence_id]
            if fp is not None:
                by_fp.setdefault(fp, []).append(r.evidence_id)

        window = self.config.rapid_window_seconds
        minimum = self.config.rapid_repeat_minimum
        for fp in sorted(by_fp):
            members = by_fp[fp]  # ordered by observed_at, then evidence_id
            right = 0
            for left in range(len(members)):
                if right < left:
                    right = left
                start_time = self._times[members[left]]
                while (right + 1 < len(members)
                       and _seconds(start_time, self._times[members[right + 1]]) <= window):
                    right += 1

                # Emit only maximal windows: if the previous record also fits,
                # this window is contained in an earlier qualifying window.
                can_extend_left = (
                    left > 0
                    and _seconds(self._times[members[left - 1]],
                                 self._times[members[right]]) <= window
                )
                if right - left + 1 >= minimum and not can_extend_left:
                    cluster = members[left:right + 1]
                    signals.append(self._repetition_signal(fp, cluster, roots))

    def _repetition_signal(self, fp: str, cluster: list[str], roots) -> Signal:
        common = set(roots[cluster[0]])
        for eid in cluster[1:]:
            common &= roots[eid]
        common_known = {root for root in common if root[0] == "record"}
        common_unresolved = {root for root in common if root[0] == "unresolved"}

        if common_known:
            lineage_status = "SHARED_ROOT_DECLARED"
        elif any(self._records[e].parent_evidence_ids for e in cluster):
            lineage_status = "PARTIAL_LINEAGE_RECORDED"
        else:
            lineage_status = "NO_LINEAGE_RECORDED"

        return Signal(
            SignalCode.RAPID_REPETITION, cluster[0], tuple(sorted(cluster)),
            {"count": len(cluster),
             "window_seconds": self.config.rapid_window_seconds,
             "fingerprint": fp[:16],
             "distinct_sources": sorted({self._records[e].source for e in cluster}),
             "first_seen": self._records[cluster[0]].observed_at,
             "last_seen": self._records[cluster[-1]].observed_at,
             "lineage_status": lineage_status,
             "common_root": sorted(_root_label(root) for root in common_known),
             "shared_unresolved_parent_ids": sorted(root[1] for root in common_unresolved),
             "note": ("repetition is an observable pattern; lineage_status states only what "
                      "was declared, and neither outcome establishes independence")},
        )

    def _check_lifecycle(self, ordered, signals, warnings) -> None:
        """Pair each publication episode with its next observed removal."""
        for oid, recs in sorted(_by_object(ordered).items()):
            first_pub_time = next((self._times[r.evidence_id] for r in recs
                                   if r.kind is RecordKind.PUBLISHED), None)
            active_start = None
            active_publications: list[str] = []
            episode_index = 0

            for r in recs:
                if r.kind is RecordKind.PUBLISHED:
                    if active_start is None:
                        active_start = r
                        active_publications = [r.evidence_id]
                    else:
                        # Additional publication while the object is already
                        # observed as active is retained as an event in the episode.
                        active_publications.append(r.evidence_id)

                elif r.kind is RecordKind.REMOVED:
                    signals.append(Signal(
                        SignalCode.EXPLICIT_REMOVAL, oid, (r.evidence_id,),
                        {"observed_at": r.observed_at,
                         "note": "explicit removal record; cause not inferred"},
                    ))

                    if active_start is None:
                        if first_pub_time is not None and self._times[r.evidence_id] < first_pub_time:
                            warnings.append(
                                f"{oid}: removal records precede first publication; "
                                "lifecycle not evaluated for this removal"
                            )
                        else:
                            warnings.append(
                                f"{oid}: removal {r.evidence_id} has no preceding "
                                "unclosed publication in the analysed records"
                            )
                        continue

                    episode_index += 1
                    duration = _seconds(
                        self._times[active_start.evidence_id],
                        self._times[r.evidence_id],
                    )
                    if duration <= self.config.short_lifecycle_seconds:
                        signals.append(Signal(
                            SignalCode.SHORT_OBSERVED_LIFECYCLE, oid,
                            tuple(sorted((*active_publications, r.evidence_id))),
                            {"duration_seconds": duration,
                             "episode_index": episode_index,
                             "publication_ids": list(active_publications),
                             "start_event": active_start.evidence_id,
                             "terminal_event": r.evidence_id,
                             "note": ("observed publication episode to observed removal; "
                                      "reasons and unobserved mirrors are not inferred")},
                        ))

                    active_start = None
                    active_publications = []

            if active_start is not None:
                warnings.append(
                    f"{oid}: publication episode starting at "
                    f"{active_start.evidence_id} has no subsequent removal in the analysed records"
                )

    def _check_content_transitions(self, ordered, fps, signals) -> None:
        """Compares neighbours within one object only (K4, K10)."""
        for oid, recs in sorted(_by_object(ordered).items()):
            for prev, cur in zip(recs, recs[1:]):
                fp_prev = fps[prev.evidence_id]
                fp_cur = fps[cur.evidence_id]
                if fp_prev is None:
                    continue  # nothing to clear or revise from
                if fp_cur is None:
                    signals.append(Signal(
                        SignalCode.CONTENT_CLEARED, oid,
                        (prev.evidence_id, cur.evidence_id),
                        {"previous_at": prev.observed_at,
                         "current_at": cur.observed_at,
                         "previous_fingerprint": fp_prev[:16]},
                    ))
                elif fp_cur != fp_prev:
                    signals.append(Signal(
                        SignalCode.CONTENT_REVISION, oid,
                        (prev.evidence_id, cur.evidence_id),
                        {"previous_fingerprint": fp_prev[:16],
                         "current_fingerprint": fp_cur[:16],
                         "previous_at": prev.observed_at,
                         "current_at": cur.observed_at},
                    ))

    def _declaration_observations(self) -> list[dict]:
        """Return neutral per-declaration context without turning absence into a verdict."""
        by_exec: dict[str, list[EvidenceRecord]] = {}
        for r in self._records.values():
            if r.execution_ref is not None:
                by_exec.setdefault(r.execution_ref, []).append(r)

        observations = []
        for decl in sorted(self._declarations.values(), key=lambda d: d.declaration_id):
            unknown = sorted(e for e in decl.evidence_ids if e not in self._records)
            known = sorted(e for e in decl.evidence_ids if e in self._records)
            execs = sorted(by_exec.get(decl.execution_ref, []),
                           key=lambda r: (self._times[r.evidence_id], r.evidence_id))
            statuses = sorted({r.status for r in execs if r.status is not None})

            if not execs:
                trace_status = "NO_EXECUTION_RECORD"
                comparison_status = "NOT_COMPARABLE"
            elif not statuses:
                trace_status = "EXECUTION_RECORDS_WITHOUT_STATUS"
                comparison_status = "NOT_COMPARABLE"
            else:
                trace_status = "EXECUTION_STATUS_OBSERVED"
                if decl.declared_status not in statuses:
                    comparison_status = "MISMATCH"
                elif len(statuses) > 1:
                    comparison_status = "PARTIAL_MISMATCH"
                else:
                    comparison_status = "MATCH"

            observations.append({
                "declaration_id": decl.declaration_id,
                "execution_ref": decl.execution_ref,
                "declared_status": decl.declared_status,
                "execution_trace_status": trace_status,
                "comparison_status": comparison_status,
                "observed_statuses": statuses,
                "cited_evidence_ids": known,
                "unknown_evidence_ids": unknown,
                "execution_evidence_ids": [r.evidence_id for r in execs],
                "epistemic_status": "OBSERVATION",
            })
        return observations

    def _check_declarations(self, signals, warnings) -> None:
        for item in self._declaration_observations():
            decl_id = item["declaration_id"]
            execution_ref = item["execution_ref"]
            declared_status = item["declared_status"]
            unknown = item["unknown_evidence_ids"]
            known = item["cited_evidence_ids"]
            exec_ids = item["execution_evidence_ids"]
            observed = item["observed_statuses"]
            trace_status = item["execution_trace_status"]
            comparison = item["comparison_status"]

            if unknown:
                warnings.append(f"{decl_id}: cites unknown evidence {unknown}")

            if trace_status == "NO_EXECUTION_RECORD":
                # Only completion claims create a gap signal. Other states remain
                # visible in declaration_context without being escalated.
                if declared_status in self.config.completion_statuses:
                    signals.append(Signal(
                        SignalCode.DECLARATION_WITHOUT_EXECUTION_TRACE, decl_id, tuple(known),
                        {"execution_ref": execution_ref,
                         "declared_status": declared_status,
                         "execution_status": "UNOBSERVED",
                         "note": "no execution record in the analysed set; not proof of non-execution"},
                    ))
                continue

            if trace_status == "EXECUTION_RECORDS_WITHOUT_STATUS":
                warnings.append(
                    f"{decl_id}: execution records for {execution_ref} carry no status"
                )
                continue

            evidence = tuple(sorted(set(known) | set(exec_ids)))
            if comparison == "MISMATCH":
                signals.append(Signal(
                    SignalCode.EXECUTION_STATUS_MISMATCH, decl_id, evidence,
                    {"execution_ref": execution_ref,
                     "declared_status": declared_status,
                     "observed_statuses": observed,
                     "mismatch_kind": "none_match"},
                ))
            elif comparison == "PARTIAL_MISMATCH" and self.config.emit_partial_execution_mismatch:
                signals.append(Signal(
                    SignalCode.EXECUTION_STATUS_PARTIAL_MISMATCH, decl_id, evidence,
                    {"execution_ref": execution_ref,
                     "declared_status": declared_status,
                     "observed_statuses": observed,
                     "mismatch_kind": "mixed_statuses"},
                ))

    def _check_chronology(self, ordered, signals) -> None:
        """Declared ancestors observed later than their descendant, at any depth (K12)."""
        for r in ordered:
            child_time = self._times[r.evidence_id]
            seen = {r.evidence_id}
            queue = deque([(r.evidence_id, 0)])
            while queue:
                current, depth = queue.popleft()
                for pid in self._records[current].parent_evidence_ids:
                    if pid not in self._records or pid in seen:
                        continue
                    seen.add(pid)
                    queue.append((pid, depth + 1))
                    if self._times[pid] > child_time:
                        signals.append(Signal(
                            SignalCode.TIMESTAMP_CONFLICT, r.evidence_id,
                            tuple(sorted({pid, r.evidence_id})),
                            {"ancestor_id": pid,
                             "ancestor_at": self._records[pid].observed_at,
                             "child_at": r.observed_at,
                             "hops": depth + 1,
                             "note": "declared ancestor is observed later than its descendant"},
                        ))

    def _check_cycles(self, ordered, signals) -> None:
        """Strongly connected components. Members are sorted; order and direction are not
        reported, so there is no rotation-dedupe problem (K9)."""
        edges = {
            r.evidence_id: tuple(p for p in r.parent_evidence_ids if p in self._records)
            for r in ordered
        }
        for component in _strongly_connected(edges.keys(), edges):
            is_cycle = len(component) > 1 or component[0] in edges[component[0]]
            if is_cycle:
                signals.append(Signal(
                    SignalCode.GRAPH_CYCLE, component[0], tuple(component),
                    {"cycle_members": component,
                     "member_count": len(component),
                     "note": "members form a declared lineage loop; order and direction not reported"},
                ))

    def _config_view(self) -> dict:
        c = self.config
        return {
            "rapid_window_seconds": c.rapid_window_seconds,
            "rapid_repeat_minimum": c.rapid_repeat_minimum,
            "short_lifecycle_seconds": c.short_lifecycle_seconds,
            "completion_statuses": sorted(c.completion_statuses),
            "emit_origin_not_recorded": c.emit_origin_not_recorded,
            "emit_partial_execution_mismatch": c.emit_partial_execution_mismatch,
        }


def analyze_records(records: Iterable[EvidenceRecord],
                    declarations: Iterable[DeclarationRecord] = (),
                    config: Optional[ContinuityIntegrityConfig] = None,
                    **overrides) -> dict:
    analyzer = ContinuityIntegrityAnalyzer(config, **overrides)
    for record in records:
        analyzer.add_record(record)
    for declaration in declarations:
        analyzer.add_declaration(declaration)
    return analyzer.analyze()


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------

def demo() -> None:
    analyzer = ContinuityIntegrityAnalyzer(rapid_window_seconds=600, rapid_repeat_minimum=3)
    analyzer.add_record(EvidenceRecord(
        "e1", "source-A", "post", "demo://1", "2026-12-01T10:00:00Z",
        "A new public statement", origin_declared=True,
    ))
    analyzer.add_record(EvidenceRecord(
        "e2", "source-B", "post", "demo://2", "2026-12-01T10:02:00Z",
        "A new public statement", parent_evidence_ids=("e1",),
    ))
    analyzer.add_record(EvidenceRecord(
        "e3", "source-C", "post", "demo://3", "2026-12-01T10:04:00Z",
        "A new public statement", parent_evidence_ids=("e1",),
    ))
    analyzer.add_declaration(DeclarationRecord("d1", "task-42", "COMPLETED", ("e1",)))
    print(analyzer.to_json())


if __name__ == "__main__":
    demo()