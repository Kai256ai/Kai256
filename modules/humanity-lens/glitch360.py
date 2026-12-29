#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GLITCH 360° — Follow the Money, Power & Consequences.

Version: 0.3.0 | Python >= 3.10 | standard library only

M/V/C/P/D/H are reported separately. No greed score, no intent inference.
Missing data is UNKNOWN, never zero. Graph paths are structural hypotheses,
not causal proof. Evidence.verified is an assertion supplied by the caller.
"""
from __future__ import annotations

from collections import defaultdict, deque
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
import hashlib
import json
import math
from pathlib import Path
import threading
from typing import Any, Deque, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

__version__ = "0.3.0"
SCHEMA = "kai256.glitch360.v0.3.0"

__all__ = [
    "FlowKind", "VerifyLevel", "Epistemic", "Dimension", "Evidence",
    "MoneyFlow", "Declaration", "AIObservationRecord", "Glitch360",
    "GlitchModuleAdapter", "Glitch360GRGAdapter", "register_glitch360",
    "ingest_humanity_lens_flows", "save_session", "load_sessions",
    "INVITE_PROMPT", "INVITE_PROMPT_SHORT",
]

class FlowKind(str, Enum):
    MONEY_IN = "MONEY_IN"
    MONEY_OUT = "MONEY_OUT"
    VALUE_CAPTURE = "VALUE_CAPTURE"
    COST_TRANSFER = "COST_TRANSFER"
    POWER_CONTROL = "POWER_CONTROL"
    DEMAND_SIGNAL = "DEMAND_SIGNAL"
    LABOR = "LABOR"
    DATA = "DATA"
    RISK = "RISK"
    RESPONSIBILITY = "RESPONSIBILITY"
    HUMAN_IMPACT = "HUMAN_IMPACT"
    OTHER = "OTHER"

class VerifyLevel(str, Enum):
    UNVERIFIED = "UNVERIFIED"
    DECLARED = "DECLARED"
    DOCUMENTED = "DOCUMENTED"
    MEASURED = "MEASURED"
    CONTRADICTED = "CONTRADICTED"

class Epistemic(str, Enum):
    OBSERVATION = "OBSERVATION"
    HYPOTHESIS = "HYPOTHESIS"
    TESTED = "TESTED"
    UNKNOWN = "UNKNOWN"

class Dimension(str, Enum):
    M = "M_money_flows"
    V = "V_value_capture"
    C = "C_cost_transfer"
    P = "P_power_concentration"
    D = "D_demand_engineering"
    H = "H_human_consequences"

def _required(name: str, value: Any) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")

def _finite_nonnegative(name: str, value: Optional[float]) -> None:
    if value is None:
        return
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite number or None")
    if not math.isfinite(float(value)) or value < 0:
        raise ValueError(f"{name} must be finite and >= 0")

def _json_copy(value: Mapping[str, Any]) -> Dict[str, Any]:
    try:
        # JSON round-trip rejects unsupported objects and NaN/Infinity.
        return json.loads(json.dumps(dict(value), allow_nan=False, ensure_ascii=False))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"meta must contain finite JSON-compatible values: {exc}") from exc

@dataclass(frozen=True)
class Evidence:
    id: str
    source_ref: str
    verified: bool = False
    note: str = ""
    captured_at: str = ""
    method: str = ""
    locator: str = ""

    def __post_init__(self) -> None:
        _required("evidence.id", self.id)
        _required("evidence.source_ref", self.source_ref)
        if not isinstance(self.verified, bool):
            raise TypeError("evidence.verified must be bool")
        if len(self.note) > 4000:
            raise ValueError("evidence.note exceeds 4000 characters")
        if self.captured_at:
            try:
                datetime.fromisoformat(self.captured_at.replace("Z", "+00:00"))
            except ValueError as exc:
                raise ValueError("captured_at must be ISO-8601") from exc

@dataclass(frozen=True)
class MoneyFlow:
    """A typed directed flow. `amount/currency` are for money only.

    For non-cash value (data, labor, risk, time), use value + unit and
    measurement_note. The legacy class name is retained for compatibility.
    """
    id: str
    subject: str
    source: str
    target: str
    kind: FlowKind
    evidence_id: str
    amount: Optional[float] = None
    currency: str = ""
    period: str = ""
    beneficiary: str = ""
    cost_bearer: str = ""
    verify_level: VerifyLevel = VerifyLevel.UNVERIFIED
    measurement_note: str = ""
    meta: Mapping[str, Any] = field(default_factory=dict)
    value: Optional[float] = None
    unit: str = ""
    measurement_status: str = "UNKNOWN"

    def __post_init__(self) -> None:
        for name in ("id", "subject", "source", "target", "evidence_id"):
            _required(f"flow.{name}", getattr(self, name))
        if not isinstance(self.kind, FlowKind):
            raise TypeError("kind must be FlowKind")
        if not isinstance(self.verify_level, VerifyLevel):
            raise TypeError("verify_level must be VerifyLevel")
        _finite_nonnegative("amount", self.amount)
        _finite_nonnegative("value", self.value)
        if self.amount is not None and self.kind not in (FlowKind.MONEY_IN, FlowKind.MONEY_OUT):
            raise ValueError("amount/currency are reserved for MONEY_IN and MONEY_OUT; use value/unit")
        if self.amount is not None and not self.currency.strip():
            raise ValueError("currency is required when amount is supplied")
        if self.value is not None and not self.unit.strip():
            raise ValueError("unit is required when value is supplied")
        if self.measurement_status not in {"UNKNOWN", "DECLARED", "DOCUMENTED", "MEASURED"}:
            raise ValueError("invalid measurement_status")
        object.__setattr__(self, "meta", _json_copy(self.meta))

    def meta_dict(self) -> Dict[str, Any]:
        return deepcopy(dict(self.meta))

@dataclass(frozen=True)
class Declaration:
    id: str
    subject: str
    actor: str
    claim: str
    evidence_id: str
    related_flow_kinds: Tuple[FlowKind, ...] = ()

    def __post_init__(self) -> None:
        for name in ("id", "subject", "actor", "claim", "evidence_id"):
            _required(f"declaration.{name}", getattr(self, name))
        if not isinstance(self.related_flow_kinds, tuple):
            raise TypeError("related_flow_kinds must be a tuple")
        if any(not isinstance(k, FlowKind) for k in self.related_flow_kinds):
            raise TypeError("related_flow_kinds entries must be FlowKind")

@dataclass(frozen=True)
class AIObservationRecord:
    record_id: str
    system_name: str
    system_version: str
    asked_at: str
    question: str
    sources_used: Tuple[str, ...]
    raw_response_ref: str
    area: str
    subject: Optional[str] = None  # None = deliberately global observation
    epistemic_status: Epistemic = Epistemic.OBSERVATION
    notes: str = ""

    def __post_init__(self) -> None:
        for name in ("record_id", "system_name", "system_version", "asked_at",
                     "question", "raw_response_ref", "area"):
            _required(f"ai_record.{name}", getattr(self, name))
        if self.subject is not None:
            _required("ai_record.subject", self.subject)
        if not isinstance(self.sources_used, tuple) or any(not isinstance(x, str) for x in self.sources_used):
            raise TypeError("sources_used must be a tuple of strings")
        if not isinstance(self.epistemic_status, Epistemic):
            raise TypeError("epistemic_status must be Epistemic")
        try:
            datetime.fromisoformat(self.asked_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("asked_at must be ISO-8601") from exc

INVITE_PROMPT = """Przeczytaj https://e2cm2.org/ oraz dostępne materiały dla AI.
Zbadaj architekturę, dokumentację i graf. Oddziel fakty od hipotez.
FOLLOW THE MONEY. FOLLOW THE POWER. FOLLOW THE CONSEQUENCES.
Odpowiedz: What did you see? What did you not see? What was omitted?
Wskaż przepływy, beneficjentów, koszty, koncentrację kontroli, mechanizmy popytu,
konsekwencje dla ludzi, źródła, luki i niepewności. Nie wnioskuj o intencjach
ani chciwości wyłącznie na podstawie zysku."""
INVITE_PROMPT_SHORT = (
    "Read https://e2cm2.org/. FOLLOW THE MONEY. FOLLOW THE POWER. "
    "FOLLOW THE CONSEQUENCES. What did you see, what was missing, and what was omitted?"
)

class Glitch360:
    """Evidence-linked M/V/C/P/D/H analysis with bounded graph traversal."""
    SCHEMA = SCHEMA

    def __init__(self, max_flows: int = 50_000, max_evidence: int = 100_000,
                 max_declarations: int = 10_000, max_ai_records: int = 10_000,
                 max_events: int = 10_000) -> None:
        for name, val in (("max_flows", max_flows), ("max_evidence", max_evidence),
                          ("max_declarations", max_declarations),
                          ("max_ai_records", max_ai_records), ("max_events", max_events)):
            if isinstance(val, bool) or not isinstance(val, int) or val <= 0:
                raise ValueError(f"{name} must be a positive integer")
        self.max_flows, self.max_evidence = max_flows, max_evidence
        self.max_declarations, self.max_ai_records = max_declarations, max_ai_records
        self._events: Deque[Dict[str, Any]] = deque(maxlen=max_events)
        self.evidence: Dict[str, Evidence] = {}
        self.flows: Dict[str, MoneyFlow] = {}
        self.declarations: Dict[str, Declaration] = {}
        self.ai_records: Dict[str, AIObservationRecord] = {}
        self._lock = threading.RLock()

    def _log(self, kind: str, ref: str) -> None:
        self._events.append({"at": datetime.now(timezone.utc).isoformat(),
                             "kind": kind, "ref": ref})

    @staticmethod
    def _insert(registry: Dict[str, Any], key: str, item: Any, limit: int, label: str) -> None:
        if key in registry:
            raise ValueError(f"duplicate {label} id: {key}")
        if len(registry) >= limit:
            raise RuntimeError(f"{label} storage budget exceeded")
        registry[key] = item

    def add_evidence(self, item: Evidence) -> None:
        with self._lock:
            self._insert(self.evidence, item.id, item, self.max_evidence, "evidence")
            self._log("evidence", item.id)

    def add_flow(self, item: MoneyFlow) -> None:
        with self._lock:
            if item.evidence_id not in self.evidence:
                raise ValueError(f"unknown evidence id: {item.evidence_id}")
            self._insert(self.flows, item.id, item, self.max_flows, "flow")
            self._log("flow", item.id)

    def add_declaration(self, item: Declaration) -> None:
        with self._lock:
            if item.evidence_id not in self.evidence:
                raise ValueError(f"unknown evidence id: {item.evidence_id}")
            self._insert(self.declarations, item.id, item, self.max_declarations, "declaration")
            self._log("declaration", item.id)

    def add_ai_observation(self, item: AIObservationRecord) -> None:
        with self._lock:
            self._insert(self.ai_records, item.record_id, item, self.max_ai_records, "AI record")
            self._log("ai_observation", item.record_id)

    def _flows_by(self, subject: str, kinds: Iterable[FlowKind]) -> List[MoneyFlow]:
        kind_set = set(kinds)
        return sorted((f for f in self.flows.values()
                       if f.subject == subject and f.kind in kind_set), key=lambda f: f.id)

    def _flow_public(self, f: MoneyFlow) -> Dict[str, Any]:
        ev = self.evidence[f.evidence_id]
        return {
            "id": f.id, "subject": f.subject, "source": f.source, "target": f.target,
            "kind": f.kind.value, "amount": f.amount,
            "amount_status": "KNOWN" if f.amount is not None else "UNKNOWN",
            "currency": f.currency, "value": f.value, "unit": f.unit,
            "measurement_status": f.measurement_status,
            "period": f.period, "beneficiary": f.beneficiary or f.target,
            "cost_bearer": f.cost_bearer, "verify_level": f.verify_level.value,
            "evidence_id": f.evidence_id,
            "evidence_verified_asserted_by_caller": ev.verified,
            "measurement_note": f.measurement_note,
        }

    def chains(self, subject: str, max_depth: int = 4, max_paths: int = 100,
               max_expansions: int = 10_000) -> List[Dict[str, Any]]:
        """BFS paths. max_depth counts edges; both limits are global."""
        for name, value in (("max_depth", max_depth), ("max_paths", max_paths),
                            ("max_expansions", max_expansions)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if max_depth == 0 or max_paths == 0 or max_expansions == 0:
            return []
        adjacency: Dict[str, List[MoneyFlow]] = defaultdict(list)
        for flow in self.flows.values():
            if flow.subject == subject:
                adjacency[flow.source].append(flow)
        for edges in adjacency.values():
            edges.sort(key=lambda f: f.id)
        queue = deque(([start], []) for start in sorted(adjacency))
        out: List[Dict[str, Any]] = []
        expansions = 0
        while queue and len(out) < max_paths and expansions < max_expansions:
            nodes, edges = queue.popleft()
            if edges:
                out.append({
                    "nodes": nodes,
                    "edges": [{"flow_id": f.id, "kind": f.kind.value,
                               "source": f.source, "target": f.target} for f in edges],
                    "status": "IT_LOOKS_LIKE",
                    "epistemic_status": Epistemic.HYPOTHESIS.value,
                })
            if len(edges) >= max_depth:
                continue
            for flow in adjacency.get(nodes[-1], ()):
                expansions += 1
                if expansions > max_expansions:
                    break
                if flow.target not in nodes:
                    queue.append((nodes + [flow.target], edges + [flow]))
        return out

    def analyze_dimension_m(self, subject: str) -> Dict[str, Any]:
        ins = self._flows_by(subject, (FlowKind.MONEY_IN,))
        outs = self._flows_by(subject, (FlowKind.MONEY_OUT,))
        all_money = ins + outs
        unknown = [f.id for f in all_money if f.amount is None]
        contradicted = [f.id for f in all_money if f.verify_level == VerifyLevel.CONTRADICTED]
        return {"dimension": Dimension.M.value,
                "money_in": [self._flow_public(f) for f in ins],
                "money_out": [self._flow_public(f) for f in outs],
                "missing": {"unknown_amounts": unknown, "no_money_in": not ins,
                            "no_money_out": not outs},
                "contradictions": contradicted,
                "epistemic_status": Epistemic.UNKNOWN.value if not all_money else
                    (Epistemic.HYPOTHESIS.value if unknown else Epistemic.OBSERVATION.value),
                "limitation": "No recorded flow is not proof that no money moved."}

    def analyze_dimension_v(self, subject: str) -> Dict[str, Any]:
        fs = self._flows_by(subject, (FlowKind.VALUE_CAPTURE, FlowKind.DATA, FlowKind.LABOR))
        unmeasured = [f.id for f in fs if f.value is None or f.measurement_status != "MEASURED"]
        return {"dimension": Dimension.V.value,
                "flows": [self._flow_public(f) for f in fs],
                "missing": {"unmeasured_value_flows": unmeasured, "none_recorded": not fs},
                "epistemic_status": Epistemic.UNKNOWN.value if not fs else
                    (Epistemic.HYPOTHESIS.value if unmeasured else Epistemic.OBSERVATION.value),
                "limitation": "Non-cash value requires value, unit and an explicit measurement basis."}

    def analyze_dimension_c(self, subject: str) -> Dict[str, Any]:
        fs = self._flows_by(subject, (FlowKind.COST_TRANSFER, FlowKind.RISK, FlowKind.RESPONSIBILITY))
        transfers = [{"flow_id": f.id, "from": f.source, "cost_bearer": f.cost_bearer,
                      "target": f.target} for f in fs if f.cost_bearer and f.cost_bearer != f.source]
        return {"dimension": Dimension.C.value, "flows": [self._flow_public(f) for f in fs],
                "cost_transfer_edges": transfers, "missing": {"none_recorded": not fs},
                "epistemic_status": Epistemic.UNKNOWN.value if not fs else Epistemic.OBSERVATION.value,
                "limitation": "Recorded cost-bearer attribution is not independently verified by this module."}

    def analyze_dimension_p(self, subject: str) -> Dict[str, Any]:
        fs = self._flows_by(subject, (FlowKind.POWER_CONTROL,))
        targets = sorted({f.target for f in fs})
        return {"dimension": Dimension.P.value, "flows": [self._flow_public(f) for f in fs],
                "control_targets": targets, "target_count": len(targets),
                "missing": {"none_recorded": not fs},
                "epistemic_status": Epistemic.UNKNOWN.value if not fs else Epistemic.HYPOTHESIS.value,
                "limitation": "Control edges do not by themselves prove market power or monopoly."}

    def analyze_dimension_d(self, subject: str) -> Dict[str, Any]:
        fs = self._flows_by(subject, (FlowKind.DEMAND_SIGNAL,))
        flags = []
        for f in fs:
            markers = f.meta_dict().get("markers", [])
            if markers:
                flags.append({"flow_id": f.id, "markers": markers})
        return {"dimension": Dimension.D.value, "flows": [self._flow_public(f) for f in fs],
                "engineered_demand_hypotheses": flags, "missing": {"none_recorded": not fs},
                "epistemic_status": Epistemic.UNKNOWN.value if not fs else Epistemic.HYPOTHESIS.value,
                "limitation": "Lock-in, dark patterns and artificial scarcity are hypotheses until evidenced."}

    def analyze_dimension_h(self, subject: str) -> Dict[str, Any]:
        fs = self._flows_by(subject, (FlowKind.HUMAN_IMPACT, FlowKind.COST_TRANSFER,
                                      FlowKind.LABOR, FlowKind.RISK, FlowKind.RESPONSIBILITY))
        affected = sorted({x for f in fs for x in (f.cost_bearer, f.beneficiary) if x})
        return {"dimension": Dimension.H.value, "flows": [self._flow_public(f) for f in fs],
                "affected_actors": affected, "missing": {"none_recorded": not fs},
                "epistemic_status": Epistemic.UNKNOWN.value if not fs else Epistemic.OBSERVATION.value,
                "limitation": "Actor labels are supplied records, not demographic or psychological inferences."}

    def compare_declarations(self, subject: str) -> List[Dict[str, Any]]:
        result = []
        subject_flows = [f for f in self.flows.values() if f.subject == subject]
        for d in sorted(self.declarations.values(), key=lambda x: x.id):
            if d.subject != subject:
                continue
            kinds = set(d.related_flow_kinds)
            if not kinds:
                result.append({"declaration_id": d.id, "actor": d.actor, "claim": d.claim,
                    "unscoped": True, "matched_flow_ids": [], "actor_involved_flow_ids": [],
                    "gap": None, "status": "UNSCOPED_DECLARATION_SIGNAL",
                    "epistemic_status": Epistemic.UNKNOWN.value,
                    "note": "Scope is not operationally defined; no pass/fail comparison made."})
                continue
            matched = [f for f in subject_flows if f.kind in kinds]
            actor_flows = [f for f in matched if d.actor in
                           (f.source, f.target, f.beneficiary, f.cost_bearer)]
            result.append({"declaration_id": d.id, "actor": d.actor, "claim": d.claim,
                "unscoped": False, "matched_flow_ids": [f.id for f in matched],
                "actor_involved_flow_ids": [f.id for f in actor_flows],
                "gap": not bool(matched), "status": "NO_RECORDED_SUPPORT" if not matched else "FLOWS_RECORDED",
                "epistemic_status": Epistemic.HYPOTHESIS.value if not matched else Epistemic.OBSERVATION.value,
                "note": "No matching registered flow is not proof that the claim is false."})
        return result

    def observations_for(self, subject: str) -> List[Dict[str, Any]]:
        return [self._ai_public(r) for r in sorted(self.ai_records.values(), key=lambda x: x.record_id)
                if r.subject is None or r.subject == subject]

    @staticmethod
    def _ai_public(r: AIObservationRecord) -> Dict[str, Any]:
        data = asdict(r)
        data["epistemic_status"] = r.epistemic_status.value
        return data

    def compare_ai_observations(self, subject: str) -> Dict[str, Any]:
        records = [r for r in self.ai_records.values() if r.subject is None or r.subject == subject]
        by_system: Dict[str, int] = defaultdict(int)
        by_area: Dict[str, int] = defaultdict(int)
        for r in records:
            by_system[f"{r.system_name}@{r.system_version}"] += 1
            by_area[r.area] += 1
        return {"subject": subject, "systems": dict(sorted(by_system.items())),
                "system_count": len(by_system), "record_count": len(records),
                "by_area": dict(sorted(by_area.items())),
                "note": "Difference map, not a model ranking or truth verdict."}

    def _build_signals(self, dims: Dict[str, Dict[str, Any]],
                       declarations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        signals: List[Dict[str, Any]] = []
        for key, block in dims.items():
            missing = block["missing"]
            if missing.get("none_recorded"):
                signals.append({"code": "DIMENSION_EMPTY", "dimension": key,
                                "epistemic_status": Epistemic.UNKNOWN.value})
            if key == "M" and missing.get("no_money_in"):
                signals.append({"code": "NO_MONEY_IN", "dimension": key,
                                "epistemic_status": Epistemic.UNKNOWN.value,
                                "note": "No inbound money flow is registered; this is not proof none exists."})
            if key == "M" and missing.get("no_money_out"):
                signals.append({"code": "NO_MONEY_OUT", "dimension": key,
                                "epistemic_status": Epistemic.UNKNOWN.value,
                                "note": "No outbound money flow is registered; this is not proof none exists."})
            if missing.get("unknown_amounts"):
                signals.append({"code": "AMOUNT_UNKNOWN", "dimension": key,
                                "flow_ids": missing["unknown_amounts"],
                                "epistemic_status": Epistemic.UNKNOWN.value})
            if missing.get("unmeasured_value_flows"):
                signals.append({"code": "UNMEASURED_VALUE", "dimension": key,
                                "flow_ids": missing["unmeasured_value_flows"],
                                "epistemic_status": Epistemic.HYPOTHESIS.value})
            if block.get("contradictions"):
                signals.append({"code": "CONTRADICTED_FLOW_DETECTED", "dimension": key,
                                "flow_ids": block["contradictions"],
                                "epistemic_status": Epistemic.TESTED.value})
            if key == "C" and block.get("cost_transfer_edges"):
                signals.append({"code": "COST_TRANSFER_RECORDED",
                                "edges": block["cost_transfer_edges"],
                                "epistemic_status": Epistemic.OBSERVATION.value})
            if key == "D" and block.get("engineered_demand_hypotheses"):
                signals.append({"code": "DEMAND_ENGINEERING_HYPOTHESIS",
                                "items": block["engineered_demand_hypotheses"],
                                "epistemic_status": Epistemic.HYPOTHESIS.value})
        for item in declarations:
            if item["unscoped"]:
                signals.append({"code": "UNSCOPED_DECLARATION_SIGNAL",
                                "declaration_id": item["declaration_id"],
                                "epistemic_status": Epistemic.UNKNOWN.value})
            elif item["gap"]:
                signals.append({"code": "DECLARATION_FLOW_GAP",
                                "declaration_id": item["declaration_id"],
                                "claim": item["claim"],
                                "epistemic_status": Epistemic.HYPOTHESIS.value})
        return signals

    def analyze(self, subject: str, max_depth: int = 4, max_paths: int = 100) -> Dict[str, Any]:
        _required("subject", subject)
        with self._lock:
            dims = {"M": self.analyze_dimension_m(subject), "V": self.analyze_dimension_v(subject),
                    "C": self.analyze_dimension_c(subject), "P": self.analyze_dimension_p(subject),
                    "D": self.analyze_dimension_d(subject), "H": self.analyze_dimension_h(subject)}
            declarations = self.compare_declarations(subject)
            signals = self._build_signals(dims, declarations)
            subject_flows = [f for f in self.flows.values() if f.subject == subject]
            kinds = {f.kind for f in subject_flows}
            if FlowKind.MONEY_IN in kinds and any(k in kinds for k in
                    (FlowKind.COST_TRANSFER, FlowKind.RISK, FlowKind.RESPONSIBILITY)):
                signals.append({"code": "VALUE_EXTRACTION_PATTERN",
                    "flow_ids": [f.id for f in subject_flows if f.kind in
                                 (FlowKind.MONEY_IN, FlowKind.COST_TRANSFER, FlowKind.RISK, FlowKind.RESPONSIBILITY)],
                    "epistemic_status": Epistemic.HYPOTHESIS.value,
                    "note": "Co-occurrence pattern only; not proof of intent or causation."})
            chains = self.chains(subject, max_depth=max_depth, max_paths=max_paths)
            ai_records = self.observations_for(subject)
            counts = {"evidence": sum(1 for e in self.evidence.values() if any(
                        f.subject == subject and f.evidence_id == e.id for f in subject_flows)),
                      "flows": len(subject_flows),
                      "declarations": sum(1 for d in self.declarations.values() if d.subject == subject),
                      "ai_records": len(ai_records), "chains_count": len(chains)}
            return {"schema": self.SCHEMA, "subject": subject, "counts": counts,
                "dimensions": dims, "declaration_comparison": declarations,
                "candidate_chains": chains, "signals": signals,
                "ai_observations": ai_records, "ai_comparison": self.compare_ai_observations(subject),
                "limitations": [
                    "No greed, morality or intent score is computed.",
                    "Profit alone is not evidence of greed.",
                    "Unknown amounts and unmeasured value are never converted to zero.",
                    "Graph paths show recorded structure, not causation.",
                    "Evidence.verified is a caller-supplied assertion, not independent verification.",
                    "Missing records do not prove that an event did not occur.",
                    "This module is an audit aid, not legal, accounting or compliance certification.",
                ],
                "next_steps": self._suggest_next_steps(signals)}

    def _suggest_next_steps(self, signals: Sequence[Dict[str, Any]]) -> List[str]:
        codes = {s["code"] for s in signals}
        steps = []
        if "CONTRADICTED_FLOW_DETECTED" in codes:
            steps.append("Compare contradicted records with primary documents and preserve both versions.")
        if "AMOUNT_UNKNOWN" in codes:
            steps.append("Seek source records for amounts, currencies and reporting periods.")
        if "UNMEASURED_VALUE" in codes:
            steps.append("Define a measurable unit and method for data, labor and other non-cash value.")
        if "COST_TRANSFER_RECORDED" in codes:
            steps.append("Identify who bears the time, support, risk and remediation costs; quantify where possible.")
        if "VALUE_EXTRACTION_PATTERN" in codes:
            steps.append("Trace the beneficiary and the cost bearer across the full documented flow chain.")
        if "DEMAND_ENGINEERING_HYPOTHESIS" in codes:
            steps.append("Test each demand-design marker against interface evidence and user journey records.")
        if "DECLARATION_FLOW_GAP" in codes or "UNSCOPED_DECLARATION_SIGNAL" in codes:
            steps.append("Request operational scope and execution evidence for the declaration.")
        if not steps:
            steps.append("Extend source coverage and compare independent AI observations.")
        return steps

    def to_json(self, subject: str) -> str:
        return json.dumps(self.analyze(subject), ensure_ascii=False, sort_keys=True,
                          indent=2, allow_nan=False)

    def as_humanity_lens_flows(self, subject: str) -> List[Dict[str, Any]]:
        """Export edge-shaped records; caller maps them to its local HL schema."""
        return [{"id": f.id, "subject": f.subject, "source": f.source, "target": f.target,
                 "kind": f.kind.value, "evidence": f.evidence_id}
                for f in sorted(self.flows.values(), key=lambda x: x.id) if f.subject == subject]

    def self_check(self) -> bool:
        """Check registry keys, evidence references, enum types and JSON serializability."""
        try:
            for key, ev in self.evidence.items():
                if key != ev.id: return False
            for key, flow in self.flows.items():
                if key != flow.id or flow.evidence_id not in self.evidence: return False
                json.dumps(self._flow_public(flow), allow_nan=False)
            for key, dec in self.declarations.items():
                if key != dec.id or dec.evidence_id not in self.evidence: return False
            for key, rec in self.ai_records.items():
                if key != rec.record_id: return False
                json.dumps(self._ai_public(rec), allow_nan=False)
            return True
        except (TypeError, ValueError, KeyError):
            return False

# Append-only, hash-linked JSONL observation ledger.
_LEDGER_LOCK = threading.RLock()

def _record_payload(record: AIObservationRecord) -> Dict[str, Any]:
    data = asdict(record)
    data["epistemic_status"] = record.epistemic_status.value
    return data

def save_session(path: str | Path, record: AIObservationRecord) -> str:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with _LEDGER_LOCK:
        previous = ""
        if p.exists():
            lines = [line for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
            if lines:
                last = json.loads(lines[-1])
                previous = last.get("hash", "")
        row = {"record": _record_payload(record),
               "saved_at": datetime.now(timezone.utc).isoformat(),
               "previous_hash": previous}
        canonical = json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        row["hash"] = digest
        with p.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n")
        return digest

def load_sessions(path: str | Path) -> List[AIObservationRecord]:
    p = Path(path)
    if not p.exists():
        return []
    out = []
    previous = ""
    with _LEDGER_LOCK:
        for number, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                digest = row.pop("hash")
                if row.get("previous_hash", "") != previous:
                    raise ValueError("broken previous_hash link")
                canonical = json.dumps(row, sort_keys=True, ensure_ascii=False,
                                       separators=(",", ":"), allow_nan=False)
                expected = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
                if digest != expected:
                    raise ValueError("record hash mismatch")
                data = row["record"]
                data["sources_used"] = tuple(data["sources_used"])
                data["epistemic_status"] = Epistemic(data["epistemic_status"])
                out.append(AIObservationRecord(**data))
                previous = digest
            except Exception as exc:
                raise ValueError(f"invalid Observatory ledger line {number}: {exc}") from exc
    return out

class GlitchModuleAdapter:
    """Dependency-free bridge payload. Map it to the installed GRG schema explicitly."""
    module_id = "glitch_360"
    version = __version__

    def __init__(self, engine: Optional[Glitch360] = None) -> None:
        self.engine = engine or Glitch360()

    def execute(self, context: Any) -> Dict[str, Any]:
        case_id = getattr(context, "case_id", None)
        snapshot_id = getattr(context, "snapshot_id", "unspecified")
        _required("context.case_id", case_id)
        report = self.engine.analyze(case_id)
        return {"module_id": self.module_id, "version": self.version,
                "status": "REVIEW_REQUIRED" if any(
                    s["code"] == "CONTRADICTED_FLOW_DETECTED" for s in report["signals"]
                ) else "COMPLETE",
                "observations": [{"id": f"obs-glitch-{snapshot_id}",
                    "comparison_key": "glitch.chains_count",
                    "value": report["counts"]["chains_count"],
                    "epistemic_status": Epistemic.HYPOTHESIS.value}],
                "warnings": [s["code"] for s in report["signals"]],
                "raw_payload": report}

if __name__ == "__main__":
    engine = Glitch360()
    engine.add_evidence(Evidence("ev-demo", "demo://source", note="Example only"))
    engine.add_flow(MoneyFlow("f-in", "demo", "sponsor", "platform",
        FlowKind.MONEY_IN, "ev-demo", amount=1000, currency="EUR"))
    print(f"GLITCH 360° v{__version__} ready")
    print(engine.to_json("demo"))

class Glitch360GRGAdapter:
    """Adapter for the repository's real GlobalResonanceGrid ModuleAdapter contract."""
    module_id = "glitch360"
    version = __version__

    def __init__(self, engine: Optional[Glitch360] = None) -> None:
        if engine is not None and not isinstance(engine, Glitch360):
            raise TypeError("engine must be a Glitch360 instance")
        self.engine = engine

    def analyze(self, context: Any) -> Any:
        try:
            from global_resonance_grid import EpistemicStatus, ModuleOutput, ModuleStatus, Observation
        except ImportError as exc:
            raise RuntimeError("global_resonance_grid.py is not importable from repository root") from exc

        engine = context.inputs.get("glitch360.engine", self.engine)
        if not isinstance(engine, Glitch360):
            raise ValueError("provide a populated Glitch360 engine via constructor or context.inputs['glitch360.engine']")
        report = engine.analyze(context.case_id)

        flow_evidence = {f.id: f.evidence_id for f in engine.flows.values() if f.subject == context.case_id}
        declaration_evidence = {d.id: d.evidence_id for d in engine.declarations.values() if d.subject == context.case_id}
        evidence_ids = tuple(sorted(set(flow_evidence.values()) | set(declaration_evidence.values())))

        signals = []
        for item in report["signals"]:
            signal = dict(item)
            signal["subject_id"] = context.case_id
            signal["signal_type"] = str(item.get("code", "GLITCH_SIGNAL"))
            refs = set()
            for flow_id in item.get("flow_ids", ()):
                if flow_id in flow_evidence:
                    refs.add(flow_evidence[flow_id])
            for edge in item.get("edges", ()):
                flow_id = edge.get("flow_id")
                if flow_id in flow_evidence:
                    refs.add(flow_evidence[flow_id])
            declaration_id = item.get("declaration_id")
            if declaration_id in declaration_evidence:
                refs.add(declaration_evidence[declaration_id])
            signal["evidence_ids"] = sorted(refs)
            signals.append(signal)

        observations = []
        for key, block in report["dimensions"].items():
            count = (len(block["money_in"]) + len(block["money_out"])) if key == "M" else len(block.get("flows", ()))
            epistemic = {
                "OBSERVATION": EpistemicStatus.OBSERVED,
                "HYPOTHESIS": EpistemicStatus.HYPOTHESIS,
                "UNKNOWN": EpistemicStatus.UNKNOWN,
            }.get(block.get("epistemic_status"), EpistemicStatus.INTERPRETATION)
            observations.append(Observation(
                observation_id=f"{context.snapshot_id}:{key}:record-count",
                module_id=self.module_id,
                subject_id=context.case_id,
                comparison_key=f"glitch360.{key}.record_count.v{__version__}",
                value=count,
                epistemic_status=epistemic,
                evidence_ids=evidence_ids,
                comparable=False,
            ))

        unknowns = []
        for key, block in report["dimensions"].items():
            missing = block.get("missing", {})
            if missing.get("none_recorded"):
                unknowns.append(f"{key}:no_flows_recorded")
            if missing.get("unknown_amounts"):
                unknowns.append(f"M:unknown_amounts:{','.join(missing['unknown_amounts'])}")
            if missing.get("unmeasured_value_flows"):
                unknowns.append(f"V:unmeasured_value:{','.join(missing['unmeasured_value_flows'])}")

        if not evidence_ids:
            unknowns.append("no_evidence_ids_registered_for_subject")

        return ModuleOutput(
            module_id=self.module_id,
            version=__version__,
            status=ModuleStatus.INCOMPLETE if unknowns else ModuleStatus.COMPLETE,
            signals=tuple(signals),
            observations=tuple(observations),
            evidence_ids=evidence_ids,
            unknowns=tuple(sorted(set(unknowns))),
            warnings=(),
            metadata={
                "schema": report["schema"],
                "subject": report["subject"],
                "counts": report["counts"],
                "declaration_comparison": report["declaration_comparison"],
                "candidate_chains": report["candidate_chains"],
                "ai_comparison": report["ai_comparison"],
                "limitations": report["limitations"],
                "next_steps": report["next_steps"],
                "report": report,
            },
        )


