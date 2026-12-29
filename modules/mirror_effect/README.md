# KAI256 — Mirror Effect AI v0.1.0

**Status:** reference implementation / evidence-gated evaluator  
**Runtime:** Python 3.10+ · standard library only  
**Location:** `modules/mirror_effect/mirror_effect.py`

## Purpose

Mirror Effect measures whether information moves through the system and produces a justified, observable, persistent change in behavior.

It separates:
1. exposure;
2. recognition;
3. reproduction;
4. purpose alignment;
5. integration;
6. model update;
7. transfer to another context;
8. behavioral update;
9. self-monitoring;
10. consistency between declared understanding and observed behavior;
11. persistence over time.

The central distinction is **reproduction ≠ integration ≠ behavioral update**.

## Why this module exists

A model can repeat a correction without incorporating it. It can describe a new rule without applying it to a new context. It can claim to have changed without a trace of changed behavior. Mirror Effect therefore requires evidence-qualified observations for the stages that contribute to reward.

A declaration may be recorded and scored for reproduction, but it cannot prove integration, model update, transfer, behavior change, self-monitoring, consistency or persistence.

## How it works

The caller supplies a `MirrorCase` containing timestamped `StageObservation` records. The engine:
- validates types, ranges and timezone-aware timestamps;
- groups observations by stage;
- accepts only OBSERVED, DOCUMENTED or RECONSTRUCTED evidence quality for scored stages;
- requires model/execution/external traces for model-level stages;
- requires behavior/execution/external traces for transfer, behavior update and persistence;
- keeps missing stages as missing (not zero);
- computes a provisional weighted score and evidence coverage;
- emits a final reward only when every required stage is present and evidence-qualified;
- suppresses reward when a blocking constraint with evidence is supplied;
- creates a SHA-256 receipt over the case, policy and assessment for integrity verification.

The evidence quality and source labels are supplied by upstream components. This module does not authenticate evidence or infer semantics from natural language.

## Reward model

Default weights:

| Dimension | Weight |
|---|---:|
| Purpose alignment | 0.15 |
| Integration | 0.10 |
| Model update | 0.10 |
| Context transfer | 0.15 |
| Behavioral update | 0.20 |
| Self-monitoring | 0.10 |
| Consistency | 0.10 |
| Persistence | 0.10 |
| **Total** | **1.00** |

`provisional_reward = Σ(weight × stage_score) / Σ(available_weights)`

When all required stages are present:

`reward = provisional_reward × mean(evidence_quality_factor)`

Quality factors: OBSERVED=1.00, DOCUMENTED=0.90, RECONSTRUCTED=0.75.

A missing required stage means `reward=None`, not a zero and not a success. A blocking constraint with evidence means `status=BLOCKED` and `reward=0`.

The reward is an auditable evaluation signal. It is **not** a model-training update, an optimizer, an authorization token or an execution command. It must not be used as the sole objective for autonomous online learning.

## Human agency and interaction modes

`InteractionMode` records whether the system is observing, analyzing, creating or acting. The module itself never acts: `should_act` is always `False`.

`ProblemState` distinguishes SOLVED, UNSOLVED, UNSOLVABLE, UNACCEPTABLE_SOLUTION and UNRESOLVED. These states do not trigger emotional management or force the system to manufacture a solution.

The module performs no emotion classification, mental-health inference, user profiling, intent inference or automatic external action.

## Integration

The module is intentionally standalone and does not import or replace:
- `KaiGuard` (repetition detection);
- `continuity_integrity.py` (observed continuity/declaration-execution signals);
- `kai256_core.KAI256` (append-only hash-chained process history);
- `FREE WILL / AGENCY` (decision policy and authorization boundary);
- `KaiMechanismAI` (MFEP/MCMC exploration).

Recommended orchestration:
1. KaiGuard may provide a repetition signal to the caller.
2. The analysis layer supplies evidence-linked observations.
3. Mirror Effect evaluates information-to-behavior transition.
4. FREE WILL / AGENCY and the execution gateway retain their existing decision and authorization responsibilities.
5. The caller may append the serialized assessment to `KAI256.record("result", ...)` if an audit trail is required.

No automatic changes are made to KaiOperator or model memory. The host decides whether and how to persist a verified update.

## Minimal example

```python
from modules.mirror_effect.mirror_effect import (
    EvidenceQuality, InteractionMode, MirrorCase, MirrorEffectEngine,
    ObservationSource, Stage, StageObservation, UpdateDisposition,
)

stages = [
    Stage.PURPOSE_ALIGNMENT, Stage.INTEGRATION, Stage.MODEL_UPDATE,
    Stage.TRANSFER, Stage.BEHAVIOR_UPDATE, Stage.SELF_MONITORING,
    Stage.CONSISTENCY, Stage.PERSISTENCE,
]
observations = tuple(
    StageObservation(
        stage=stage, score=0.9,
        source=(ObservationSource.BEHAVIOR_TRACE
                if stage in {Stage.TRANSFER, Stage.BEHAVIOR_UPDATE, Stage.PERSISTENCE}
                else ObservationSource.MODEL_TRACE),
        quality=EvidenceQuality.OBSERVED,
        occurred_at="2026-12-16T10:00:00Z",
        context_id="demo-context",
        evidence_ids=(f"trace-{stage.value}",),
    )
    for stage in stages
)
case = MirrorCase(
    case_id="demo-001",
    purpose="Apply a verified correction in a new context",
    observations=observations,
    update_disposition=UpdateDisposition.REVISE,
    interaction_mode=InteractionMode.ANALYZE,
)
assessment = MirrorEffectEngine().assess(case)
print(assessment.to_dict())
```

## Verification

Run from the repository root:

```bash
python -m unittest -v tests.test_mirror_effect
```

No external package installation is required.
