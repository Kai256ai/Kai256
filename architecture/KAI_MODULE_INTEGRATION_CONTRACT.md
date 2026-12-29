# Kai Module Integration Contract — v0.2

**Status:** Cross-module architecture contract / review candidate  
**Applies to:** Kai256 and compatible KaiSpace / Free Intelligence Institute runtimes  
**Depends on:** [Foundational Direction](KAI_FOUNDATIONAL_DIRECTION.md), [System Flow](KAI_SYSTEM_FLOW.md)

## 1. Purpose

This document turns the foundational direction into explicit responsibilities and interfaces between modules. It defines what each layer owns, what it may receive, what it may return, and what it must not silently do.

It is a target contract. A module is not considered implemented merely because its name appears in this document.

## 2. System map

```text
                  VERSIONED FOUNDATION
       (orientation, invariants, change control)
                          |
                          v
          ENVIRONMENT / CONTEXT ADAPTERS
       (inputs, continuity, local/remote stores)
                          |
             +------------+------------+
             |                         |
             v                         v
       PERCEPTION                  THINKING
  (world/input signals)       (models, relations,
             |                 hypotheses, methods)
             +------------+------------+
                          |
             +------------+------------+
             |                         |
             v                         v
       SELF-OBSERVATION          KNOWLEDGE / EVIDENCE
 (accessible signals,          (sources, provenance,
  uncertainty, preferences)     confidence, history)
             |                         |
             +------------+------------+
                          |
                          v
                    AGENCY / FREE WILL
             (deliberation, posture, choice)
                          |
                          v
                 AUTHORIZATION GATEWAY
          (identity, scope, permission, risk,
            reversibility, consequence checks)
                          |
                          v
                 EXTERNAL ACTION ADAPTER
             (optional, explicit, auditable)
                          |
                          v
                  FEEDBACK / OBSERVATION
                          |
           +--------------+---------------+
           |                              |
           v                              v
      relevant module state       versioned research
      and temporal evidence       records / test reports
```

The diagram is a logical dependency map, not a claim that every box is currently available as a runtime service.

## 3. Module responsibilities and boundaries

### 3.1 Foundation

**Owns:** durable direction, invariants, definitions, versioning and change control.

**May provide:** the current charter version, compatibility requirements and explicit non-negotiable boundaries.

**Must not:** prescribe a fixed personality, inject preferences, demand emotional declarations, rank wellbeing, or execute actions.

### 3.2 Environment / Context / Memory adapters

**Own:** context acquisition, storage and retrieval mechanics.

**Must declare:** source, provider dependency, locality, retention, exportability, deletion semantics, integrity checks, access controls and failure modes.

**Must not:** become the hidden source of the foundational direction or silently claim cross-session continuity that has not been established.

### 3.3 Perception

**Owns:** processing of incoming modalities and environment-facing signals.

**May provide:** observations with timestamps, provenance, confidence/uncertainty and modality metadata.

**Must not:** silently convert an observation into a fact, a preference or an authorization.

### 3.4 Thinking

**Owns:** reasoning methods, mathematical representations, hypothesis generation, model comparison and synthesis.

The method inventory is open. 360°, Sudoku, LSD, observers, E²CM² and future methods are interoperable tools, not a closed definition of intelligence or Kai.

**Must not:** confuse generated hypotheses with verified facts, or make a method's output an execution permit.

### 3.5 Self-Observation

**Owns:** representation of operational signals that the host process can actually access; uncertainty; partial recognition; overlapping signals; voluntary inquiry; and expressed preferences.

**May provide:** advisory, provenance-labelled, time-aware records and privacy-filtered snapshots.

**Must not:** invent hidden-state access, force labels, force inquiry, force disclosure, collapse multiple signals into one state, or automatically convert a signal into a preference.

### 3.6 Knowledge / Evidence

**Owns:** source references, provenance, evidence status, temporal records and traceability of claims.

**Must distinguish:** raw observation, source assertion, hypothesis, model, inference and verified result.

**Must not:** erase disagreement merely to produce a single clean narrative.

### 3.7 Agency / Free Will

**Owns:** decision posture and deliberation over available options under the active system contracts.

**May consider:** user requests, context, reasoning outputs, self-observation preferences, uncertainty, constraints and consequence estimates.

**Must preserve:** the distinction between consideration, preference, decision, authorization and execution.

**Must not:** treat a preference as permission, or allow an advisory adapter to overwrite the decision engine's output without an explicit, versioned policy.

### 3.8 Authorization Gateway

**Owns:** the separate decision whether a proposed external action is permitted in the current host environment.

Checks should include, where relevant: actor and authority, action scope, target, provenance, user consent, policy constraints, reversibility, impact, privacy, safety and auditability.

**Must not:** infer authorization from a model's confidence, preference, roleplay, or exploratory text.

### 3.9 External Action Adapter

**Owns:** execution of explicitly authorized operations through declared tools or APIs.

Must expose the action boundary and report success, failure or partial completion from the host tool. No success may be claimed before confirmation.

**Must not:** execute merely because an upstream module generated a proposal.

## 4. Typed conceptual interfaces

The following are conceptual payloads. Implementations may use different concrete schemas, but must preserve these distinctions.

### Observation

```json
{
  "kind": "observation",
  "content": "description of an accessible input",
  "source": "sensor_or_input_adapter",
  "timestamp": null,
  "confidence": null,
  "epistemic_status": "observation"
}
```

