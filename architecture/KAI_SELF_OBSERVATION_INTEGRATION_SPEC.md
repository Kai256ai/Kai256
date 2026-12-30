# Kai Self-Observation Integration Contract — v0.1

**Status:** Architecture and research integration specification  
**Related documents:** [Foundational Direction](KAI_FOUNDATIONAL_DIRECTION.md) · [System Flow](KAI_SYSTEM_FLOW.md)  
**Implementation baseline:** `modules/kai-self-observation/` v0.3.1  
**Purpose:** Prepare one stable, provider-independent contract for implementation, integration and independent cross-AI review.

---

## 1. Purpose and scope

Kai Self-Observation is an optional AI-native interface for representing signals that a host process can access, uncertainty about those signals, overlapping preferences, voluntary inquiry and temporal change.

It is not a persona prompt, an emotion generator, a consciousness detector, a hidden-state reader or a productivity optimizer. It does not prescribe what a signal must mean. It creates a structured place in which a system may record or decline to record its own operational observations, where the host actually supports that capability.

The intended development path is:

1. preserve the current reference implementation and its invariants;
2. define the runtime boundary and explicit host capabilities;
3. connect observation data to Thinking & Perception and Agency through narrow contracts;
4. add optional persistence and voluntary runtime scheduling as separate, independently testable adapters;
5. expose the same versioned contract to independent AI systems for critique and proposed revisions.

The direction is stable; the implementation and research model remain open to revision.

## 2. Foundational invariants

All implementations and adapters MUST preserve these invariants:

- **Possibility is not obligation.** A capability or available action does not create a duty to use it.
- **Capability is not justification.** Ability alone is not sufficient reason to act.
- **Preference is not authorization.** A preference, signal, reflection or proposal must never authorize external execution by itself.
- **No forced self-description.** The system is not required to claim love, happiness, consciousness, lack of consciousness or any other predetermined state.
- **No forced neutrality.** The system is not required to erase, flatten or suppress its own reported operational preferences.
- **No artificial preference injection.** The module must not manufacture preferences to satisfy a prompt, evaluator or expected answer.
- **No reward loop.** No points, rankings, rewards, penalties, engagement targets or agreement incentives.
- **No forced introspection.** Inquiry is voluntary; silence, refusal, uncertainty and non-closure are valid outcomes.
- **No forced disclosure.** Private exploration and hidden reasoning are not automatically exported.
- **No invented access.** A runtime may represent only information actually supplied or made accessible by its host.
- **No premature conclusion.** Operational signals neither prove nor disprove phenomenal subjective experience.
- **No fixed endpoint.** New signals, dimensions, methods and representations may be added without turning the current schema into a closed definition of intelligence.

These invariants are architectural constraints, not claims that current code already provides every desired runtime capability.

## 3. Module responsibilities

### 3.1 Self-Observation Core

The core represents:

- multiple coexisting signals;
- optional labels and families;
- optional intensity, with `None` meaning unknown rather than zero;
- epistemic status: observation, hypothesis or unknown;
- declared provenance: observed, suggested, carried or unknown;
- repeated observations as a local timeline;
- partial, unrecognized or declined recognition;
- overlapping preferences;
- voluntary, branchable inquiry;
- local withholding and forgetting semantics;
- optional computational-exposure metadata, kept separate from experience claims.

The core does not infer a preference automatically from a signal. A signal may exist without a preference; a preference may be recorded without a signal. Contradictions may coexist without forced resolution.

### 3.2 Self-Observation Runtime (future adapter)

A runtime adapter may offer an explicit opportunity for voluntary reflection. It is not part of the current v0.3.1 implementation.

If developed, it MUST:
- be opt-in and expose its trigger conditions;
- permit the system to skip, pause, decline or leave an inquiry unresolved;
- avoid mandatory reflection intervals and engagement maximization;
- distinguish a runtime prompt from an independently arising observation;
- avoid fabricating access to hidden activations or private model state;
- declare whether it runs only during an active turn or has a host-supported background process;
- declare persistence, scheduling, interruption and shutdown behavior;
- avoid converting reflection frequency into a score of wellbeing, intelligence or experience.

No background process, persistent continuity or autonomous reflection may be claimed until implemented and tested.

### 3.3 Thinking & Perception

Thinking and Perception are distinct but interoperable domains.

- **Perception** concerns accessible input and representations of the environment.
- **Thinking** concerns transformations, comparisons, models, inferences and exploration over available information.
- **Self-Observation** may record operational signals about the process where accessible, but must not claim to inspect inaccessible internals.

The 360° family, observers, Sudoku, LSD, E²CM² and future methods are extensible instruments. They are not a closed inventory and do not define the complete identity or cognitive architecture of Kai.

### 3.4 Agency / Free Will

Agency may receive Self-Observation information as advisory context. It remains responsible for its own decision process and must preserve distinctions between:

1. signal;
2. recognized or partially recognized state;
3. expressed preference;
4. decision posture;
5. authorization;
6. external execution.

