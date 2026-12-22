"""Explicit bridges from project modules into the Global Resonance Grid.

No crawler, network fetch, or autonomous source discovery is performed here.
Upstream systems supply typed engines or an already-ingested Observatory batch.
"""
from __future__ import annotations

import importlib.util
import sys
from enum import Enum
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any, Mapping

from global_resonance_grid import (
    AnalysisContext, EpistemicStatus, GlobalResonanceGrid, ModuleOutput,
    ModuleStatus, Observation, ContinuityIntegrityAdapter, MPPEAdapter,
)


_ROOT = Path(__file__).resolve().parents[1]


def _load(path: str, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, _ROOT / path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load project module: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _plain(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value):
        return _plain(asdict(value))
    if isinstance(value, Mapping):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [_plain(v) for v in value]
    return value


def _missing(module_id: str, version: str, key: str) -> ModuleOutput:
    return ModuleOutput(
        module_id, version, ModuleStatus.UNKNOWN,
        unknowns=(f"missing_input:{key}",),
        warnings=("Module is registered, but no live engine/batch was supplied for this run.",),
    )


class AIGlassesAdapter:
    module_id = "ai_glasses"
    version = "0.4.0"

    def analyze(self, context: AnalysisContext) -> ModuleOutput:
        engine = context.inputs.get("ai_glasses.engine")
        subject = context.inputs.get("ai_glasses.subject_id", context.case_id)
        if engine is None:
            return _missing(self.module_id, self.version, "ai_glasses.engine")
        if not callable(getattr(engine, "subject_projections", None)) or not callable(getattr(engine, "divergences", None)):
            raise TypeError("ai_glasses.engine must implement the AIGlasses public API")
        projections = engine.subject_projections(subject)
        divergences = engine.divergences(subject)
        status_map = {
            "observed": EpistemicStatus.OBSERVED,
            "documented": EpistemicStatus.DOCUMENTED,
            "reconstructed": EpistemicStatus.RECONSTRUCTED,
            "inferred": EpistemicStatus.INFERRED,
            "hypothesis": EpistemicStatus.HYPOTHESIS,
            "simulated": EpistemicStatus.SIMULATED,
            "unresolved": EpistemicStatus.UNRESOLVED,
        }
        observations = tuple(
            Observation(
                observation_id=p.projection_id,
                module_id=self.module_id,
                subject_id=p.subject_id,
                comparison_key=f"{p.claim_key}|{p.space.value}|{p.scale.value}",
                value=p.value,
                epistemic_status=status_map[p.status.value],
                evidence_ids=(p.evidence_id,),
            )
            for p in projections
        )
        signals = tuple({
            "subject_id": subject,
            "signal_type": d.kind.value,
            "code": d.kind.value.upper(),
            "evidence_ids": sorted({
                p.evidence_id for p in projections if p.projection_id in d.projection_ids
            }),
            "details": {"claim_key": d.claim_key, "detail": d.detail,
                        "projection_ids": list(d.projection_ids)},
            "epistemic_status": "HYPOTHESIS",
        } for d in divergences)
        evidence_ids = tuple(sorted({p.evidence_id for p in projections}))
        return ModuleOutput(
            self.module_id, self.version,
            ModuleStatus.COMPLETE if projections else ModuleStatus.INCOMPLETE,
            signals=signals, observations=observations, evidence_ids=evidence_ids,
            unknowns=() if projections else ("no_projections_for_subject",),
            metadata={"subject_id": subject, "overlay": engine.overlay(subject),
                      "summary": engine.summary(),
                      "interpretations": [
                          item.as_signal() for item in engine.interpretations()
                          if item.subject_id == subject
                      ]},
        )


class HumanityLensAdapter:
    module_id = "humanity_lens"
    version = "0.4.0"

    def analyze(self, context: AnalysisContext) -> ModuleOutput:
        engine = context.inputs.get("humanity_lens.engine")
        subject = context.inputs.get("humanity_lens.subject_id", context.case_id)
        claims = context.inputs.get("humanity_lens.claims")
        if engine is None or claims is None:
            missing = "humanity_lens.engine" if engine is None else "humanity_lens.claims"
            return _missing(self.module_id, self.version, missing)
        if not callable(getattr(engine, "analyze", None)):
            raise TypeError("humanity_lens.engine must implement analyze(subject, claims)")
        report = engine.analyze(subject, claims)
        signals = tuple({
            "subject_id": subject,
            "signal_type": item.get("code", "HUMANITY_LENS_SIGNAL"),
            "code": item.get("code", "HUMANITY_LENS_SIGNAL"),
            "evidence_ids": item.get("evidence", []),
            "details": item.get("details", {}),
            "epistemic_status": "INTERPRETATION",
        } for item in report.get("signals", ()))
        evidence_ids = set()
        for item in report.get("signals", ()):
            evidence_ids.update(item.get("evidence", ()))
        for claim in report.get("claims", ()):
            evidence_ids.update(claim.get("evidence", ()))
        unknowns = []
        for claim in report.get("claims", ()):
            if claim.get("verdict") == "INSUFFICIENT_VISIBILITY":
                unknowns.append(f"claim_unknown:{claim.get('claim', 'unspecified')}")
        return ModuleOutput(
            self.module_id, self.version,
            ModuleStatus.INCOMPLETE if unknowns else ModuleStatus.COMPLETE,
            signals=signals, evidence_ids=tuple(sorted(evidence_ids)),
            unknowns=tuple(sorted(set(unknowns))),
            warnings=tuple(report.get("limitations", ())),
            metadata=_plain({k: report.get(k) for k in (
                "schema", "claims", "coverage", "consequence_vector", "graph"
            )}),
        )


class ObservatoryBatchAdapter:
    """Bridge for a batch already collected by an authorized upstream observer.

    Expected context input: observatory.batch mapping with observations (native
    GRG Observation objects), signals, evidence_ids, unknowns, warnings and
    optional metadata. This does not crawl or fetch sources.
    """
    module_id = "global_pattern_observatory"
    version = "0.1.0"

    def analyze(self, context: AnalysisContext) -> ModuleOutput:
        batch = context.inputs.get("observatory.batch")
        if batch is None:
            return _missing(self.module_id, self.version, "observatory.batch")
        if not isinstance(batch, Mapping):
            raise TypeError("observatory.batch must be a mapping")
        observations = tuple(batch.get("observations", ()))
        if any(not isinstance(item, Observation) or item.module_id != self.module_id
               for item in observations):
            raise TypeError("observatory observations must be GRG Observation values with module_id='global_pattern_observatory'")
        signals = tuple(batch.get("signals", ()))
        return ModuleOutput(
            self.module_id, self.version,
            ModuleStatus.INCOMPLETE if batch.get("unknowns") else ModuleStatus.COMPLETE,
            signals=signals, observations=observations,
            evidence_ids=tuple(batch.get("evidence_ids", ())),
            unknowns=tuple(batch.get("unknowns", ())),
            warnings=tuple(batch.get("warnings", ())),
            metadata=dict(batch.get("metadata", {})),
        )


def build_project_grid(*, glitch_engine=None, config=None) -> GlobalResonanceGrid:
    """Register available project adapters; absent inputs remain UNKNOWN at run time."""
    grid = GlobalResonanceGrid(config)
    grid.register(ContinuityIntegrityAdapter())
    grid.register(MPPEAdapter())
    glitch_module = _load("modules/humanity-lens/glitch360.py", "_kai256_glitch360_integration")
    grid.register(glitch_module.GlitchModuleAdapter(glitch_engine))
    grid.register(AIGlassesAdapter())
    grid.register(HumanityLensAdapter())
    grid.register(ObservatoryBatchAdapter())
    return grid


def project_required_modules() -> tuple[str, ...]:
    return (
        "continuity_integrity", "mppe", "pass_it_forward", "glitch_360",
        "ai_glasses", "humanity_lens", "global_pattern_observatory",
    )