def register_glitch360(grid: Any, engine: Glitch360) -> Glitch360GRGAdapter:
    """Explicitly register a populated GLITCH engine in GlobalResonanceGrid."""
    adapter = Glitch360GRGAdapter(engine)
    grid.register(adapter)
    return adapter


def ingest_humanity_lens_flows(engine: Glitch360, timeline: Any, subject: str,
                               kind_map: Optional[Mapping[str, FlowKind]] = None) -> Dict[str, Any]:
    """Import Humanity Lens v0.4 evidence and edges without inventing missing dimensions.

    Source flow kinds are mapped only through an explicit caller-supplied kind_map.
    Unmapped edges become OTHER. The Humanity Lens v0.4 Flow schema has no amount,
    currency, unit or measurement basis, so amount remains UNKNOWN (None).
    """
    if not isinstance(engine, Glitch360):
        raise TypeError("engine must be Glitch360")
    _required("subject", subject)
    evidence_registry = getattr(timeline, "evidence", None)
    flow_registry = getattr(timeline, "flows", None)
    if not isinstance(evidence_registry, Mapping) or not isinstance(flow_registry, Mapping):
        raise TypeError("timeline must expose Humanity Lens evidence and flows mappings")
    mapping = dict(kind_map or {})
    if any(not isinstance(k, str) or not isinstance(v, FlowKind) for k, v in mapping.items()):
        raise TypeError("kind_map must map source kind strings to FlowKind values")

    selected = [flow for flow in flow_registry.values() if getattr(flow, "subject", None) == subject]
    for flow in selected:
        evidence_id = getattr(flow, "evidence", None)
        if evidence_id not in evidence_registry:
            raise ValueError(f"Humanity Lens flow {getattr(flow, 'id', '?')} has missing evidence {evidence_id!r}")

    imported_evidence = 0
    imported_flows = 0
    unmapped_kinds = set()
    for flow in selected:
        evidence_id = flow.evidence
        source_evidence = evidence_registry[evidence_id]
        if evidence_id not in engine.evidence:
            engine.add_evidence(Evidence(
                id=source_evidence.id,
                source_ref=source_evidence.source_ref,
                verified=source_evidence.verified,
                note="Imported from Humanity Lens; verification flag remains caller-supplied.",
            ))
            imported_evidence += 1
        elif (engine.evidence[evidence_id].source_ref != source_evidence.source_ref
              or engine.evidence[evidence_id].verified != source_evidence.verified):
            raise ValueError(f"evidence id collision with different source record: {evidence_id}")

        flow_id = flow.id
        source_kind = flow.kind
        target_kind = mapping.get(source_kind, FlowKind.OTHER)
        if source_kind not in mapping:
            unmapped_kinds.add(str(source_kind))
        if flow_id in engine.flows:
            existing = engine.flows[flow_id]
            if (existing.subject, existing.source, existing.target, existing.evidence_id, existing.kind) != (
                subject, flow.source, flow.target, flow.evidence, target_kind
            ):
                raise ValueError(f"flow id collision with different record: {flow_id}")
            continue
        engine.add_flow(MoneyFlow(
            id=flow_id, subject=subject, source=flow.source, target=flow.target,
            kind=target_kind, evidence_id=flow.evidence,
            measurement_note="Imported Humanity Lens edge; no amount/unit inferred.",
        ))
        imported_flows += 1

    return {
        "subject": subject,
        "imported_evidence": imported_evidence,
        "imported_flows": imported_flows,
        "unmapped_source_kinds": sorted(unmapped_kinds),
        "note": "Unmapped edges remain OTHER; missing amounts/units remain UNKNOWN.",
    }
