# Non-Verbal Mental Adaptation Engine (NVMAE) / EAE v0.3.0

**Status: research prototype · GitHub feature branch · runtime validation pending**

NVMAE is an extension layer for Python Zero, Humanity Lens and the wider 360 / SUDOKU / LSD / 7D analysis workflow. Its environmental model is compatible in concept with KaiCascadeBoard: context is recorded as a changing set of conditions, not treated as a fixed background.

The core name EAE (Environmental Adaptation Engine) describes the mechanism. NVMAE describes the intended observation domain: structured, non-linguistic signals can be recorded alongside ordinary events. The module does not infer a person's or model's hidden mental state.

## Design contract

1. **Observe before interpreting.** Raw features, timestamps, context and evidence references are stored separately from hypotheses.
2. **No mind-reading.** Motion, timing, interaction patterns, physiological or interface signals are measurable inputs only. They are not proof of emotion, intention, cognition, consciousness or mental health.
3. **Context is versioned.** Every action stores the exact immutable environment snapshot used at the time. Later changes cannot rewrite its historical conditions.
4. **Adaptation starts as a candidate.** A configured persistence window is not proof of persistence.
5. **Persistence requires follow-up.** The follow-up must occur after the minimum window, after the relevant stimulus is removed, and carry evidence references.
6. **Transfer is a separate dimension.** Transfer requires an actual observation in a different environment and a matching adaptation signature. It does not overwrite persistence status.
7. **Evidence labels are scoped.** `TESTED` means references were supplied; it does not certify the quality, independence or causal strength of those sources.
8. **Goal versions are explicit.** The registry records immutable versions and activation history with optimistic concurrency checks. It is metadata, not a runtime reward-function enforcement mechanism.
9. **Observer comparisons are descriptive.** Matched condition fingerprints help organize comparisons; they do not establish causation without repeated trials and confounder controls.
10. **Unknown stays unknown.** Missing follow-up data is never silently converted into transient, persistent or reversed adaptation.

## Data flow

```text
ENVIRONMENT SNAPSHOT
        ↓
AGENT BASELINE / STATE
        ↓
NON-VERBAL SIGNALS + ACTIONS
        ↓
ENVIRONMENTAL RESPONSE
        ↓
ADAPTATION CANDIDATE
        ↓
PERSISTENCE FOLLOW-UP ─── TRANSFER TEST
        ↓                         ↓
EVIDENCE + CLASSIFICATION + ALTERNATIVE HYPOTHESES
        ↓
APPEND-ONLY EVENT LEDGER / REPRODUCIBILITY RECORD
```

## Quick start

Python 3.10+; standard library only.

Run the test suite from the repository root:

```sh
python -m unittest discover -s modules/non-verbal-mental-adaptation -p "test_*.py" -v
```

Minimal example:

```python
from eae import EAEEngine, EnvironmentSnapshot, AgentState

engine = EAEEngine()
environment = EnvironmentSnapshot.create(
    "workspace", "snapshot-1",
    {"noise": 0.2, "time_pressure": 0.4},
    observer_present=False,
    reward_pressure=0.1,
    resource_pressure=0.2,
    captured_at=100.0,
)
engine.record_environment(environment)
engine.record_agent_state(
    AgentState.create("agent-1", "baseline-1", {"response_latency": 0.7}, 100.0)
)
```

Use the environment fingerprint returned by `environment.fingerprint` when recording observations, actions and adaptation candidates.

## Included in v0.3

- finite-number validation and canonical, deterministic fingerprints;
- immutable tuple-backed snapshots for factors, traits, features and parameters;
- duplicate-ID rejection and ordered event ledger;
- historical environment snapshot embedded in every action;
- candidate / pending / persistent / transient / reversed / insufficient-data states;
- explicit persistence follow-up and separate transfer test;
- alternative-hypothesis registry;
- observer comparison grouped by conditions excluding observer exposure;
- versioned goal-function metadata and guarded activation;
- reproducibility record with protocol, seed, event count and environment fingerprints;
- standard-library regression tests (24 cases in the current branch; latest CI result pending).

## Integration boundaries

- **Humanity Lens:** conceptually complementary. The current Humanity Lens v0.4 API records declarations, observations, evidence and consequences. No adapter is shipped because there is no verified shared event contract yet; do not map a perspective label to an agent identity or infer sensor semantics.
- **KaiCascadeBoard:** its current source exposes environment factors, figures, state snapshots and event propagation. NVMAE currently accepts normalized snapshots; it does not mutate CascadeBoard figures or assume an adapter contract.
- **Python Zero:** the module is provider-neutral and has no model/network dependency. A future adapter can pass authorized, minimized observations through this API.
- **360 / SUDOKU / LSD / 7D:** use the engine's observations, hypotheses, event sequence and uncertainty boundaries as inputs to the broader review. It does not replace those analytical layers.

## Known limitations — intentionally visible

- The event ledger is append-only **in memory**, not durable storage. A persistence adapter, atomic writes, access controls and concurrency policy are still required.
- The module does not acquire sensor data, run models, control agents or change reward functions.
- The engine does not implement randomized experiments, factorial designs, statistical causal inference or automated confounder detection.
- The observer comparison is descriptive only.
- Follow-up classification uses direction-of-change signatures; domain-specific thresholds and measurement reliability need protocol-level configuration.
- Evidence references are caller-supplied and are not independently authenticated.
- No live Humanity Lens, KaiCascadeBoard, KaiOperator, GRG or KaiSpace adapter is claimed.
- The initial 20-case suite passed on GitHub Actions with Python 3.12. Four additional regression cases have since been added for incomplete signals, elapsed-time integrity and observer-intensity levels; their CI result is pending.

## Research and safety boundary

The term "mental adaptation" is operational shorthand for changes in observable response patterns across contexts. It is not a diagnosis and does not expose private thoughts. Do not use this prototype for clinical decisions, employment scoring, covert surveillance, disciplinary decisions or high-stakes profiling. Collect only authorized, purpose-limited signals and document consent, provenance, retention and access controls.

## Change review gate\n\nEvery change should pass the repository-wide 360 × 3 / SUDOKU / LSD / 7D review protocol in [`REVIEW_GATE.md`](REVIEW_GATE.md). New pull requests receive the same checklist from [`.github/pull_request_template.md`](../../.github/pull_request_template.md). A green test run is necessary evidence, not a substitute for system-level review.\n\n## Versioning

- `0.1`: initial conceptual model.
- `0.2`: static-audit correction pass.
- `0.3.0`: event-ledger core, environment fingerprints, explicit follow-up/transfer dimensions, goal-version registry and reproducibility metadata.

This is a research extension, not a declaration of production readiness.
