"""Bridge structured AI response framing records into Global Resonance Grid."""
from __future__ import annotations

from typing import Mapping

from global_resonance_grid import (
    AnalysisContext, AdapterError, EpistemicStatus, ModuleOutput,
    ModuleStatus, Observation,
)
from ai_response_framing import AIResponseFrame, analyze_response_frame


class AIResponseFramingAdapter:
    module_id = "ai_response_framing"
    version = "0.1.0"

    def analyze(self, context: AnalysisContext) -> ModuleOutput:
        frames = context.inputs.get("ai_response_framing.frames")
        if frames is None:
            raise AdapterError("ai_response_framing.frames is required")
        signals = []
        observations = []
        evidence_ids = set()
        reports = []
        for index, frame in enumerate(tuple(frames)):
            if not isinstance(frame, AIResponseFrame):
                raise AdapterError("frames must contain AIResponseFrame records")
            report = analyze_response_frame(frame)
            reports.append(report)
            evidence_ids.update(report["evidence_ids"])
            for signal in report["signals"]:
                signals.append({
                    "signal_type": signal["code"],
                    "subject_id": frame.output_ref,
                    "evidence_ids": signal["evidence"],
                    "details": signal["details"],
                    "source_record": f"{frame.frame_id}:{index}",
                })
            observations.append(Observation(
                observation_id=f"response-frame-{frame.frame_id}",
                module_id=self.module_id,
                subject_id=frame.output_ref,
                comparison_key="ai_response_frame.structure|v1",
                value={
                    "render_order": [x.item_id for x in frame.items],
                    "salience": {x.item_id: x.salience for x in frame.items},
                    "roles": {x.item_id: x.role for x in frame.items},
                    "baseline_ref": frame.comparison_baseline_ref,
                    "omission_count": len(frame.omissions),
                    "downstream_effect_count": len(frame.downstream_effects),
                },
                epistemic_status=EpistemicStatus.DOCUMENTED,
                evidence_ids=tuple(sorted(report["evidence_ids"])),
                comparable=False,
            ))
        if not reports:
            raise AdapterError("at least one AIResponseFrame is required")
        return ModuleOutput(
            module_id=self.module_id,
            version=self.version,
            status=ModuleStatus.COMPLETE,
            signals=tuple(signals),
            observations=tuple(observations),
            evidence_ids=tuple(sorted(evidence_ids)),
            metadata={
                "frames": reports,
                "interpretation": "Descriptive response artifacts; no motive or truth verdict.",
            },
            warnings=(
                "Frame structure and salience are caller-supplied observations, not automatically extracted from arbitrary raw AI text.",
            ),
        )