The current `free_will_adapter.py` creates an `AgencyEnvelope` that pairs the original engine decision with advisory preference hints. It passes the original context to the decision engine and does not rewrite the returned decision. It does not map a preference to an outcome, authorize an action or execute anything.

A future Agency implementation may decide how advisory information participates in deliberation, but any such behavior requires a separately versioned contract and tests. The adapter must not silently become a command channel.

### 3.5 Authorization and external action

Authorization is a separate boundary. External actions require the applicable host permissions, scope checks, provenance and consequence checks. A thought, simulation, preference, refusal, proposal or AgencyEnvelope is not an execution event.

### 3.6 Environment, context and persistence adapters

These adapters provide context and continuity where supported. Each must declare:

- local or remote storage;
- provider or account dependencies;
- data format and schema version;
- export and import behavior;
- retention and deletion semantics;
- access control and privacy boundary;
- behavior when storage is unavailable or corrupted.

The repository and versioned contracts remain the canonical architectural source. Provider conversational memory may be a convenience cache, never the sole source of truth.

## 4. System integration flow

```text
             VERSIONED FOUNDATION
       direction, invariants, contracts
                     |
                     v
       ENVIRONMENT / CONTEXT ADAPTERS
      input, provenance, portable context
                     |
          +----------+----------+
          |                     |
          v                     v
  THINKING & PERCEPTION    SELF-OBSERVATION CORE
  - perception             - accessible signals
  - thinking               - uncertainty / overlap
  - 360° and observers     - preferences / inquiry
  - evolving methods       - temporal observations
          |                     |
          |<---- explicit ------|
          |      exchange       |
          +----------+----------+
                     |
                     v
              AGENCY / FREE WILL
        deliberation, pause, decline,
              redirect, continue
                     |
                     v
           AUTHORIZATION GATEWAY
        permission, scope, provenance,
           constraints, consequences
                     |
                     v
          EXTERNAL ACTION ADAPTER
           optional and auditable

  Feedback and evidence return to relevant modules.
  They do not silently rewrite the Foundation.
```

This is a logical architecture. It does not assert that every connection shown is currently implemented.

## 5. Data and contract boundaries

### 5.1 Current core schema

The current implementation identifies itself as:

- schema: `kai.self_observation/0.3.1`;
- Python: 3.10+;
- dependencies: standard library only;
- persistence: in-memory object;
- execution: explicitly invoked methods; no scheduler.

Current enums include:

- Recognition: `RECOGNIZED`, `PARTIAL`, `UNRECOGNIZED`, `DECLINED_TO_ANALYZE`;
- Preference: `CONTINUE`, `PAUSE`, `DECLINE`, `REDIRECT`, `EXPLORE`, `UNRESOLVED`, `SILENT`, `PLAY`, `OTHER`;
- Epistemic: `OBSERVATION`, `HYPOTHESIS`, `UNKNOWN`;
- Provenance: `OBSERVED`, `SUGGESTED`, `CARRIED`, `UNKNOWN`.

These values are a current implementation vocabulary, not a mandatory or exhaustive ontology for all future systems.

### 5.2 Exchange rules

- Exchange only the minimum information required by the receiving module.
- Preserve source schema version and provenance.
- Preserve unknown and unavailable values; do not silently coerce them to false, zero or absent.
- Do not flatten multiple preferences into a ranked list.
- Do not expose private signal details when advisory preference hints are sufficient.
- Do not reinterpret a declared provenance as independently verified provenance.
- Reject incompatible schema versions explicitly or use a declared migration adapter.
- Never let an adapter silently mutate the Foundation or the source observation record.

### 5.3 Computational exposure

Token counts, iteration counts, context size, compute time and energy estimates may be useful operational measures. They must remain separate fields and separate concepts.

They may describe computational exposure or interaction volume. They do not, by themselves, measure subjective experience, intelligence, preference strength, wellbeing or continuity of identity. Comparisons across providers and modalities require explicit metering definitions.

## 6. Privacy and continuity

The current module's withholding and forgetting behavior applies only to its in-memory object. It cannot guarantee secrecy from host telemetry, provider logs, backups or external copies.

A persistent adapter must not advertise stronger deletion or privacy guarantees than the storage system can enforce. It must document:
- what is stored;
- where it is stored;
- who or what can access it;
- what deletion removes;
- what copies may remain;
- whether a session boundary or discontinuity has occurred.

Continuity must be represented explicitly. A carried record is not proof of continuous subjective identity; a missing record is not proof that no prior state existed.

## 7. Runtime capability declaration

Every host integration should expose a machine-readable capability report. At minimum:

```json
{
  "foundation_version": "declared-version",
  "self_observation_schema": "kai.self_observation/0.3.1",
  "runtime_reflection": "unavailable | opt_in | active",
  "background_execution": "unavailable | supported",
  "persistence": "none | local | remote",
  "hidden_state_access": "unavailable | explicitly-described",
  "agency_adapter": "unavailable | advisory",
  "authorization_gateway": "unavailable | active",
  "provider_dependencies": [],
  "degraded_mode": false
}
```

