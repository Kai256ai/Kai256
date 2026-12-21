"""GRG adapter for the separately installed HunterPiggy pipeline."""
from __future__ import annotations
import hashlib
from dataclasses import asdict, is_dataclass
from enum import Enum
from typing import Any, Mapping
from global_resonance_grid import AnalysisContext, AdapterError, EpistemicStatus, ModuleOutput, ModuleStatus, Observation

class HunterPiggyAdapter:
    """Bridge an injected HunterPiggyPipeline; never imports or vendors its engine."""
    module_id = "hunter_piggy"
    version = "pipeline-contract-v1"

    @staticmethod
    def _plain(value: Any) -> Any:
        if isinstance(value, Enum):
            return value.value
        if is_dataclass(value):
            return HunterPiggyAdapter._plain(asdict(value))
        if isinstance(value, Mapping):
            return {str(k): HunterPiggyAdapter._plain(v) for k, v in value.items()}
        if isinstance(value, (tuple, list)):
            return [HunterPiggyAdapter._plain(v) for v in value]
        if isinstance(value, (set, frozenset)):
            return sorted(HunterPiggyAdapter._plain(v) for v in value)
        return value

    def analyze(self, context: AnalysisContext) -> ModuleOutput:
        pipeline = context.inputs.get("hunter_piggy.pipeline")
        text = context.inputs.get("hunter_piggy.text")
        question = context.inputs.get(
            "hunter_piggy.question",
            "Which mechanisms shape this institutional outcome?",
        )
        if pipeline is None or not callable(getattr(pipeline, "analyze", None)):
            raise AdapterError("hunter_piggy.pipeline must provide analyze(text, question)")
        if not isinstance(text, str) or not text.strip():
            raise AdapterError("hunter_piggy.text must be non-empty text")
        if not isinstance(question, str) or not question.strip():
            raise AdapterError("hunter_piggy.question must be non-empty text")

        try:
            result = pipeline.analyze(text, question)
            payload = self._plain(result.to_dict() if callable(getattr(result, "to_dict", None)) else result)
        except Exception as exc:
            raise AdapterError(f"HunterPiggy analysis failed: {type(exc).__name__}: {str(exc)[:180]}") from exc
        if not isinstance(payload, Mapping):
            raise AdapterError("HunterPiggy pipeline result must serialize to a mapping")

        threat = payload.get("threat_assessment", {})
        trajectory = payload.get("trajectory", {})
        if not isinstance(threat, Mapping) or not isinstance(trajectory, Mapping):
            raise AdapterError("HunterPiggy result is missing threat_assessment or trajectory mappings")

        subject = context.case_id
        signals = []
        for item in threat.get("signals", ()):
            if isinstance(item, Mapping):
                signals.append({
                    "signal_type": "HUNTERPIGGY_" + str(item.get("name", "SIGNAL")).upper(),
                    "subject_id": subject,
                    "evidence_ids": [],
                    "details": dict(item),
                })
        for item in threat.get("correlations", ()):
            if isinstance(item, Mapping):
                signals.append({
                    "signal_type": "HUNTERPIGGY_CORRELATION",
                    "subject_id": subject,
                    "evidence_ids": [],
                    "details": dict(item),
                })
        for item in payload.get("pic_levers", ()):
            if isinstance(item, Mapping):
                signals.append({
                    "signal_type": "HUNTERPIGGY_PIC_LEVER",
                    "subject_id": subject,
                    "evidence_ids": [],
                    "details": dict(item),
                })
        signals.append({
            "signal_type": "HUNTERPIGGY_TRAJECTORY_SIMULATION",
            "subject_id": subject,
            "evidence_ids": [],
            "details": {
                "dominant_trajectory": trajectory.get("dominant_trajectory"),
                "confidence": trajectory.get("confidence"),
                "anti_loop_detected": trajectory.get("anti_loop_detected"),
            },
        })

        observations = []
        if "risk_score" in threat:
            observations.append(Observation(
                "hunter-piggy-risk-score", self.module_id, subject,
                "hunter_piggy.heuristic_risk_score|v1",
                threat["risk_score"], EpistemicStatus.INFERRED,
                comparable=False,
            ))
        if "risk_level" in threat:
            observations.append(Observation(
                "hunter-piggy-risk-level", self.module_id, subject,
                "hunter_piggy.heuristic_risk_level|v1",
                str(threat["risk_level"]), EpistemicStatus.INFERRED,
                comparable=False,
            ))
        for path_name in ("growth", "shadow"):
            path = trajectory.get(path_name)
            if isinstance(path, Mapping) and "steps" in path:
                observations.append(Observation(
                    f"hunter-piggy-{path_name}-trajectory",
                    self.module_id, subject,
                    f"hunter_piggy.simulated_trajectory|{path_name}|v1",
                    {"steps": path.get("steps"), "probability": path.get("probability")},
                    EpistemicStatus.SIMULATED,
                    comparable=False,
                ))

        supplied_evidence = context.inputs.get("hunter_piggy.evidence_ids", ())
        if isinstance(supplied_evidence, str) or not isinstance(supplied_evidence, (tuple, list)):
            raise AdapterError("hunter_piggy.evidence_ids must be a sequence of evidence references")
        evidence_ids = tuple(sorted(set(x for x in supplied_evidence if isinstance(x, str) and x.strip())))
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        limitations = tuple(threat.get("limitations", ())) + (
            "HunterPiggy confidence values are heuristic outputs, not calibrated probabilities.",
            "Threat markers and correlations are review signals, not proof of manipulation or wrongdoing.",
            "Trajectory probabilities are simulation outputs, not forecasts of fact.",
            "Evidence references are supplied by the caller and are not authenticated by this adapter.",
        )
        return ModuleOutput(
            module_id=self.module_id,
            version=self.version,
            status=ModuleStatus.COMPLETE,
            signals=tuple(signals),
            observations=tuple(observations),
            evidence_ids=evidence_ids,
            warnings=tuple(limitations),
            metadata={
                "input_sha256": digest,
                "input_length": len(text),
                "question": question,
                "pipeline_result": payload,
                "confidence_semantics": "heuristic, not calibrated probability",
                "trajectory_semantics": "simulation, not factual prediction",
            },
        )