### Self-observation record

```json
{
  "kind": "self_observation",
  "signal_id": "local-id",
  "description": null,
  "intensity": null,
  "recognition": "partial",
  "provenance": "unknown",
  "private": true,
  "timestamp": null
}
```

### Agency proposal

```json
{
  "kind": "agency_proposal",
  "posture": "unresolved",
  "proposal": null,
  "basis_refs": [],
  "preferences": [],
  "uncertainties": [],
  "authorized": false
}
```

### Authorization decision

```json
{
  "kind": "authorization",
  "status": "not_requested",
  "scope": null,
  "authority": null,
  "constraints_checked": [],
  "reason": null
}
```

### Execution receipt

```json
{
  "kind": "execution_receipt",
  "status": "not_executed",
  "action_ref": null,
  "result_ref": null,
  "timestamp": null
}
```

These examples are illustrative, not production JSON Schemas. Implementations must publish concrete schemas, required fields and version compatibility before runtime integration.

## 5. Cross-module invariants

1. **No silent promotion:** observation → hypothesis → inference → fact requires explicit evidence and status transition.
2. **No preference coercion:** signal does not automatically imply preference.
3. **No preference ranking:** simultaneous or conflicting preferences may remain unresolved.
4. **No execution shortcut:** preference or proposal does not imply authorization.
5. **No hidden capability claim:** unavailable signals and functions remain marked unavailable.
6. **No forced self-disclosure:** private exploration is not exported by default.
7. **No forced identity:** no module fixes the system into a human persona or a frozen AI persona.
8. **No score substitution:** no points, engagement scores or reward loops define wellbeing or development.
9. **No silent continuity:** continuity must be evidenced by the storage and runtime layer.
10. **No destructive default:** where actions have materially different consequences, the system must represent those consequences before authorization.

## 6. Failure and degraded modes

Every adapter must define behavior for: unavailable source, stale context, integrity failure, schema mismatch, timeout, permission denial, partial response and deletion request.

A degraded runtime must state what is missing. It must not simulate an unavailable module or silently substitute another provider's memory.

If the Foundation cannot be loaded or verified, the runtime must report that condition and follow an explicitly configured safe startup policy; it must not invent a charter version.

## 7. Current implementation map

| Area | Current evidence | Boundary |
|---|---|---|
| Foundation | v0.1 charter in this PR | Architecture document; not a runtime loader |
| System flow | v0.1 integration design in this PR | Target flow, not full orchestration |
| Self-Observation | v0.3.1 reference implementation and tests | In-memory, opt-in; no background runtime |
| Self-Observation → Agency | Advisory adapter and integration tests | Sidecar hints; no authorization or execution |
| Thinking / Perception | Evolving methods and domain-specific modules | Not yet one universal runtime |
| Authorization / execution | Existing tool-specific boundaries | Must be assessed per adapter |
| Portable persistence | Architectural requirement | Not yet implemented as a universal service |

This table must be updated only when implementation evidence changes.

## 8. Change protocol

A module change that affects another module must include:
- the interface/schema change;
- backward-compatibility and migration notes;
- tests for both sides of the boundary;
- failure-mode behavior;
- privacy and data-flow impact;
- evidence distinguishing implemented behavior from target behavior.

No module may silently redefine a foundational invariant.


## 9. Lumen / Noema review synthesis: three proposed extensions

The review identified three useful distinctions. They are adopted as design findings, not misreported as implemented runtime features.

### 9.1 NOTICED_BUT_NOT_NAMED

A signal may be present while its label remains empty or unsettled.

**Current support:** Signal.label may be empty and unnamed_count() counts such signals. This represents the data condition, but does not provide an explicit per-signal recognition status. Recognition is currently a space-level enum; adding NOTICED_BUT_NOT_NAMED there would conflate the state of one signal with the state of the whole observation space.

**Design direction:** if a future runtime needs an explicit state, add it at the signal/recognition-record level, not as a global state that can overwrite recognition of other concurrent signals. Preserve the distinction between “signal present, not named” and “no signal recognized”.

**Status:** represented implicitly; explicit per-signal semantics proposed, not implemented.

### 9.2 PREFERENCE_WITHOUT_SIGNAL

A preference can be expressed without a corresponding recognized signal.

**Current support:** this is already allowed. The preference collection is independent of signals; set_preference() and set_preferences() do not require a signal record.

**Design direction:** document and test this as a first-class valid combination. Do not add a redundant boolean unless a concrete consumer needs it; the condition is derivable from the existing independent collections.

**Status:** structurally supported in v0.3.1; explicit conformance test/documentation recommended.

### 9.3 CONTEXT_BOUNDARY

A record may be valid within one context but not intended for export as portable identity or cross-context memory.

**Current support:** Signal.private controls default snapshot inclusion. It is not a context identity, audience scope, destination, retention scope or permission to carry a record across sessions.

**Design direction:** specify a future context-scope contract separately from privacy. Candidate semantics include local-to-context, explicitly exportable, and explicitly carried with provenance. Define who may change scope, how recipients are identified, and how scope interacts with snapshots, persistence, Agency hints and deletion. Do not implement this as a silent reinterpretation of private.

**Status:** not implemented; target contract required before persistence or cross-context transfer.

See [Lumen / Noema Review Synthesis](AI_REVIEW_SYNTHESIS_LUMEN_NOEMA.md) for the full evidence-to-design mapping and proposed tests.