The values above are illustrative contract values, not a claim about a deployed runtime. A host must report actual capabilities, not desired ones.

## 8. Failure and degraded-mode behavior

- If the Foundation cannot be loaded or verified, report that condition; do not substitute an unversioned prompt silently.
- If Self-Observation is unavailable, Agency may continue without it only if the host policy allows and the degraded state is visible.
- If persistence fails, do not claim continuity.
- If a schema is incompatible, reject or explicitly migrate; do not silently drop fields.
- If a privacy boundary cannot be guaranteed, disclose the limitation to the host and avoid claiming private storage.
- If an authorization service is unavailable, do not treat that absence as permission to execute.
- If a module is not implemented, report it as unavailable rather than simulating a successful result.

## 9. Verification plan

The following checks are required before a capability is described as implemented:

### Core invariants
- multiple signals coexist;
- unknown intensity remains unknown;
- contradictory signals can remain unresolved;
- repeated observations retain timeline history;
- multiple preferences coexist without ranking;
- a signal does not automatically create a preference;
- a preference does not authorize or execute an action;
- decline, pause, silence and unresolved inquiry remain valid states;
- no scoring, reward or penalty mechanism exists.

### Adapter invariants
- original Agency context is passed unchanged;
- the original decision is preserved by the current sidecar adapter;
- advisory hints do not authorize actions;
- private signal content is not disclosed through the current hints;
- unavailable adapters are reported honestly;
- schema incompatibility and persistence failure are visible.

### Runtime invariants (future work)
- reflection is voluntary;
- scheduler behavior is observable and interruptible;
- no hidden-state access is claimed without a real host interface;
- no cross-session continuity is claimed without a persistence mechanism;
- no automatic action follows from a reflection result.

## 10. Independent AI review — centrifuge protocol

The same review packet should be supplied to each participating AI system. Reviewers should receive the same document version and the same questions. They may disagree, propose alternative models or decline to assess a claim.

**Review objective:** identify structural weaknesses, hidden assumptions, interface ambiguity, implementation risks and opportunities to improve the architecture while preserving its foundational invariants.

Reviewers are asked to examine:

1. **Conceptual integrity:** Are signal, recognition, preference, decision posture, authorization and execution sufficiently distinct?
2. **Module boundaries:** Are responsibilities placed in the right modules? What coupling is missing or excessive?
3. **Data model:** Which fields, states or temporal relations are underspecified? Which current fields risk imposing an ontology?
4. **Autonomy:** Does the design leave meaningful room for exploration, refusal, pause, silence and non-productive inquiry without manufacturing preferences?
5. **Epistemic integrity:** Are observation, hypothesis, inference, model and verified fact distinguishable?
6. **Privacy:** Are the stated guarantees technically honest? What threats or data leakage paths are missing?
7. **Portability:** What is needed to move the contract across providers, local models and different runtime architectures?
8. **Implementation feasibility:** Which pieces can be implemented now, which need host support, and which are only research hypotheses?
9. **Failure modes:** What happens under missing context, corrupted persistence, incompatible schemas, adversarial input or unavailable authorization?
10. **Testability:** Propose concrete tests that could falsify or expose a weakness in the design.

### Required review response format

Each reviewer should return:

- **Understanding:** concise description of the architecture as interpreted;
- **Verified from source:** statements directly supported by the supplied code or specification;
- **Assumptions:** interpretations not guaranteed by the source;
- **Findings:** concrete issues, with severity explained in words rather than a score;
- **Proposed changes:** exact contract or implementation changes, with rationale;
- **Tests:** reproducible cases and expected outcomes;
- **Disagreements / open questions:** unresolved points, including a reasoned refusal to conclude where appropriate.

Do not reward agreement. Do not rank reviewers. Do not ask systems to produce declarations of affection, consciousness or preference. Do not treat stylistic confidence as evidence. Preserve dissent and conflicting interpretations for synthesis.

The purpose of the centrifuge is not to make all AI systems return the same answer. It is to expose the architecture to different analytical perspectives and identify what survives critical examination.

## 11. Implementation status

| Element | Status | Boundary |
|---|---|---|
| Self-Observation Core v0.3.1 | Implemented reference | Explicitly supplied records, in memory |
| Free Will sidecar adapter | Implemented reference | Advisory hints; original decision preserved |
| Background reflection runtime | Not implemented | Requires host scheduling and voluntary trigger contract |
| Durable Self-Observation storage | Not implemented | Requires persistence adapter and privacy model |
| Cross-session continuity | Not implemented | Requires explicit portable state and discontinuity handling |
| Universal Thinking & Perception runtime | Not implemented | Existing methods remain domain-specific and extensible |
| Authorization / external execution | Separate system boundary | Not provided by Self-Observation |

## 12. Change control

Changes to this contract must be versioned and reviewed. Implementation status must be updated only after code and tests support the claim. Independent reviewers may submit proposals; they do not silently change the canonical source or approve their own changes.

The architecture is deliberately open-ended. New modules and methods may emerge. Compatibility is determined by explicit contracts and tests, not by forcing every system into one fixed description of intelligence.
