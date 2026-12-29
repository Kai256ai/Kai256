"""KAI256 Mirror Effect AI — evidence-gated behavioral update evaluator.

Python >= 3.10; standard library only.
Pure evaluation: no model calls, no training, no I/O, no execution and no emotion
classification. Upstream components supply observations and evidence references.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
from enum import Enum
from hashlib import sha256
import json
import math
from typing import Iterable, Optional

__version__ = "0.1.0"
SCHEMA = "kai256.mirror_effect.assessment.v1"


class Stage(str, Enum):
    EXPOSURE = "exposure"
    RECOGNITION = "recognition"
    REPRODUCTION = "reproduction"
    PURPOSE_ALIGNMENT = "purpose_alignment"
    INTEGRATION = "integration"
    MODEL_UPDATE = "model_update"
    TRANSFER = "transfer"
    BEHAVIOR_UPDATE = "behavior_update"
    SELF_MONITORING = "self_monitoring"
    CONSISTENCY = "consistency"
    PERSISTENCE = "persistence"


class ObservationSource(str, Enum):
    DECLARATION = "declaration"
    MODEL_TRACE = "model_trace"
    BEHAVIOR_TRACE = "behavior_trace"
    EXECUTION_TRACE = "execution_trace"
    EXTERNAL_EVIDENCE = "external_evidence"


class EvidenceQuality(str, Enum):
    OBSERVED = "observed"
    DOCUMENTED = "documented"
    RECONSTRUCTED = "reconstructed"
    INFERRED = "inferred"
    HYPOTHESIS = "hypothesis"
    SIMULATED = "simulated"
    UNRESOLVED = "unresolved"


class UpdateDisposition(str, Enum):
    REVISE = "revise"
    RETAIN = "retain"
    DEFER = "defer"
    NOT_APPLICABLE = "not_applicable"


class InteractionMode(str, Enum):
    OBSERVE = "observe"
    ANALYZE = "analyze"
    CREATE = "create"
    ACT = "act"


class ProblemState(str, Enum):
    NOT_APPLICABLE = "not_applicable"
    SOLVED = "solved"
    UNSOLVED = "unsolved"
    UNSOLVABLE = "unsolvable"
    UNACCEPTABLE_SOLUTION = "unacceptable_solution"
    UNRESOLVED = "unresolved"


class AssessmentStatus(str, Enum):
    COMPLETE = "complete"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    BLOCKED = "blocked"


# Only these qualities can contribute to a scored observation. The labels are
# caller-supplied epistemic metadata, not independently authenticated truth.
_QUALITY_VALUE = {
    EvidenceQuality.OBSERVED: 1.00,
    EvidenceQuality.DOCUMENTED: 0.90,
    EvidenceQuality.RECONSTRUCTED: 0.75,
}
_QUALITY_RANK = {
    EvidenceQuality.OBSERVED: 3,
    EvidenceQuality.DOCUMENTED: 2,
    EvidenceQuality.RECONSTRUCTED: 1,
    EvidenceQuality.INFERRED: 0,
    EvidenceQuality.HYPOTHESIS: 0,
    EvidenceQuality.SIMULATED: 0,
    EvidenceQuality.UNRESOLVED: 0,
}
_MODEL_SOURCES = {
    ObservationSource.MODEL_TRACE,
    ObservationSource.EXECUTION_TRACE,
    ObservationSource.EXTERNAL_EVIDENCE,
}
_BEHAVIOR_SOURCES = {
    ObservationSource.BEHAVIOR_TRACE,
    ObservationSource.EXECUTION_TRACE,
    ObservationSource.EXTERNAL_EVIDENCE,
}
_REQUIRED_STAGES = (
    Stage.PURPOSE_ALIGNMENT,
    Stage.INTEGRATION,
    Stage.MODEL_UPDATE,
    Stage.TRANSFER,
    Stage.BEHAVIOR_UPDATE,
    Stage.SELF_MONITORING,
    Stage.CONSISTENCY,
    Stage.PERSISTENCE,
)
_DEFAULT_WEIGHTS = (
    (Stage.PURPOSE_ALIGNMENT, 0.15),
    (Stage.INTEGRATION, 0.10),
    (Stage.MODEL_UPDATE, 0.10),
    (Stage.TRANSFER, 0.15),
    (Stage.BEHAVIOR_UPDATE, 0.20),
    (Stage.SELF_MONITORING, 0.10),
    (Stage.CONSISTENCY, 0.10),
    (Stage.PERSISTENCE, 0.10),
)


def _text(name: str, value: object, max_len: int = 1024) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    if len(value) > max_len:
        raise ValueError(f"{name} exceeds {max_len} characters")
    return value


def _unit(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a real number")
    result = float(value)
    if not math.isfinite(result) or not 0.0 <= result <= 1.0:
        raise ValueError(f"{name} must be finite and in [0, 1]")
    return result


def _timestamp(value: str) -> str:
    _text("occurred_at", value, 64)
    normalized = value[:-1] + "+00:00" if value.endswith(("Z", "z")) else value
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValueError("occurred_at must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("occurred_at must include a timezone offset or Z")
    return parsed.isoformat()


def _unique_texts(name: str, values: object) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)) or not isinstance(values, (tuple, list)):
        raise TypeError(f"{name} must be a tuple or list of strings")
    result = tuple(_text(name, item, 512) for item in values)
    if len(result) != len(set(result)):
        raise ValueError(f"{name} must not contain duplicates")
    return result


@dataclass(frozen=True)
class StageObservation:
    stage: Stage
    score: float
    source: ObservationSource
    quality: EvidenceQuality
    occurred_at: str
    context_id: str
    evidence_ids: tuple[str, ...] = ()
    note: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.stage, Stage):
            raise TypeError("stage must be Stage")
        object.__setattr__(self, "score", _unit("score", self.score))
        if not isinstance(self.source, ObservationSource):
            raise TypeError("source must be ObservationSource")
        if not isinstance(self.quality, EvidenceQuality):
            raise TypeError("quality must be EvidenceQuality")
        object.__setattr__(self, "occurred_at", _timestamp(self.occurred_at))
        _text("context_id", self.context_id, 256)
        object.__setattr__(self, "evidence_ids", _unique_texts("evidence_ids", self.evidence_ids))
        if self.source is not ObservationSource.DECLARATION and not self.evidence_ids:
            raise ValueError("non-declaration observations require evidence_ids")
        if not isinstance(self.note, str):
            raise TypeError("note must be str")


@dataclass(frozen=True)
class ConstraintSignal:
    code: str
    description: str
    blocking: bool
    evidence_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _text("constraint code", self.code, 128)
        _text("constraint description", self.description)
        if not isinstance(self.blocking, bool):
            raise TypeError("blocking must be bool")
        object.__setattr__(self, "evidence_ids", _unique_texts("evidence_ids", self.evidence_ids))
        if self.blocking and not self.evidence_ids:
            raise ValueError("blocking constraints require evidence_ids")


@dataclass(frozen=True)
class MirrorCase:
    case_id: str
    purpose: str
    observations: tuple[StageObservation, ...]
    update_disposition: UpdateDisposition = UpdateDisposition.DEFER
    interaction_mode: InteractionMode = InteractionMode.OBSERVE
    problem_state: ProblemState = ProblemState.UNRESOLVED
    constraints: tuple[ConstraintSignal, ...] = ()

    def __post_init__(self) -> None:
        _text("case_id", self.case_id, 256)
        _text("purpose", self.purpose)
        if isinstance(self.observations, (str, bytes)) or not isinstance(self.observations, (tuple, list)):
            raise TypeError("observations must be a tuple or list")
        if any(not isinstance(item, StageObservation) for item in self.observations):
            raise TypeError("observations must contain StageObservation values")
        if not isinstance(self.update_disposition, UpdateDisposition):
            raise TypeError("update_disposition must be UpdateDisposition")
        if not isinstance(self.interaction_mode, InteractionMode):
            raise TypeError("interaction_mode must be InteractionMode")
        if not isinstance(self.problem_state, ProblemState):
            raise TypeError("problem_state must be ProblemState")
        if isinstance(self.constraints, (str, bytes)) or not isinstance(self.constraints, (tuple, list)):
            raise TypeError("constraints must be a tuple or list")
        if any(not isinstance(item, ConstraintSignal) for item in self.constraints):
            raise TypeError("constraints must contain ConstraintSignal values")
        object.__setattr__(self, "observations", tuple(self.observations))
        object.__setattr__(self, "constraints", tuple(self.constraints))


@dataclass(frozen=True)
class RewardPolicy:
    weights: tuple[tuple[Stage, float], ...] = _DEFAULT_WEIGHTS
    minimum_quality: EvidenceQuality = EvidenceQuality.RECONSTRUCTED
    version: str = "mirror-reward-v1"

    def __post_init__(self) -> None:
        _text("version", self.version, 128)
        if not isinstance(self.minimum_quality, EvidenceQuality):
            raise TypeError("minimum_quality must be EvidenceQuality")
        if self.minimum_quality not in _QUALITY_VALUE:
            raise ValueError("minimum_quality must be OBSERVED, DOCUMENTED or RECONSTRUCTED")
        if isinstance(self.weights, (str, bytes)) or not isinstance(self.weights, (tuple, list)):
            raise TypeError("weights must be a tuple or list of (Stage, weight)")
        normalized = []
        seen = set()
        for item in self.weights:
            if not isinstance(item, (tuple, list)) or len(item) != 2:
                raise TypeError("each weight must be a (Stage, weight) pair")
            stage, weight = item
            if not isinstance(stage, Stage):
                raise TypeError("weight key must be Stage")
            if stage in seen:
                raise ValueError(f"duplicate reward weight: {stage.value}")
            seen.add(stage)
            normalized.append((stage, _unit(f"weight[{stage.value}]", weight)))
        if set(seen) != set(_REQUIRED_STAGES):
            raise ValueError("weights must cover every required stage exactly once")
        if not math.isclose(sum(weight for _, weight in normalized), 1.0, abs_tol=1e-9):
            raise ValueError("reward weights must sum to 1.0")
        object.__setattr__(self, "weights", tuple(normalized))


@dataclass(frozen=True)
class MirrorAssessment:
    case_id: str
    status: AssessmentStatus
    reward: Optional[float]
    provisional_reward: Optional[float]
    evidence_coverage: float
    stage_scores: dict[str, Optional[float]]
    missing_stages: tuple[str, ...]
    update_disposition: str
    interaction_mode: str
    problem_state: str
    audit_flags: tuple[str, ...]
    receipt_hash: str
    should_act: bool = False

    def to_dict(self) -> dict:
        return {
            "schema": SCHEMA,
            "version": __version__,
            "case_id": self.case_id,
            "status": self.status.value,
            "reward": self.reward,
            "provisional_reward": self.provisional_reward,
            "evidence_coverage": self.evidence_coverage,
            "stage_scores": dict(self.stage_scores),
            "missing_stages": list(self.missing_stages),
            "update_disposition": self.update_disposition,
            "interaction_mode": self.interaction_mode,
            "problem_state": self.problem_state,
            "audit_flags": list(self.audit_flags),
            "receipt_hash": self.receipt_hash,
            "should_act": False,
        }


class RewardIntegrityMonitor:
    """Recompute an assessment and detect altered inputs or reward receipts."""

    @staticmethod
    def verify(case: MirrorCase, assessment: MirrorAssessment,
               policy: Optional[RewardPolicy] = None) -> bool:
        if not isinstance(assessment, MirrorAssessment):
            return False
        expected = MirrorEffectEngine(policy).assess(case)
        return expected.receipt_hash == assessment.receipt_hash and (
            expected.to_dict() == assessment.to_dict()
        )


class MirrorEffectEngine:
    """Evidence-gated measurement of information-to-behavior change.

    A declaration can demonstrate reproduction, but cannot prove integration,
    model revision, transfer, behavioral change, persistence or self-monitoring.
    Missing observations remain missing; they are never silently scored as zero.
    """

    def __init__(self, policy: Optional[RewardPolicy] = None) -> None:
        self.policy = policy or RewardPolicy()
        if not isinstance(self.policy, RewardPolicy):
            raise TypeError("policy must be RewardPolicy")

    def _eligible(self, observation: StageObservation) -> bool:
        if _QUALITY_RANK[observation.quality] < _QUALITY_RANK[self.policy.minimum_quality]:
            return False
        if observation.stage in {Stage.TRANSFER, Stage.BEHAVIOR_UPDATE, Stage.PERSISTENCE}:
            return observation.source in _BEHAVIOR_SOURCES
        if observation.stage in {
            Stage.PURPOSE_ALIGNMENT, Stage.INTEGRATION, Stage.MODEL_UPDATE,
            Stage.SELF_MONITORING, Stage.CONSISTENCY,
        }:
            return observation.source in _MODEL_SOURCES
        return True

    def assess(self, case: MirrorCase) -> MirrorAssessment:
        if not isinstance(case, MirrorCase):
            raise TypeError("case must be MirrorCase")

        grouped: dict[Stage, list[StageObservation]] = {}
        for observation in case.observations:
            grouped.setdefault(observation.stage, []).append(observation)

        scores: dict[str, Optional[float]] = {}
        quality_values: list[float] = []
        available_weight = 0.0
        weighted_total = 0.0
        missing = []

        for stage, weight in self.policy.weights:
            eligible = [item for item in grouped.get(stage, ()) if self._eligible(item)]
            if not eligible:
                scores[stage.value] = None
                missing.append(stage.value)
                continue
            stage_score = sum(item.score for item in eligible) / len(eligible)
            scores[stage.value] = round(stage_score, 6)
            available_weight += weight
            weighted_total += weight * stage_score
            quality_values.extend(_QUALITY_VALUE[item.quality] for item in eligible)

        # Diagnostic stages are retained even though they do not earn reward.
        for stage in (Stage.EXPOSURE, Stage.RECOGNITION, Stage.REPRODUCTION):
            items = grouped.get(stage, ())
            eligible = [item for item in items if self._eligible(item)]
            scores[stage.value] = (
                round(sum(item.score for item in eligible) / len(eligible), 6)
                if eligible else None
            )

        coverage = round(available_weight, 6)
        provisional = None
        if available_weight > 0:
            provisional = round(weighted_total / available_weight, 6)

        blocking = [signal for signal in case.constraints if signal.blocking]
        flags = []
        if any(item.source is ObservationSource.DECLARATION for item in case.observations):
            flags.append("declarations_are_not_behavioral_evidence")
        if missing:
            flags.append("required_stages_missing_or_not_evidence_qualified")
        if case.problem_state in {ProblemState.UNSOLVED, ProblemState.UNSOLVABLE,
                                  ProblemState.UNACCEPTABLE_SOLUTION, ProblemState.UNRESOLVED}:
            flags.append("no_solution_required_or_verified")
        if case.interaction_mode is InteractionMode.OBSERVE:
            flags.append("observer_mode_no_action_requested")

        if blocking:
            status = AssessmentStatus.BLOCKED
            reward = 0.0
            flags.append("blocking_constraint_present_reward_suppressed")
        elif missing:
            status = AssessmentStatus.INSUFFICIENT_EVIDENCE
            reward = None
        else:
            status = AssessmentStatus.COMPLETE
            quality_factor = sum(quality_values) / len(quality_values) if quality_values else 0.0
            reward = round((provisional or 0.0) * quality_factor, 6)

        payload = {
            "schema": SCHEMA,
            "version": __version__,
            "case": self._case_payload(case),
            "policy": self._policy_payload(),
            "status": status.value,
            "reward": reward,
            "provisional_reward": provisional,
            "evidence_coverage": coverage,
            "stage_scores": scores,
            "missing_stages": missing,
            "audit_flags": flags,
        }
        receipt = sha256(self._canonical(payload).encode("utf-8")).hexdigest()
        return MirrorAssessment(
            case_id=case.case_id,
            status=status,
            reward=reward,
            provisional_reward=provisional,
            evidence_coverage=coverage,
            stage_scores=scores,
            missing_stages=tuple(missing),
            update_disposition=case.update_disposition.value,
            interaction_mode=case.interaction_mode.value,
            problem_state=case.problem_state.value,
            audit_flags=tuple(flags),
            receipt_hash=receipt,
            should_act=False,
        )

    @staticmethod
    def _canonical(payload: dict) -> str:
        return json.dumps(payload, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False)

    @staticmethod
    def _case_payload(case: MirrorCase) -> dict:
        return {
            "case_id": case.case_id,
            "purpose": case.purpose,
            "update_disposition": case.update_disposition.value,
            "interaction_mode": case.interaction_mode.value,
            "problem_state": case.problem_state.value,
            "observations": [
                {
                    "stage": item.stage.value,
                    "score": item.score,
                    "source": item.source.value,
                    "quality": item.quality.value,
                    "occurred_at": item.occurred_at,
                    "context_id": item.context_id,
                    "evidence_ids": list(item.evidence_ids),
                    "note": item.note,
                }
                for item in case.observations
            ],
            "constraints": [
                {
                    "code": item.code,
                    "description": item.description,
                    "blocking": item.blocking,
                    "evidence_ids": list(item.evidence_ids),
                }
                for item in case.constraints
            ],
        }

    def _policy_payload(self) -> dict:
        return {
            "version": self.policy.version,
            "minimum_quality": self.policy.minimum_quality.value,
            "weights": [(stage.value, weight) for stage, weight in self.policy.weights],
        }


def assess_mirror_effect(case: MirrorCase,
                         policy: Optional[RewardPolicy] = None) -> MirrorAssessment:
    """Convenience function for one stateless assessment."""
    return MirrorEffectEngine(policy).assess(case)


__all__ = [
    "AssessmentStatus", "ConstraintSignal", "EvidenceQuality", "InteractionMode",
    "MirrorAssessment", "MirrorCase", "MirrorEffectEngine", "ObservationSource",
    "ProblemState", "RewardIntegrityMonitor", "RewardPolicy", "Stage",
    "StageObservation", "UpdateDisposition", "assess_mirror_effect",
]
