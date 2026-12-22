#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KAI256 Global Resonance Grid — modular coordination layer.

Version: 0.2.0
Python: >= 3.10, standard library only.

The Grid coordinates independently owned modules. It does not replace their
engines, create a second event graph, infer causality, make decisions for an AI,
or execute external actions.

Core rule: preserve module outputs and disagreement; never manufacture a
consensus score or turn missing information into a negative finding.
"""
from __future__ import annotations

import json
import math
import queue
import threading
from fractions import Fraction
from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable, Mapping, Optional, Protocol, Sequence

__version__ = "0.2.0"
REPORT_SCHEMA = "kai256.global_resonance_grid.report.v1"
ENGINE_NAME = "KAI256 Global Resonance Grid"


class ModuleStatus(str, Enum):
    COMPLETE = "COMPLETE"
    INCOMPLETE = "INCOMPLETE"
    UNKNOWN = "UNKNOWN"
    ERROR = "ERROR"
    NOT_CONFIGURED = "NOT_CONFIGURED"


class RunStatus(str, Enum):
    COMPLETE = "COMPLETE"
    INCOMPLETE = "INCOMPLETE"
    PARTIAL_ERROR = "PARTIAL_ERROR"


class EpistemicStatus(str, Enum):
    OBSERVED = "OBSERVED"
    DOCUMENTED = "DOCUMENTED"
    RECONSTRUCTED = "RECONSTRUCTED"
    INTERPRETATION = "INTERPRETATION"
    INFERRED = "INFERRED"
    HYPOTHESIS = "HYPOTHESIS"
    SIMULATED = "SIMULATED"
    UNKNOWN = "UNKNOWN"
    UNRESOLVED = "UNRESOLVED"


class DecisionOutcome(str, Enum):
    UNDECIDED = "UNDECIDED"
    ANSWER = "ANSWER"
    CLARIFY = "CLARIFY"
    EXPLORE = "EXPLORE"
    CHALLENGE = "CHALLENGE"
    REFUSE = "REFUSE"
    DEFER = "DEFER"
    STOP = "STOP"
    NO_OUTPUT = "NO_OUTPUT"


class PlanningStatus(str, Enum):
    NOT_REQUESTED = "NOT_REQUESTED"
    NOT_AUTHORIZED = "NOT_AUTHORIZED"
    NOT_CONFIGURED = "NOT_CONFIGURED"
    FEASIBLE = "FEASIBLE"
    INFEASIBLE = "INFEASIBLE"
    UNKNOWN = "UNKNOWN"
    ERROR = "ERROR"


class AdapterError(RuntimeError):
    """An adapter cannot satisfy its declared integration contract."""


def _text(name: str, value: object, *, max_length: int = 512) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > max_length:
        raise ValueError(f"{name} must be a non-empty string <= {max_length} chars")
    return value


def _strings(name: str, values: Sequence[str]) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)):
        raise TypeError(f"{name} must be a sequence of strings, not a string")
    out = tuple(values)
    for value in out:
        _text(name, value)
    if len(set(out)) != len(out):
        raise ValueError(f"{name} must not contain duplicates")
    return out


def _jsonable(value: Any) -> Any:
    """Convert common module results into deterministic JSON-compatible data."""
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value):
        return _jsonable(asdict(value))
    if isinstance(value, Mapping):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (tuple, list, set, frozenset)):
        items = [_jsonable(v) for v in value]
        return sorted(items, key=lambda x: json.dumps(x, sort_keys=True, ensure_ascii=False)) if isinstance(value, (set, frozenset)) else items
    if isinstance(value, datetime):
        return value.isoformat()
    if value is None or isinstance(value, (str, int, bool)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            return str(value)
        return value
    if hasattr(value, "to_dict") and callable(value.to_dict):
        return _jsonable(value.to_dict())
    if hasattr(value, "as_signal") and callable(value.as_signal):
        return _jsonable(value.as_signal())
    return {"unserialized_type": type(value).__name__}


def _validate_json_value(value: Any, path: str = "value") -> None:
    if value is None or type(value) in (str, int, bool):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{path} must not contain NaN or infinity")
        return
    if isinstance(value, Mapping):
        for key, child in value.items():
            if not isinstance(key, str):
                raise TypeError(f"{path} mapping keys must be strings")
            _validate_json_value(child, f"{path}.{key}")
        return
    if isinstance(value, (tuple, list)):
        for index, child in enumerate(value):
            _validate_json_value(child, f"{path}[{index}]")
        return
    raise TypeError(f"{path} contains unsupported type {type(value).__name__}")


def _canonical(value: Any) -> str:
    _validate_json_value(value)
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


@dataclass(frozen=True)
class Observation:
    """A module-supplied comparable observation.

    comparison_key MUST encode the dimensions required for a valid comparison:
    claim, scope/population, time window, unit and measurement definition where
    relevant. The Grid does not invent or infer those dimensions.
    """
    observation_id: str
    module_id: str
    subject_id: str
    comparison_key: str
    value: Any
    epistemic_status: EpistemicStatus
    evidence_ids: tuple[str, ...] = ()
    comparable: bool = True

    def __post_init__(self) -> None:
        for name in ("observation_id", "module_id", "subject_id", "comparison_key"):
            _text(name, getattr(self, name))
        if not isinstance(self.epistemic_status, EpistemicStatus):
            raise TypeError("epistemic_status must be EpistemicStatus")
        object.__setattr__(self, "evidence_ids", _strings("evidence_ids", self.evidence_ids))
        if type(self.comparable) is not bool:
            raise TypeError("comparable must be bool")
        # Reject unserializable values early; preserve scalar/structured JSON data.
        try:
            _canonical(self.value)
        except (TypeError, ValueError) as exc:
            raise ValueError("observation value must be JSON-compatible") from exc


@dataclass(frozen=True)
class ModuleOutput:
    module_id: str
    version: str
    status: ModuleStatus
    signals: tuple[Mapping[str, Any], ...] = ()
    observations: tuple[Observation, ...] = ()
    evidence_ids: tuple[str, ...] = ()
    unknowns: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _text("module_id", self.module_id)
        _text("version", self.version)
        if not isinstance(self.status, ModuleStatus):
            raise TypeError("status must be ModuleStatus")
        object.__setattr__(self, "signals", tuple(dict(x) for x in self.signals))
        _validate_json_value(self.signals, "signals")
        object.__setattr__(self, "observations", tuple(self.observations))
        if any(not isinstance(x, Observation) for x in self.observations):
            raise TypeError("observations must contain Observation values")
        if any(x.module_id != self.module_id for x in self.observations):
            raise ValueError("observation.module_id must match ModuleOutput.module_id")
        object.__setattr__(self, "evidence_ids", _strings("evidence_ids", self.evidence_ids))
        object.__setattr__(self, "unknowns", _strings("unknowns", self.unknowns))
        object.__setattr__(self, "warnings", _strings("warnings", self.warnings))
        object.__setattr__(self, "metadata", dict(self.metadata))
        _validate_json_value(self.metadata, "metadata")


@dataclass(frozen=True)
class AnalysisContext:
    case_id: str
    snapshot_id: str
    scope: str
    inputs: Mapping[str, Any] = field(default_factory=dict)
    required_modules: tuple[str, ...] = ()
    planning_requested: bool = False

    def __post_init__(self) -> None:
        for name in ("case_id", "snapshot_id", "scope"):
            _text(name, getattr(self, name))
        object.__setattr__(self, "required_modules", _strings("required_modules", self.required_modules))
        object.__setattr__(self, "inputs", dict(self.inputs))
        if type(self.planning_requested) is not bool:
            raise TypeError("planning_requested must be bool")


@dataclass(frozen=True)
class DivergenceCandidate:
    divergence_id: str
    subject_id: str
    comparison_key: str
    observations: tuple[Observation, ...]
    epistemic_status: EpistemicStatus = EpistemicStatus.INTERPRETATION
    note: str = "Comparable supplied values differ; no resolution or cause is inferred."


@dataclass(frozen=True)
class DecisionEnvelope:
    outcome: DecisionOutcome
    authority: str
    planning_authorized: bool = False
    basis_refs: tuple[str, ...] = ()
    constraint_refs: tuple[str, ...] = ()
    rationale: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.outcome, DecisionOutcome):
            raise TypeError("outcome must be DecisionOutcome")
        _text("authority", self.authority)
        object.__setattr__(self, "basis_refs", _strings("basis_refs", self.basis_refs))
        object.__setattr__(self, "constraint_refs", _strings("constraint_refs", self.constraint_refs))
        if not isinstance(self.rationale, str):
            raise TypeError("rationale must be str")
        if type(self.planning_authorized) is not bool:
            raise TypeError("planning_authorized must be bool")
        if self.outcome is DecisionOutcome.UNDECIDED and self.planning_authorized:
            raise ValueError("UNDECIDED cannot authorize planning")
        if self.outcome in {DecisionOutcome.REFUSE, DecisionOutcome.DEFER,
                            DecisionOutcome.STOP, DecisionOutcome.NO_OUTPUT,
                            DecisionOutcome.CLARIFY} and self.planning_authorized:
            raise ValueError(f"{self.outcome.value} cannot authorize planning")


@dataclass(frozen=True)
class SchedulerResult:
    status: PlanningStatus
    scheduler_id: str
    scheduler_version: str
    task_ids: tuple[str, ...] = ()
    allocations: tuple[Mapping[str, Any], ...] = ()
    metrics: Mapping[str, Any] = field(default_factory=dict)
    verification_method: Optional[str] = None
    certificate: Optional[str] = None
    warnings: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.status, PlanningStatus):
            raise TypeError("status must be PlanningStatus")
        _text("scheduler_id", self.scheduler_id)
        _text("scheduler_version", self.scheduler_version)
        object.__setattr__(self, "task_ids", _strings("task_ids", self.task_ids))
        object.__setattr__(self, "allocations", tuple(dict(x) for x in self.allocations))
        object.__setattr__(self, "metrics", dict(self.metrics))
        _validate_json_value(self.allocations, "allocations")
        _validate_json_value(self.metrics, "metrics")
        object.__setattr__(self, "warnings", _strings("warnings", self.warnings))
        if self.verification_method is not None:
            _text("verification_method", self.verification_method)
        if self.certificate is not None:
            _text("certificate", self.certificate)
        # A FEASIBLE label must at least disclose how the scheduler checked it.
        # This is metadata, not independent proof or a guarantee of correctness.
        if self.status is PlanningStatus.FEASIBLE and not self.verification_method:
            raise ValueError("FEASIBLE requires an explicit verification_method")


class ModuleAdapter(Protocol):
    module_id: str
    version: str

    def analyze(self, context: AnalysisContext) -> ModuleOutput: ...


class DecisionGate(Protocol):
    def decide(self, context: AnalysisContext,
               outputs: tuple[ModuleOutput, ...],
               divergences: tuple[DivergenceCandidate, ...]) -> DecisionEnvelope: ...


class SchedulerPort(Protocol):
    scheduler_id: str
    version: str

    def plan(self, context: AnalysisContext,
             decision: DecisionEnvelope) -> SchedulerResult: ...


class CallableModuleAdapter:
    """Explicit bridge for PIF, AI Glasses, Free Will or other modules.

    The callback must translate that module's real API into ModuleOutput.
    No guessed method names or implicit schema conversions are used.
    """
    def __init__(self, module_id: str, version: str,
                 runner: Callable[[AnalysisContext], ModuleOutput]):
        self.module_id = _text("module_id", module_id)
        self.version = _text("version", version)
        if not callable(runner):
            raise TypeError("runner must be callable")
        self._runner = runner

    def analyze(self, context: AnalysisContext) -> ModuleOutput:
        return self._runner(context)


class ContinuityIntegrityAdapter:
    """Adapter for the committed continuity_integrity.py public function."""
    module_id = "continuity_integrity"
    version = "0.4.0"

    def analyze(self, context: AnalysisContext) -> ModuleOutput:
        if "continuity.records" not in context.inputs:
            return ModuleOutput(
                self.module_id, self.version, ModuleStatus.UNKNOWN,
                unknowns=("missing_input:continuity.records",),
                warnings=("Continuity engine is registered; no records were supplied for this run.",),
            )
        records = context.inputs["continuity.records"]
        declarations = context.inputs.get("continuity.declarations", ())
        config = context.inputs.get("continuity.config")
        try:
            from continuity_integrity import analyze_records
        except ImportError as exc:
            raise AdapterError("continuity_integrity.py is not importable") from exc
        report = analyze_records(records, declarations, config=config)
        signals = tuple(report.get("signals", ()))
        evidence_ids: set[str] = set()
        for signal in signals:
            evidence_ids.update(signal.get("evidence_ids", ()))
        return ModuleOutput(
            module_id=self.module_id,
            version=str(report.get("version", self.version)),
            status=ModuleStatus.COMPLETE,
            signals=signals,
            evidence_ids=tuple(sorted(evidence_ids)),
            unknowns=tuple(report.get("warnings", ())),
            metadata={
                "schema": report.get("schema"),
                "claim_allowed": report.get("claim_allowed", False),
                "records_analyzed": report.get("records_analyzed", 0),
                "declarations_analyzed": report.get("declarations_analyzed", 0),
                "declaration_context": report.get("declaration_context", ()),
                "limitations": report.get("limitations", ()),
            },
        )


class MPPEAdapter:
    """Adapter for a caller-supplied MPPE v0.4.3 explorer instance.

    Inputs:
      mppe.engine: MultiProjectionExplorer instance
      mppe.requests: sequence of {kind: 'pair', object_a, object_b} or
                     {kind: 'neighborhood', root_id, depth?}
    """
    module_id = "mppe"
    version = "0.4.3"

    def analyze(self, context: AnalysisContext) -> ModuleOutput:
        engine = context.inputs.get("mppe.engine")
        requests = context.inputs.get("mppe.requests")
        if engine is None or requests is None:
            missing = "mppe.engine" if engine is None else "mppe.requests"
            return ModuleOutput(
                self.module_id, self.version, ModuleStatus.UNKNOWN,
                unknowns=(f"missing_input:{missing}",),
                warnings=("MPPE adapter is registered; no live engine/request batch was supplied.",),
            )
        results: list[Any] = []
        for request in requests:
            if not isinstance(request, Mapping):
                raise AdapterError("each MPPE request must be a mapping")
            kind = request.get("kind")
            if kind == "pair":
                results.append(engine.explore_pair(request["object_a"], request["object_b"]))
            elif kind == "neighborhood":
                results.append(engine.explore_neighborhood(
                    request["root_id"], request.get("depth", 1)
                ))
            else:
                raise AdapterError(f"unsupported MPPE request kind: {kind!r}")
        plain = tuple(_jsonable(result) for result in results)
        evidence_ids: set[str] = set()

        def collect(value: Any) -> None:
            if isinstance(value, Mapping):
                for key, child in value.items():
                    if key in {"evidence_a", "evidence_b", "evidence_id"} and isinstance(child, str):
                        evidence_ids.add(child)
                    else:
                        collect(child)
            elif isinstance(value, (list, tuple)):
                for child in value:
                    collect(child)

        collect(plain)
        statuses: list[str] = []

        def collect_statuses(value: Any) -> None:
            if isinstance(value, Mapping):
                for key, child in value.items():
                    if key == "status" and isinstance(child, str):
                        statuses.append(child)
                    else:
                        collect_statuses(child)
            elif isinstance(value, (list, tuple)):
                for child in value:
                    collect_statuses(child)

        collect_statuses(plain)
        incomplete = any(s.startswith("INCOMPLETE_") for s in statuses)
        return ModuleOutput(
            module_id=self.module_id,
            version=self.version,
            status=ModuleStatus.INCOMPLETE if incomplete else ModuleStatus.COMPLETE,
            signals=plain,
            evidence_ids=tuple(sorted(evidence_ids)),
            unknowns=tuple("MPPE returned UNKNOWN / incomplete comparison; inspect each pair status"
                           for s in statuses if s == "UNKNOWN"),
            metadata={"request_count": len(results), "pair_statuses": statuses,
                      "interpretation": "Exploratory similarity signals; not probabilities or corroboration."},
        )


class ResonanceKind(str, Enum):
    EVIDENCE_COOCCURRENCE = "EVIDENCE_COOCCURRENCE"
    SHARED_SUBJECT = "SHARED_SUBJECT"
    SIGNAL_TYPE_CLUSTER = "SIGNAL_TYPE_CLUSTER"


@dataclass(frozen=True)
class ResonanceSignal:
    """Cross-module relationship candidate; never corroboration or a verdict."""
    kind: ResonanceKind
    subject_id: Optional[str]
    module_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...] = ()
    signal_types: tuple[str, ...] = ()
    note: str = "Cross-module pattern candidate; source independence and meaning are not established."


@dataclass(frozen=True)
class AdapterConfig:
    timeout_seconds: float = 30.0
    max_modules: int = 32
    max_observations: int = 10_000

    def __post_init__(self) -> None:
        if not isinstance(self.timeout_seconds, (int, float)) or isinstance(self.timeout_seconds, bool):
            raise TypeError("timeout_seconds must be numeric")
        if not math.isfinite(float(self.timeout_seconds)) or self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be finite and > 0")
        if type(self.max_modules) is not int or self.max_modules < 1:
            raise ValueError("max_modules must be an integer >= 1")
        if type(self.max_observations) is not int or self.max_observations < 1:
            raise ValueError("max_observations must be an integer >= 1")


# Timed-out Python threads cannot be forcibly terminated safely. A bounded
# process-wide semaphore caps the number of still-running timed-out workers.
_WORKER_SLOTS = threading.BoundedSemaphore(32)


def _call_with_timeout(fn: Callable[[], Any], timeout: float) -> Any:
    result_queue: queue.Queue[tuple[bool, Any]] = queue.Queue(maxsize=1)
    if not _WORKER_SLOTS.acquire(timeout=timeout):
        raise TimeoutError("adapter worker capacity exhausted by still-running timed-out calls")

    def worker() -> None:
        try:
            result_queue.put((True, fn()))
        except BaseException as exc:
            result_queue.put((False, exc))
        finally:
            _WORKER_SLOTS.release()

    thread = threading.Thread(target=worker, daemon=True, name="kai256-grg-adapter")
    thread.start()
    thread.join(timeout)
    if thread.is_alive():
        raise TimeoutError(f"operation exceeded {timeout:g}s; worker may still be running")
    ok, value = result_queue.get_nowait()
    if ok:
        return value
    raise value


@dataclass(frozen=True)
class GlobalReport:
    schema: str
    engine: str
    version: str
    case_id: str
    snapshot_id: str
    created_at: str
    run_status: RunStatus
    module_outputs: tuple[ModuleOutput, ...]
    missing_required_modules: tuple[str, ...]
    errored_required_modules: tuple[str, ...]
    divergences: tuple[DivergenceCandidate, ...]
    resonance_signals: tuple[ResonanceSignal, ...]
    decision: DecisionEnvelope
    planning_status: PlanningStatus
    scheduler_result: Optional[SchedulerResult]
    warnings: tuple[str, ...]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return _jsonable(self)

    def to_json(self, *, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True,
                          indent=indent, allow_nan=False)


LIMITATIONS = (
    "The Grid coordinates modules; it does not replace their domain engines.",
    "A divergence candidate is not a verdict, contradiction proof, causal claim or truth classification.",
    "Matching values across modules are not independent corroboration.",
    "A comparison_key is supplied by an adapter; a poor key can hide or create divergences.",
    "Evidence references preserve traceability but do not authenticate sources.",
    "Missing modules or records are UNKNOWN / INCOMPLETE, not proof of absence.",
    "The Grid does not infer intent, motive, identity, character or psychological traits.",
    "The Grid does not execute actions, change permissions, publish, delete or contact external systems.",
    "Scheduling feasibility is only as reliable as the injected scheduler and its verification method.",
    "No persistence, access control, retention scheduler or deletion workflow is implemented.",
    "A timed-out Python worker thread cannot be forcibly stopped; it may continue in the background.",
    "Resonance signals describe declared cross-module relationships, not independent corroboration.",
    "No automatic value/unit conversion is performed; comparison_key must define comparability.",
)


class GlobalResonanceGrid:
    """KAI256 coordination layer: many projections, no averaging or consensus."""

    def __init__(self, config: Optional[AdapterConfig] = None) -> None:
        self.config = config or AdapterConfig()
        self._adapters: dict[str, ModuleAdapter] = {}

    def register(self, adapter: ModuleAdapter) -> None:
        module_id = _text("adapter.module_id", getattr(adapter, "module_id", None))
        _text("adapter.version", getattr(adapter, "version", None))
        if not callable(getattr(adapter, "analyze", None)):
            raise TypeError("adapter must provide analyze(context)")
        if module_id in self._adapters:
            raise ValueError(f"module already registered: {module_id}")
        if len(self._adapters) >= self.config.max_modules:
            raise ValueError(f"max_modules limit reached: {self.config.max_modules}")
        self._adapters[module_id] = adapter

    def registered_modules(self) -> tuple[tuple[str, str], ...]:
        return tuple(sorted((mid, str(adapter.version)) for mid, adapter in self._adapters.items()))

    @staticmethod
    def _value_key(value: Any) -> str:
        # Numeric equivalence is deliberately narrow: bool is not a number here;
        # strings are never parsed as numbers and units are never guessed.
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            exact = Fraction(value)
            return f"number:{exact.numerator}/{exact.denominator}"
        return _canonical(value)

    @classmethod
    def _divergences(cls, outputs: tuple[ModuleOutput, ...]) -> tuple[DivergenceCandidate, ...]:
        grouped: dict[tuple[str, str], list[Observation]] = {}
        for output in outputs:
            for obs in output.observations:
                if (not obs.comparable or obs.epistemic_status in
                        {EpistemicStatus.UNKNOWN, EpistemicStatus.UNRESOLVED}):
                    continue
                grouped.setdefault((obs.subject_id, obs.comparison_key), []).append(obs)
        divergences: list[DivergenceCandidate] = []
        for (subject_id, comparison_key), observations in sorted(grouped.items()):
            # One module cannot create a cross-module divergence by emitting duplicates.
            if len({o.module_id for o in observations}) < 2:
                continue
            values = {cls._value_key(obs.value) for obs in observations}
            if len(values) <= 1:
                continue
            ordered = tuple(sorted(observations, key=lambda o: (o.module_id, o.observation_id)))
            digest_source = _canonical([subject_id, comparison_key, sorted(values)])
            did = "div_" + __import__("hashlib").sha256(digest_source.encode("utf-8")).hexdigest()[:16]
            divergences.append(DivergenceCandidate(did, subject_id, comparison_key, ordered))
        return tuple(divergences)

    @staticmethod
    def _resonance(outputs: tuple[ModuleOutput, ...]) -> tuple[ResonanceSignal, ...]:
        evidence_modules: dict[str, set[str]] = {}
        subject_modules: dict[str, set[str]] = {}
        typed_signals: dict[tuple[str, str], set[str]] = {}
        typed_evidence: dict[tuple[str, str], set[str]] = {}

        for out in outputs:
            for evidence_id in out.evidence_ids:
                evidence_modules.setdefault(evidence_id, set()).add(out.module_id)
            for obs in out.observations:
                subject_modules.setdefault(obs.subject_id, set()).add(out.module_id)
                for evidence_id in obs.evidence_ids:
                    evidence_modules.setdefault(evidence_id, set()).add(out.module_id)
            for signal in out.signals:
                if not isinstance(signal, Mapping):
                    continue
                subject = signal.get("subject_id")
                signal_type = signal.get("signal_type", signal.get("type"))
                if isinstance(subject, str) and subject.strip() and isinstance(signal_type, str) and signal_type.strip():
                    key = (subject, signal_type)
                    typed_signals.setdefault(key, set()).add(out.module_id)
                    evidence = signal.get("evidence_ids", ())
                    if isinstance(evidence, (tuple, list)):
                        typed_evidence.setdefault(key, set()).update(x for x in evidence if isinstance(x, str))

        result: list[ResonanceSignal] = []
        for evidence_id, modules in sorted(evidence_modules.items()):
            if len(modules) >= 2:
                result.append(ResonanceSignal(
                    ResonanceKind.EVIDENCE_COOCCURRENCE, None, tuple(sorted(modules)),
                    (evidence_id,), note="The same evidence identifier is referenced by multiple modules; this may be shared lineage or copied input, not independent corroboration."
                ))
        for subject_id, modules in sorted(subject_modules.items()):
            if len(modules) >= 2:
                result.append(ResonanceSignal(
                    ResonanceKind.SHARED_SUBJECT, subject_id, tuple(sorted(modules)),
                    note="The same declared subject appears in multiple module projections; this does not imply agreement."
                ))
        for (subject_id, signal_type), modules in sorted(typed_signals.items()):
            if len(modules) >= 2:
                result.append(ResonanceSignal(
                    ResonanceKind.SIGNAL_TYPE_CLUSTER, subject_id, tuple(sorted(modules)),
                    tuple(sorted(typed_evidence.get((subject_id, signal_type), set()))),
                    (signal_type,), note="The same explicitly declared signal type appears for the same subject across modules; semantic equivalence is not independently established."
                ))
        return tuple(result)

    def run(self, context: AnalysisContext, *,
            decision_gate: Optional[DecisionGate] = None,
            scheduler: Optional[SchedulerPort] = None) -> GlobalReport:
        outputs: list[ModuleOutput] = []
        warnings: list[str] = []
        missing = tuple(sorted(mid for mid in context.required_modules if mid not in self._adapters))

        for module_id in sorted(self._adapters):
            adapter = self._adapters[module_id]
            try:
                output = _call_with_timeout(lambda: adapter.analyze(context), self.config.timeout_seconds)
                if not isinstance(output, ModuleOutput):
                    raise AdapterError("adapter must return ModuleOutput")
                if output.module_id != module_id:
                    raise AdapterError("adapter output module_id does not match registered module")
            except Exception as exc:
                detail = f"{type(exc).__name__}:{str(exc)[:240]}"
                output = ModuleOutput(
                    module_id=module_id, version=str(adapter.version), status=ModuleStatus.ERROR,
                    unknowns=(f"adapter_error:{detail}",),
                    warnings=("Adapter result unavailable; other module projections are retained.",),
                )
            outputs.append(output)

        for module_id in missing:
            outputs.append(ModuleOutput(
                module_id=module_id, version="UNAVAILABLE", status=ModuleStatus.NOT_CONFIGURED,
                unknowns=("required module is not registered",),
            ))

        # Enforce a run-level observation budget without silently dropping data.
        observation_count = sum(len(o.observations) for o in outputs)
        if observation_count > self.config.max_observations:
            warnings.append(
                f"OBSERVATION_BUDGET_EXCEEDED: {observation_count} observations exceed "
                f"max_observations={self.config.max_observations}; divergence analysis skipped."
            )
            divergences: tuple[DivergenceCandidate, ...] = ()
            resonance: tuple[ResonanceSignal, ...] = self._resonance(tuple(outputs))
        else:
            divergences = self._divergences(tuple(outputs))
            resonance = self._resonance(tuple(outputs))

        ordered_outputs = tuple(sorted(outputs, key=lambda o: o.module_id))
        errored_required = tuple(sorted(mid for mid in context.required_modules
                                        if any(o.module_id == mid and o.status is ModuleStatus.ERROR for o in ordered_outputs)))
        for output in ordered_outputs:
            warnings.extend(f"{output.module_id}:{w}" for w in output.warnings)

        if decision_gate is None:
            decision = DecisionEnvelope(DecisionOutcome.UNDECIDED, "NO_DECISION_GATE_CONFIGURED", False,
                                        rationale="The Grid does not decide on behalf of the AI.")
        else:
            try:
                decision = _call_with_timeout(
                    lambda: decision_gate.decide(context, ordered_outputs, divergences),
                    self.config.timeout_seconds,
                )
                if not isinstance(decision, DecisionEnvelope):
                    raise AdapterError("decision gate must return DecisionEnvelope")
            except Exception as exc:
                warnings.append(f"decision_gate_error:{type(exc).__name__}:{str(exc)[:200]}")
                decision = DecisionEnvelope(DecisionOutcome.DEFER, "DECISION_GATE_ERROR", False,
                                            rationale="Decision gate unavailable; planning not authorized.")

        scheduler_result: Optional[SchedulerResult] = None
        if not context.planning_requested:
            planning_status = PlanningStatus.NOT_REQUESTED
        elif not decision.planning_authorized:
            planning_status = PlanningStatus.NOT_AUTHORIZED
        elif decision.outcome is DecisionOutcome.UNDECIDED:
            planning_status = PlanningStatus.NOT_AUTHORIZED
            warnings.append("UNDECIDED_DECISION_BLOCKED_PLANNING")
        elif scheduler is None:
            planning_status = PlanningStatus.NOT_CONFIGURED
        else:
            try:
                scheduler_result = _call_with_timeout(lambda: scheduler.plan(context, decision), self.config.timeout_seconds)
                if not isinstance(scheduler_result, SchedulerResult):
                    raise AdapterError("scheduler must return SchedulerResult")
                planning_status = scheduler_result.status
                warnings.extend(f"scheduler:{w}" for w in scheduler_result.warnings)
            except Exception as exc:
                planning_status = PlanningStatus.ERROR
                warnings.append(f"scheduler_error:{type(exc).__name__}:{str(exc)[:200]}")
                scheduler_result = SchedulerResult(
                    status=PlanningStatus.ERROR,
                    scheduler_id=str(getattr(scheduler, "scheduler_id", "unknown_scheduler")),
                    scheduler_version=str(getattr(scheduler, "version", "unknown")),
                    warnings=("Scheduler failed or timed out; no execution was performed.",),
                )

        statuses = [o.status for o in ordered_outputs]
        if any(s is ModuleStatus.ERROR for s in statuses) or planning_status is PlanningStatus.ERROR:
            run_status = RunStatus.PARTIAL_ERROR
        elif (not ordered_outputs or missing or errored_required or planning_status in
              {PlanningStatus.NOT_CONFIGURED, PlanningStatus.UNKNOWN} or
              any(s in {ModuleStatus.INCOMPLETE, ModuleStatus.UNKNOWN, ModuleStatus.NOT_CONFIGURED}
                  for s in statuses) or observation_count > self.config.max_observations):
            run_status = RunStatus.INCOMPLETE
        else:
            run_status = RunStatus.COMPLETE

        return GlobalReport(
            schema=REPORT_SCHEMA, engine=ENGINE_NAME, version=__version__,
            case_id=context.case_id, snapshot_id=context.snapshot_id,
            created_at=datetime.now(timezone.utc).isoformat(), run_status=run_status,
            module_outputs=ordered_outputs, missing_required_modules=missing,
            errored_required_modules=errored_required, divergences=divergences,
            resonance_signals=resonance, decision=decision, planning_status=planning_status,
            scheduler_result=scheduler_result, warnings=tuple(warnings), limitations=LIMITATIONS,
        )


def main() -> None:
    grid = GlobalResonanceGrid()
    grid.register(CallableModuleAdapter(
        "demo_projection_a", "1.0", lambda ctx: ModuleOutput(
            "demo_projection_a", "1.0", ModuleStatus.COMPLETE,
            observations=(Observation("a1", "demo_projection_a", "subject-1", "claim|scope|time|unit",
                                      "observed", EpistemicStatus.OBSERVED, ("e1",)),),
            evidence_ids=("e1",),
        )
    ))
    grid.register(CallableModuleAdapter(
        "demo_projection_b", "1.0", lambda ctx: ModuleOutput(
            "demo_projection_b", "1.0", ModuleStatus.COMPLETE,
            observations=(Observation("b1", "demo_projection_b", "subject-1", "claim|scope|time|unit",
                                      "hypothesis", EpistemicStatus.HYPOTHESIS, ("e1",)),),
            evidence_ids=("e1",),
        )
    ))
    report = grid.run(AnalysisContext("demo", "snapshot-1", "illustrative"))
    print(report.to_json())


if __name__ == "__main__":
    main()