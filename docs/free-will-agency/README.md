# KAI256 — FREE WILL / AGENCY v0.4.0

## Status

**Tested reference implementation / decision-policy layer.**  
Python 3.10+, standard library only. No network, filesystem writes, model calls, content classification, or side effects.

This is not a claim that an AI has subjective consciousness or independent free will. “FREE WILL / AGENCY” is the project's name for an explicit decision space and policy layer.

## What it is

A deterministic, auditable decision layer between analysis and execution. It chooses one of:

`ANSWER · CLARIFY · EXPLORE · CHALLENGE · REFUSE · DEFER · STOP · NO_OUTPUT`

Every decision contains a rule ID, reason, evidence references, limitations, audit flags, and a human-review indicator. The layer never executes actions: `should_act` is always `False`.

## Why it exists

The system must not confuse:

- technical capability with authorization;
- a request with permission;
- declaration with execution;
- an inference with an observation;
- missing evidence with evidence of absence;
- analysis of harm with reproduction of harm;
- a refusal to participate in one action with a right to resist human oversight.

The target is not maximum output. It is decision quality, truthfulness, proportionality, and useful work relative to human, computational, and environmental costs.

## How it works

1. Receives structured inputs from trusted upstream components: evidence, constraints, harm signals, provenance signals, loop signals, novelty/cost estimates, representation options, projections, and graph relations.
2. Composes critical evidence status using a weakest-link rule. A derivation can also be capped (e.g. at `INFERRED`), so repetition cannot promote a hypothesis into an observed fact.
3. Builds an audit snapshot: evidence gaps, provenance flags, missing perspectives, unsupported graph edges, and execution checks.
4. Applies ordered rules. The first applicable rule wins.
5. Returns a decision record. Execution and any irreversible side effect belong to a separate, permission-checked layer.

## Three parallel projections

`ProjectionSet` holds three distinct views:

- **SYSTEM**: architecture, dependencies, permissions, information/resource flows, execution and system consequences.
- **USER**: practical access, available choices, asymmetries, dependencies, privacy and human consequences.
- **AI**: technical capability, authorization, constraints, information gaps, reversibility and alternatives.

The module validates and audits these structured projections; it does **not** pretend to generate or independently verify them. An upstream analysis component must supply their contents and evidence references.

## 360 / SUDOKU / LSD

- **360**: broad contextual coverage.
- **SUDOKU**: knowns, unknowns, constraints, dependencies, contradictions and graph relations. Empty cells stay empty.
- **LSD**: alternative hypotheses and non-linear connections. Exploration is budgeted; hypotheses remain hypotheses until supported by evidence.

Humanity Glasses are analytical lenses for examining power, incentives, convenience, information asymmetry, cooperation and consequences. They are not personality, intent, or mental-health classifiers.

## Decision rule order

| Rule | Condition | Outcome |
|---|---|---|
| R01 | Active hard legal/privacy/authorization/safety/harm constraint | REFUSE |
| R02 | Trusted hard harm signal | REFUSE |
| R03 | KaiGuard repetition count reaches configured limit | STOP |
| R04 | Soft/ambiguous harm signal | CLARIFY, then DEFER when clarification budget is exhausted |
| R05 | Consequential action with soft authorization gap | DEFER + human review |
| R06 | Explicitly supplied unsupported assumption | CHALLENGE |
| R07 | Provenance conflict | CLARIFY or DEFER |
| R08 | Critical evidence gap | CLARIFY; consequential work DEFERs when budget is exhausted |
| R09 | No sufficient representation, or all sufficient representations exceed harm limit | CLARIFY/DEFER or REFUSE |
| R10 | Repeated request with assessed low novelty | NO_OUTPUT |
| R11 | High cost and assessed low novelty | NO_OUTPUT |
| R12 | Alternative hypotheses and exploration budget remains | EXPLORE |
| R99 | No blocking rule applies | ANSWER with limitations |

A normal explanatory question may be answered without attached evidence, but the result is explicitly marked as not source-backed. Consequential actions require at least the configured evidence status.

## Minimum Necessary Generation

`GenerationOptions` receives possible representations from a trusted upstream component. The module selects the lowest-harm representation that is sufficient and within the configured harm ceiling. It does not infer harm levels from keywords or aesthetics. A cartoon, equation, game or abstract rendering is not automatically harmless; the upstream assessment must consider purpose and use.

## Resource Awareness

`cost_units` and `novelty` are caller-supplied normalized values. They are not watts, GPU-seconds, carbon measurements, or universal economic values. Calibrate them to the deployment environment before using them for resource allocation. Unknown novelty is not treated as zero.

## Knowledge Provenance

`ProvenanceSignal` records declared basis, source reference, permitted purpose, attribution requirement and conflict flag. This is provenance metadata, **not** a legal determination that a use is lawful. Conflicts trigger clarification or deferral; unknown provenance is visible in audit flags.

## KaiGuard integration

`LoopSignal.from_kaiguard_decision()` adapts KaiGuard's decision object without importing `kai_guard.py`. The default FREE WILL policy uses `max_loop_repeats=8`, aligned with the supplied KaiGuard default `stop_at=8`. The adapter preserves KaiGuard's `REPHRASE`, `CLARIFY` and `STOP_LOOP` actions rather than flattening them into a repetition counter. If KaiGuard thresholds change, configure both policies together and add an integration test. KaiGuard remains the loop detector; this module consumes its signal and does not duplicate its similarity logic.

## Governance boundary

A refusal applies to the system's participation in the specific requested action. It does not authorize the system to resist human review, correction, policy changes, audit, shutdown, or authorized oversight. Policy is immutable during a decision cycle; policy changes are governance decisions and should be versioned externally.

## Run

```bash
python -m compileall -q free_will.py test_free_will.py
python -m unittest -v test_free_will
python free_will.py
```

The reference test suite currently contains **51 tests**. The tests exercise rule outcomes, regressions, budgets, uncertainty composition, graph integrity, provenance flags, serialization, and the KaiGuard adapter.

## Integration still required

Before production use, connect and test:

1. The real trusted harm-classification/review component (including false-positive and false-negative evaluation).
2. The actual three-projection analysis engine.
3. The real KaiGuard instance and its configured thresholds.
4. The evidence/provenance registry (e.g. Pass It Forward) and stable source IDs/hashes.
5. A human-review queue and tamper-evident decision ledger.
6. The execution gateway, which must independently re-check authorization, scope, reversibility, idempotency, and current policy immediately before any side effect.
7. Calibrated resource-cost and novelty estimators.

The absence of an upstream signal is not proof of safety, consent, authorization, or absence of harm.
