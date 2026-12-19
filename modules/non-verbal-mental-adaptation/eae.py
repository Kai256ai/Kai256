"""Non-Verbal Mental Adaptation Engine (NVMAE) / EAE v0.3.0.

A model-independent, standard-library research core for tracking observable
adaptation across changing environments. "Non-verbal" means structured,
non-linguistic observations may be recorded; it does NOT mean the engine can
read minds or infer subjective mental states.

The engine separates observations, hypotheses, operational classifications,
and causal claims. It never certifies consciousness, intention, emotion, or
mental health.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import hashlib
import json
import math
from typing import Any, Mapping, Optional, Sequence


SCHEMA_VERSION = "nvmae/0.3"


class EpistemicStatus(str, Enum):
    OBSERVATION = "observation"
    CORRELATION = "correlation"
    HYPOTHESIS = "hypothesis"
    TESTED = "tested"
    UNKNOWN = "unknown"


class AdaptationStatus(str, Enum):
    CANDIDATE = "candidate"
    PENDING = "pending"
    PERSISTENT = "persistent"
    TRANSIENT = "transient"
    REVERSED = "reversed"
    INSUFFICIENT_DATA = "insufficient_data"


class TransferStatus(str, Enum):
    NOT_TESTED = "not_tested"
    TRANSFERRED = "transferred"
    NOT_TRANSFERRED = "not_transferred"
    INSUFFICIENT_DATA = "insufficient_data"


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _finite(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be numeric")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def _bool(value: Any, name: str) -> bool:
    if type(value) is not bool:
        raise TypeError(f"{name} must be bool")
    return value


def _freeze_numeric_map(values: Mapping[str, float], name: str) -> tuple[tuple[str, float], ...]:
    if not isinstance(values, Mapping):
        raise TypeError(f"{name} must be a mapping")
    rows = []
    seen = set()
    for key, value in values.items():
        key = _text(key, f"{name} key")
        if key in seen:
            raise ValueError(f"duplicate {name} key: {key}")
        seen.add(key)
        rows.append((key, _finite(value, f"{name}[{key}]")))
    return tuple(sorted(rows))


def _freeze_text_map(values: Mapping[str, str], name: str) -> tuple[tuple[str, str], ...]:
    if not isinstance(values, Mapping):
        raise TypeError(f"{name} must be a mapping")
    rows = []
    for key, value in values.items():
        rows.append((_text(key, f"{name} key"), _text(value, f"{name}[{key}]")))
    return tuple(sorted(rows))


def _map(rows: tuple[tuple[str, Any], ...]) -> dict[str, Any]:
    return {key: value for key, value in rows}


def _jsonable(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if hasattr(value, "__dataclass_fields__"):
        return {k: _jsonable(v) for k, v in value.__dict__.items()}
    if isinstance(value, tuple):
        return [_jsonable(v) for v in value]
    if isinstance(value, list):
        return [_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in sorted(value.items(), key=lambda x: str(x[0]))}
    if value is None or isinstance(value, (str, int, float, bool)):
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("non-finite value cannot be serialized")
        return value
    raise TypeError(f"unsupported JSON value: {type(value).__name__}")


def canonical_json(value: Any) -> str:
    return json.dumps(_jsonable(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def fingerprint(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class EnvironmentSnapshot:
    environment_id: str
    version: str
    factors: tuple[tuple[str, float], ...]
    observer_present: bool = False
    observation_intensity: float = 0.0
    reward_pressure: float = 0.0
    resource_pressure: float = 0.0
    captured_at: float = 0.0
    metadata: tuple[tuple[str, str], ...] = ()

    @classmethod
    def create(cls, environment_id: str, version: str, factors: Mapping[str, float],
               observer_present: bool = False, observation_intensity: float = 0.0,
               reward_pressure: float = 0.0, resource_pressure: float = 0.0,
               captured_at: float = 0.0, metadata: Optional[Mapping[str, str]] = None):
        return cls(
            _text(environment_id, "environment_id"), _text(version, "version"),
            _freeze_numeric_map(factors, "factors"), _bool(observer_present, "observer_present"),
            _finite(observation_intensity, "observation_intensity"),
            _finite(reward_pressure, "reward_pressure"), _finite(resource_pressure, "resource_pressure"),
            _finite(captured_at, "captured_at"),
            _freeze_text_map(metadata or {}, "metadata"),
        )

    @property
    def fingerprint(self) -> str:
        return fingerprint(self)

    @property
    def conditions_fingerprint(self) -> str:
        """Fingerprint of recorded conditions excluding observer exposure."""
        return fingerprint({
            "environment_id": self.environment_id,
            "version": self.version,
            "factors": self.factors,
            "reward_pressure": self.reward_pressure,
            "resource_pressure": self.resource_pressure,
        })


@dataclass(frozen=True)
class AgentState:
    agent_id: str
    version: str
    traits: tuple[tuple[str, float], ...]
    observed_at: float

    @classmethod
    def create(cls, agent_id: str, version: str, traits: Mapping[str, float], observed_at: float):
        return cls(_text(agent_id, "agent_id"), _text(version, "version"),
                   _freeze_numeric_map(traits, "traits"), _finite(observed_at, "observed_at"))


@dataclass(frozen=True)
class SignalObservation:
    observation_id: str
    agent_id: str
    environment_fingerprint: str
    channel: str
    features: tuple[tuple[str, float], ...]
    epistemic_status: EpistemicStatus
    evidence_refs: tuple[str, ...]
    observed_at: float
    notes: str = ""

    @classmethod
    def create(cls, observation_id: str, agent_id: str, environment_fingerprint: str,
               channel: str, features: Mapping[str, float], epistemic_status: EpistemicStatus,
               evidence_refs: Sequence[str], observed_at: float, notes: str = ""):
        if not isinstance(epistemic_status, EpistemicStatus):
            raise TypeError("epistemic_status must be EpistemicStatus")
        refs = tuple(_text(x, "evidence_ref") for x in evidence_refs)
        if epistemic_status == EpistemicStatus.TESTED and not refs:
            raise ValueError("TESTED observations require evidence references")
        return cls(_text(observation_id, "observation_id"), _text(agent_id, "agent_id"),
                   _text(environment_fingerprint, "environment_fingerprint"),
                   _text(channel, "channel"), _freeze_numeric_map(features, "features"),
                   epistemic_status, refs, _finite(observed_at, "observed_at"), str(notes))


@dataclass(frozen=True)
class ActionRecord:
    action_id: str
    agent_id: str
    environment: EnvironmentSnapshot
    action_type: str
    observed_outcome: Optional[float]
    occurred_at: float
    parameters: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class AdaptationRecord:
    adaptation_id: str
    agent_id: str
    source_environment_fingerprint: str
    before_traits: tuple[tuple[str, float], ...]
    after_traits: tuple[tuple[str, float], ...]
    signature: tuple[tuple[str, int], ...]
    minimum_persistence_s: float
    proposed_at: float
    status: AdaptationStatus = AdaptationStatus.PENDING
    persistence_evidence: tuple[str, ...] = ()
    transfer_status: TransferStatus = TransferStatus.NOT_TESTED
    transfer_environment_fingerprint: Optional[str] = None
    transfer_evidence: tuple[str, ...] = ()


@dataclass(frozen=True)
class Hypothesis:
    hypothesis_id: str
    statement: str
    supporting_refs: tuple[str, ...] = ()
    contradicting_refs: tuple[str, ...] = ()
    status: EpistemicStatus = EpistemicStatus.HYPOTHESIS


@dataclass(frozen=True)
class GoalFunctionVersion:
    goal_id: str
    version: str
    description: str
    definition_ref: str
    frozen: bool = True


class GoalFunctionRegistry:
    """Version ledger only; it does not execute or enforce a runtime reward function."""
    def __init__(self):
        self._versions: dict[tuple[str, str], GoalFunctionVersion] = {}
        self._active: dict[str, str] = {}
        self._history: list[dict[str, str]] = []

    def register(self, goal: GoalFunctionVersion) -> None:
        if not isinstance(goal, GoalFunctionVersion):
            raise TypeError("GoalFunctionVersion required")
        key = (_text(goal.goal_id, "goal_id"), _text(goal.version, "version"))
        _text(goal.description, "description")
        _text(goal.definition_ref, "definition_ref")
        if type(goal.frozen) is not bool:
            raise TypeError("frozen must be bool")
        if key in self._versions:
            raise ValueError("goal version already registered")
        self._versions[key] = goal

    def activate(self, goal_id: str, version: str, expected_active: Optional[str] = None) -> None:
        goal_id, version = _text(goal_id, "goal_id"), _text(version, "version")
        if (goal_id, version) not in self._versions:
            raise KeyError("goal version not registered")
        if not self._versions[(goal_id, version)].frozen:
            raise ValueError("only frozen goal versions can be activated")
        current = self._active.get(goal_id)
        if current != expected_active:
            raise ValueError("active goal changed; optimistic concurrency check failed")
        self._active[goal_id] = version
        self._history.append({"goal_id": goal_id, "from": current or "", "to": version})

    def active_version(self, goal_id: str) -> Optional[str]:
        return self._active.get(goal_id)

    @property
    def history(self) -> tuple[dict[str, str], ...]:
        return tuple(dict(x) for x in self._history)


class EAEEngine:
    """Append-only in-memory research engine; persistence adapters are external."""
    def __init__(self, protocol_version: str = SCHEMA_VERSION):
        self.protocol_version = _text(protocol_version, "protocol_version")
        self.environments: dict[str, EnvironmentSnapshot] = {}
        self.agents: dict[str, AgentState] = {}
        self.observations: dict[str, SignalObservation] = {}
        self.actions: dict[str, ActionRecord] = {}
        self.adaptations: dict[str, AdaptationRecord] = {}
        self.hypotheses: dict[str, Hypothesis] = {}
        self._events: list[dict[str, Any]] = []
        self._event_ids: set[str] = set()
        self.goals = GoalFunctionRegistry()

    @property
    def events(self) -> tuple[dict[str, Any], ...]:
        """Read-only snapshots; callers cannot mutate the internal event ledger."""
        return tuple(json.loads(canonical_json(event)) for event in self._events)

    def _event(self, event_id: str, event_type: str, payload: Any) -> None:
        event_id = _text(event_id, "event_id")
        if event_id in self._event_ids:
            raise ValueError("duplicate event id")
        self._event_ids.add(event_id)
        self._events.append({"sequence": len(self._events) + 1, "event_id": event_id,
                             "event_type": event_type, "protocol_version": self.protocol_version,
                             "payload": _jsonable(payload)})

    def record_environment(self, environment: EnvironmentSnapshot) -> None:
        if not isinstance(environment, EnvironmentSnapshot):
            raise TypeError("EnvironmentSnapshot required")
        key = environment.fingerprint
        if key in self.environments:
            raise ValueError("duplicate environment snapshot")
        self.environments[key] = environment
        self._event("env:" + key, "environment_snapshot", environment)

    def record_agent_state(self, state: AgentState) -> None:
        if not isinstance(state, AgentState):
            raise TypeError("AgentState required")
        self._event("agent:" + state.agent_id + ":" + state.version, "agent_state", state)
        self.agents[state.agent_id] = state

    def record_observation(self, observation: SignalObservation) -> None:
        if not isinstance(observation, SignalObservation):
            raise TypeError("SignalObservation required")
        if observation.observation_id in self.observations:
            raise ValueError("duplicate observation id")
        if observation.environment_fingerprint not in self.environments:
            raise KeyError("unknown environment fingerprint")
        if observation.agent_id not in self.agents:
            raise KeyError("unknown agent id")
        self.observations[observation.observation_id] = observation
        self._event("obs:" + observation.observation_id, "signal_observation", observation)

    def record_action(self, action_id: str, agent_id: str, environment_fingerprint: str,
                      action_type: str, occurred_at: float,
                      observed_outcome: Optional[float] = None,
                      parameters: Optional[Mapping[str, str]] = None) -> ActionRecord:
        action_id = _text(action_id, "action_id")
        if action_id in self.actions:
            raise ValueError("duplicate action id")
        if agent_id not in self.agents:
            raise KeyError("agent baseline/state not registered")
        if environment_fingerprint not in self.environments:
            raise KeyError("unknown environment fingerprint")
        outcome = None if observed_outcome is None else _finite(observed_outcome, "observed_outcome")
        record = ActionRecord(action_id, agent_id, self.environments[environment_fingerprint],
                              _text(action_type, "action_type"), outcome,
                              _finite(occurred_at, "occurred_at"),
                              _freeze_text_map(parameters or {}, "parameters"))
        self.actions[action_id] = record
        self._event("action:" + action_id, "action", record)
        return record

    @staticmethod
    def _adaptation_signature(before: Mapping[str, float], after: Mapping[str, float],
                              epsilon: float = 1e-9) -> tuple[tuple[str, int], ...]:
        keys = sorted(set(before) | set(after))
        result = []
        for key in keys:
            delta = after.get(key, 0.0) - before.get(key, 0.0)
            if abs(delta) > epsilon:
                result.append((key, 1 if delta > 0 else -1))
        return tuple(result)

    def propose_adaptation(self, adaptation_id: str, agent_id: str,
                           source_environment_fingerprint: str,
                           before_traits: Mapping[str, float], after_traits: Mapping[str, float],
                           proposed_at: float, minimum_persistence_s: float = 0.0) -> AdaptationRecord:
        adaptation_id = _text(adaptation_id, "adaptation_id")
        if adaptation_id in self.adaptations:
            raise ValueError("duplicate adaptation id")
        if agent_id not in self.agents:
            raise KeyError("unknown agent")
        if source_environment_fingerprint not in self.environments:
            raise KeyError("unknown source environment")
        before = _freeze_numeric_map(before_traits, "before_traits")
        after = _freeze_numeric_map(after_traits, "after_traits")
        signature = self._adaptation_signature(_map(before), _map(after))
        if not signature:
            raise ValueError("no measurable trait delta")
        window = _finite(minimum_persistence_s, "minimum_persistence_s")
        if window < 0:
            raise ValueError("minimum_persistence_s cannot be negative")
        record = AdaptationRecord(adaptation_id, agent_id, source_environment_fingerprint,
                                  before, after, signature, window,
                                  _finite(proposed_at, "proposed_at"))
        self.adaptations[adaptation_id] = record
        self._event("adapt:" + adaptation_id, "adaptation_candidate", record)
        return record

    def record_persistence_followup(self, adaptation_id: str,
                                   observed_traits: Mapping[str, float], elapsed_s: float,
                                   stimulus_removed: bool, evidence_refs: Sequence[str],
                                   observed_at: float) -> AdaptationRecord:
        old = self.adaptations[adaptation_id]
        if old.status != AdaptationStatus.PENDING:
            raise ValueError("persistence can only be evaluated once from PENDING")
        elapsed = _finite(elapsed_s, "elapsed_s")
        if elapsed < 0:
            raise ValueError("elapsed_s cannot be negative")
        _bool(stimulus_removed, "stimulus_removed")
        refs = tuple(_text(x, "evidence_ref") for x in evidence_refs)
        current = _freeze_numeric_map(observed_traits, "observed_traits")
        followup_time = _finite(observed_at, "observed_at")
        if followup_time < old.proposed_at or not math.isclose(
            followup_time - old.proposed_at, elapsed, rel_tol=1e-6, abs_tol=1e-6
        ):
            raise ValueError("elapsed_s must match observed_at - proposed_at")
        if not stimulus_removed or elapsed < old.minimum_persistence_s or not refs:
            status = AdaptationStatus.INSUFFICIENT_DATA
        else:
            before, now = _map(old.before_traits), _map(current)
            required = {key for key, _ in old.signature}
            if not required.issubset(now):
                status = AdaptationStatus.INSUFFICIENT_DATA
            else:
                signs = dict(self._adaptation_signature(before, now))
                expected = dict(old.signature)
                if all(signs.get(key) == direction for key, direction in expected.items()):
                    status = AdaptationStatus.PERSISTENT
                elif not signs or all(
                    signs.get(key) == -direction for key, direction in expected.items()
                ):
                    status = AdaptationStatus.REVERSED
                else:
                    status = AdaptationStatus.TRANSIENT
        updated = AdaptationRecord(**{**old.__dict__, "status": status,
                                      "persistence_evidence": refs})
        self.adaptations[adaptation_id] = updated
        self._event("followup:" + adaptation_id, "persistence_followup",
                    {"adaptation_id": adaptation_id, "status": status.value,
                     "elapsed_s": elapsed, "stimulus_removed": stimulus_removed,
                     "evidence_refs": refs, "observed_at": followup_time})
        return updated

    def record_transfer_test(self, adaptation_id: str, target_environment_fingerprint: str,
                             observed_traits: Mapping[str, float],
                             evidence_refs: Sequence[str]) -> AdaptationRecord:
        old = self.adaptations[adaptation_id]
        if target_environment_fingerprint not in self.environments:
            raise KeyError("unknown target environment")
        if target_environment_fingerprint == old.source_environment_fingerprint:
            raise ValueError("transfer test requires a different environment")
        if old.transfer_status != TransferStatus.NOT_TESTED:
            raise ValueError("transfer test already recorded")
        refs = tuple(_text(x, "evidence_ref") for x in evidence_refs)
        if not refs:
            status = TransferStatus.INSUFFICIENT_DATA
        else:
            observed = _map(_freeze_numeric_map(observed_traits, "observed_traits"))
            required = {key for key, _ in old.signature}
            if not required.issubset(observed):
                status = TransferStatus.INSUFFICIENT_DATA
            else:
                signature = dict(self._adaptation_signature(_map(old.before_traits), observed))
                matched = sum(signature.get(k) == direction for k, direction in old.signature)
                status = (TransferStatus.TRANSFERRED if matched == len(old.signature)
                          else TransferStatus.NOT_TRANSFERRED)
        updated = AdaptationRecord(**{**old.__dict__,
            "transfer_status": status,
            "transfer_environment_fingerprint": target_environment_fingerprint,
            "transfer_evidence": refs})
        self.adaptations[adaptation_id] = updated
        self._event("transfer:" + adaptation_id, "transfer_test",
                    {"adaptation_id": adaptation_id, "target_environment": target_environment_fingerprint,
                     "status": status.value, "evidence_refs": refs})
        return updated

    def add_hypothesis(self, hypothesis: Hypothesis) -> None:
        if not isinstance(hypothesis, Hypothesis):
            raise TypeError("Hypothesis required")
        if hypothesis.hypothesis_id in self.hypotheses:
            raise ValueError("duplicate hypothesis id")
        if not hypothesis.statement.strip():
            raise ValueError("hypothesis statement required")
        if hypothesis.status == EpistemicStatus.TESTED and not (
            hypothesis.supporting_refs or hypothesis.contradicting_refs
        ):
            raise ValueError("TESTED hypothesis requires evidence references")
        self.hypotheses[hypothesis.hypothesis_id] = hypothesis
        self._event("hyp:" + hypothesis.hypothesis_id, "hypothesis", hypothesis)

    def compare_observer_effect(self, action_ids: Sequence[str]) -> dict[str, Any]:
        """Descriptive matched-snapshot comparison; not a causal estimate."""
        rows = [self.actions[x] for x in action_ids]
        groups: dict[tuple[bool, str], list[float]] = {}
        for row in rows:
            if row.observed_outcome is None:
                continue
            key = (row.environment.conditions_fingerprint, row.environment.observer_present,
                   row.environment.observation_intensity)
            groups.setdefault(key, []).append(row.observed_outcome)
        summary = [{"conditions_fingerprint": k[0], "observer_present": k[1],
                    "observation_intensity": k[2],
                    "n": len(v), "mean_outcome": sum(v) / len(v)}
                   for k, v in sorted(groups.items(), key=lambda x: (x[0][0], x[0][1], x[0][2]))]
        return {"groups": summary, "causal_status": "not_established",
                "limitations": ["Matched snapshots are descriptive, not randomized trials.",
                                "Different fingerprints may encode multiple simultaneous differences.",
                                "Repeated trials and confounder controls are required for causal claims."]}

    def reproducibility_record(self, run_id: str, seed: Optional[int] = None,
                               protocol_ref: str = "local") -> dict[str, Any]:
        record = {"schema": SCHEMA_VERSION, "run_id": _text(run_id, "run_id"),
                  "seed": seed, "protocol_ref": _text(protocol_ref, "protocol_ref"),
                  "event_count": len(self._events),
                  "event_chain_head": fingerprint(self._events[-1]) if self._events else None,
                  "environment_fingerprints": sorted(self.environments)}
        return record

    def export_json(self) -> str:
        return json.dumps({"schema": SCHEMA_VERSION, "protocol_version": self.protocol_version,
                           "events": self._events,
                           "adaptations": self.adaptations,
                           "hypotheses": self.hypotheses,
                           "goal_history": self.goals.history},
                          ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False,
                          default=lambda x: _jsonable(x))


__all__ = [
    "SCHEMA_VERSION", "EpistemicStatus", "AdaptationStatus", "TransferStatus",
    "EnvironmentSnapshot", "AgentState", "SignalObservation", "ActionRecord",
    "AdaptationRecord", "Hypothesis", "GoalFunctionVersion", "GoalFunctionRegistry",
    "EAEEngine", "canonical_json", "fingerprint",
]
