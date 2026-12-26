"""GRG adapter for the existing AI Glasses / MSMPP v0.4 engine."""
from __future__ import annotations
from typing import Any, Mapping
from global_resonance_grid import AnalysisContext, AdapterError, EpistemicStatus, ModuleOutput, ModuleStatus, Observation as GridObservation

_STATUS = {
    "observed": EpistemicStatus.OBSERVED,
    "documented": EpistemicStatus.DOCUMENTED,
    "reconstructed": EpistemicStatus.RECONSTRUCTED,
    "inferred": EpistemicStatus.INFERRED,
    "hypothesis": EpistemicStatus.HYPOTHESIS,
    "simulated": EpistemicStatus.SIMULATED,
    "unresolved": EpistemicStatus.UNRESOLVED,
}

class AIGlassesAdapter:
    """Bridge a configured AIGlasses engine into GRG.

    Required inputs:
      ai_glasses.engine: AIGlasses instance
      ai_glasses.requests: sequence of {subject_id, statement, cite, ...}
    Optional request keys: human_ref, alternatives, responsibility_note,
    ai_engagement, engagement_note.
    """
    module_id = "ai_glasses"
    version = "0.4.0"

    def analyze(self, context: AnalysisContext) -> ModuleOutput:
        engine = context.inputs.get("ai_glasses.engine")
        requests = context.inputs.get("ai_glasses.requests")
        if engine is None or requests is None:
            raise AdapterError("ai_glasses.engine and ai_glasses.requests are required")
        if not callable(getattr(engine, "interpret", None)) or not callable(getattr(engine, "subject_projections", None)):
            raise AdapterError("ai_glasses.engine must provide interpret() and subject_projections()")

        observations = []
        signals = []
        evidence_ids = set()
        unknowns = []
        summaries = []
        try:
            for index, request in enumerate(tuple(requests)):
                if not isinstance(request, Mapping):
                    raise AdapterError("each AI Glasses request must be a mapping")
                subject = request.get("subject_id")
                statement = request.get("statement")
                cite = request.get("cite")
                if not isinstance(subject, str) or not subject.strip() or not isinstance(statement, str) or not statement.strip():
                    raise AdapterError("each request needs non-empty subject_id and statement")
                if not isinstance(cite, (tuple, list)) or not cite:
                    raise AdapterError("each request needs cited projection ids")
                kwargs = {key: request[key] for key in (
                    "human_ref", "alternatives", "responsibility_note",
                    "ai_engagement", "engagement_note"
                ) if key in request}
                subject_projections = engine.subject_projections(subject)
                projection_evidence = {p.projection_id: p.evidence_id for p in subject_projections}
                interpretation = engine.interpret(subject, statement, cite, **kwargs)
                signal = interpretation.as_signal()
                signals.append({
                    "signal_type": "AI_GLASSSES_INTERPRETATION",
                    "subject_id": subject,
                    "evidence_ids": sorted({projection_evidence[pid] for pid in signal.get("cited", ()) if pid in projection_evidence}),
                    "interpretation": signal,
                })
                summaries.append(signal)
                for projection in subject_projections:
                    evidence_ids.add(projection.evidence_id)
                    status = _STATUS.get(projection.status.value, EpistemicStatus.UNRESOLVED)
                    observations.append(GridObservation(
                        observation_id=f"ai-glasses-{index}-{projection.projection_id}",
                        module_id=self.module_id,
                        subject_id=projection.subject_id,
                        comparison_key="ai_glasses.projection|" + "|".join((
                            projection.claim_key, projection.space.value, projection.scale.value
                        )),
                        value=projection.value,
                        epistemic_status=status,
                        evidence_ids=(projection.evidence_id,),
                        comparable=True,
                    ))
            if not summaries:
                raise AdapterError("ai_glasses.requests must contain at least one request")
        except AdapterError:
            raise
        except Exception as exc:
            raise AdapterError(f"AI Glasses analysis failed: {type(exc).__name__}: {str(exc)[:180]}") from exc

        summary = engine.summary() if callable(getattr(engine, "summary", None)) else {}
        return ModuleOutput(
            module_id=self.module_id,
            version=str(summary.get("version", self.version)),
            status=ModuleStatus.COMPLETE,
            signals=tuple(signals),
            observations=tuple(observations),
            evidence_ids=tuple(sorted(evidence_ids)),
            unknowns=tuple(unknowns),
            metadata={
                "engine_summary": summary,
                "interpretations": summaries,
                "epistemic_note": "AI Glasses interpretations remain HYPOTHESIS; projection statuses are preserved separately.",
            },
        )
