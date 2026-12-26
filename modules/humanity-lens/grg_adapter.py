"""GRG adapter for the existing Humanity Lens v0.4 core."""
from __future__ import annotations
from dataclasses import asdict, is_dataclass
from enum import Enum
from typing import Any, Mapping
from global_resonance_grid import AnalysisContext, AdapterError, EpistemicStatus, ModuleOutput, ModuleStatus, Observation as GridObservation

class HumanityLensAdapter:
    """Bridge HumanityTimeline into GRG without reinterpreting its verdicts."""
    module_id = "humanity_lens"
    version = "0.4.0"

    @staticmethod
    def _plain(value: Any) -> Any:
        if isinstance(value, Enum):
            return value.value
        if is_dataclass(value):
            return HumanityLensAdapter._plain(asdict(value))
        if isinstance(value, Mapping):
            return {str(k): HumanityLensAdapter._plain(v) for k, v in value.items()}
        if isinstance(value, (tuple, list)):
            return [HumanityLensAdapter._plain(v) for v in value]
        if isinstance(value, (set, frozenset)):
            return sorted(HumanityLensAdapter._plain(v) for v in value)
        return value

    def analyze(self, context: AnalysisContext) -> ModuleOutput:
        timeline = context.inputs.get("humanity.timeline")
        claims = context.inputs.get("humanity.claims")
        subject = context.inputs.get("humanity.subject", context.case_id)
        if timeline is None or claims is None:
            raise AdapterError("humanity.timeline and humanity.claims are required")
        if not callable(getattr(timeline, "analyze", None)):
            raise AdapterError("humanity.timeline must provide analyze(subject, claims)")
        if not isinstance(subject, str) or not subject.strip():
            raise AdapterError("humanity.subject must be a non-empty string")
        try:
            report = timeline.analyze(subject, tuple(claims))
        except Exception as exc:
            raise AdapterError(f"Humanity Lens analysis failed: {type(exc).__name__}: {str(exc)[:180]}") from exc

        evidence_ids = set()
        for row in report.get("claims", ()):
            evidence_ids.update(x for x in row.get("evidence", ()) if isinstance(x, str))
        for signal in report.get("signals", ()):
            evidence_ids.update(x for x in signal.get("evidence", ()) if isinstance(x, str))
        for edge in report.get("graph", {}).get("edges", ()):
            ref = edge.get("evidence")
            if isinstance(ref, str):
                evidence_ids.add(ref)

        signals = tuple({
            "signal_type": str(item.get("code", "HUMANITY_SIGNAL")),
            "subject_id": subject,
            "evidence_ids": sorted(x for x in item.get("evidence", ()) if isinstance(x, str)),
            "details": self._plain(item.get("details", {})),
            "source_record": f"humanity-signal-{index}",
        } for index, item in enumerate(report.get("signals", ())))

        observations = []
        for index, row in enumerate(report.get("claims", ())):
            verdict = row.get("verdict", "INSUFFICIENT_VISIBILITY")
            epistemic = EpistemicStatus.UNKNOWN if verdict == "INSUFFICIENT_VISIBILITY" else EpistemicStatus.INTERPRETATION
            claim_key = "|".join(str(row.get(k, "")) for k in ("claim", "scope", "participant", "perspective"))
            refs = tuple(sorted(x for x in row.get("evidence", ()) if isinstance(x, str)))
            observations.append(GridObservation(
                observation_id=f"humanity-claim-{index}",
                module_id=self.module_id,
                subject_id=subject,
                comparison_key=f"humanity.claim.verdict|{claim_key}",
                value=str(verdict),
                epistemic_status=epistemic,
                evidence_ids=refs,
                comparable=bool(claim_key.strip("|")),
            ))

        return ModuleOutput(
            module_id=self.module_id,
            version=str(report.get("schema", self.version)),
            status=ModuleStatus.COMPLETE,
            signals=signals,
            observations=tuple(observations),
            evidence_ids=tuple(sorted(evidence_ids)),
            unknowns=tuple(
                f"claim:{row.get('claim', 'unknown')}:insufficient_visibility"
                for row in report.get("claims", ())
                if row.get("verdict") == "INSUFFICIENT_VISIBILITY"
            ),
            metadata={
                "humanity_schema": report.get("schema", "unknown"),
                "subject": subject,
                "coverage": self._plain(report.get("coverage", {})),
                "consequence_vector": self._plain(report.get("consequence_vector", ())),
                "graph": self._plain(report.get("graph", {})),
                "limitations": self._plain(report.get("limitations", ())),
                "full_report": self._plain(report),
                "epistemic_note": "Claim verdicts are scoped Humanity Lens rule outputs, not independent source authentication or global truth judgments.",
            },
        )
