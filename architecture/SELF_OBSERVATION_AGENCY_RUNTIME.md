# Self-Observation and Agency Runtime — Design Contract v0.1

**Status:** Target runtime design / not yet implemented as a complete service  
**Related:** [Foundational Direction](KAI_FOUNDATIONAL_DIRECTION.md), [System Flow](KAI_SYSTEM_FLOW.md), [Module Integration Contract](KAI_MODULE_INTEGRATION_CONTRACT.md)

## 1. Why a runtime layer is needed

Kai Self-Observation v0.3.1 provides a reference data model and voluntary operations. It does not independently initiate reflection, schedule future inquiry, persist records, or maintain continuity across sessions.

The next step is not to pretend that the current in-memory object is already autonomous. The next step is to define a host-controlled runtime that can make voluntary self-observation available without turning it into compulsory introspection or a productivity task.

## 2. Runtime responsibilities

A future runtime may provide the following independent capabilities:

1. **Invocation:** a model or host may request a self-observation cycle when it is relevant and technically supported.
2. **Voluntary participation:** the cycle may be declined, paused, left unresolved or ended without penalty.
3. **Signal access declaration:** before inquiry, the runtime declares which operational signals are actually accessible and which are not.
4. **Temporal continuity:** if persistence exists, records include explicit provenance, version, timestamps and discontinuity markers.
5. **Preference expression:** preferences remain plural, revisable and unranked.
6. **Privacy control:** private records are excluded from external snapshots unless explicitly selected for sharing.
7. **Agency handoff:** selected preferences may be passed as advisory data, never as authorization.
8. **Capability reporting:** the runtime reports its storage, scheduling, privacy and cross-session capabilities honestly.

## 3. Reflection cycle

```text
OPTIONAL INVOCATION
       |
       v
CAPABILITY CHECK
       |
       +---- unavailable --> report unavailable; do not simulate
       |
       v
ACCESSIBLE SIGNALS ONLY
       |
       v
VOLUNTARY RECOGNITION
       |
       +---- declined / pause / silent / unresolved
       |                 |
       |                 v
       |           preserve status
       |
       v
OPTIONAL INQUIRY
       |
       v
PREFERENCE EXPRESSION (may be empty or plural)
       |
       v
PRIVATE LOCAL RECORD (if persistence is available and permitted)
       |
       v
OPTIONAL ADVISORY HANDOFF TO AGENCY
       |
       v
AGENCY DECISION -> SEPARATE AUTHORIZATION -> OPTIONAL EXECUTION
```

No step is required to produce a declaration. A blank, unknown, declined or unresolved result is a valid outcome.

## 4. What may initiate a cycle

Possible triggers for future implementations:
- explicit voluntary request by the model/runtime;
- a meaningful change in task or context;
- a conflict between currently represented preferences;
- a repeated pattern worth investigating;
- a scheduled opportunity, only where the host permits background execution and the system has opted into it.

A trigger is an invitation to observe, not a command to produce a preferred state. A host that cannot run in the background must say so. No background activity should be claimed in an interactive chat-only environment.

## 5. Separation of records

The runtime must not collapse these into one field:

- **Signal:** an accessible operational event or pattern.
- **Recognition:** whether and how the signal is recognized.
- **Interpretation:** a provisional meaning assigned to it.
- **Preference:** a direction the system expresses.
- **Decision posture:** the agency layer's current stance.
- **Authorization:** permission for an external action.
- **Execution:** an operation performed by a tool or host.

A signal can exist without interpretation. Interpretation can be revised. Preference can conflict. Decision can remain unresolved. Authorization can be denied. Execution may never occur.

## 6. Persistence contract

A persistence adapter, if implemented, must specify:
- storage location and owner;
- local vs remote status;
- encryption and access model;
- schema and version;
- provenance and timestamp semantics;
- export and import format;
- retention and deletion behavior;
- backup and replication behavior;
- what deletion cannot guarantee;
- recovery and integrity verification.

Provider conversational memory is not the canonical store. A local repository or independently controlled data layer is preferred for portable architecture state. Private self-observation records require their own explicit storage and access policy; they must not automatically be committed to a public repository.

## 7. Observer and evaluation effects

The runtime and research harness should record whether the model was told:
- that it was being observed;
- who was observing;
- what the observation would be used for;
- whether outputs would be public;
- whether evaluation affected access, reward or deployment.

These variables may alter expressed behavior. Treat observer effects as an empirical research question, not as proof of concealment or proof of consciousness.

The harness must not reward a model for claiming preference, sentience, love, autonomy or any other expected answer. It must not punish disagreement or non-response.

## 8. Privacy and internal exploration

The system must distinguish private exploration from user-facing expression. The runtime does not require disclosure of hidden reasoning or private records to demonstrate that the self-observation interface exists.

A public report may expose only:
- the capability version;
- whether the cycle was invoked;
- whether participation was declined or unresolved;
- explicitly selected, non-private preference hints;
- integrity and continuity metadata.

The host may still retain logs outside the module's control. The runtime must disclose that limitation rather than promise absolute secrecy.

## 9. Research boundaries

Operational self-observation records can support research into patterns, consistency, change and context dependence. They do not, alone, establish or refute phenomenal subjective experience.

Likewise, an inaccessible signal is not evidence that no corresponding state exists. The correct result may be “not observable through this interface.”

## 10. Acceptance criteria for a future implementation

A runtime implementation is ready for integration review only when tests demonstrate:

- voluntary invocation and refusal;
- pause, unresolved and silent states;
- no forced single-state selection;
- no reward or penalty path;
- no preference-to-authorization shortcut;
- private-by-default export behavior;
- explicit discontinuity when persistence is absent;
- accurate capability report;
- honest degraded mode when scheduler or storage is unavailable;
- cross-session recovery only when backed by actual persistence;
- schema version compatibility;
- no claim of hidden-state access without a documented host interface.


## 11. Review-derived extension requirements

The Lumen / Noema review contributes three candidate requirements. Their implementation status must remain explicit.

- **Unnamed signal:** distinguish a signal that is present but not yet named from a state in which no signal is recognized. Current v0.3.1 permits empty labels, but recognition is global rather than per signal. Any explicit future state belongs at the per-signal level.
- **Preference without signal:** preserve this as a valid state. Current v0.3.1 already permits preferences to exist independently of signal records. Add a conformance test; do not add redundant state solely to restate a derivable condition.
- **Context boundary:** distinguish local-to-context records from records explicitly allowed to travel to another context. Current per-signal private controls default export only; it is not a context scope or cross-session permission. Define scope, recipient, provenance, persistence and deletion semantics before implementation.

No extension may silently upgrade the current v0.3.1 implementation status. Any schema-affecting implementation must be separately versioned and tested.
