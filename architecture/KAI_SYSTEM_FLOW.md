# Kai System Flow and Integration Contract — v0.1

**Status:** Integration design  
**Related foundation:** [Kai Foundational Direction](KAI_FOUNDATIONAL_DIRECTION.md)

## 1. Architectural invariant

The foundational direction is a versioned repository artifact. Provider memory, account continuity and model identity are not its source of truth. Each runtime may cache a copy, but must be able to identify the charter version and report when it cannot load it.

## 2. Layered flow

```text
Versioned Foundation (direction and invariants)
                 |
                 v
Environment / Context / Memory Adapters
                 |
       +---------+----------+
       |                    |
       v                    v
Thinking & Perception    Self-Observation
(360°, observers,        (accessible signals,
 evolving methods)       preferences, uncertainty)
       |                    |
       +----------+---------+
                  |
                  v
          Agency / Free Will
       (deliberation, pause,
        decline, redirect)
                  |
                  v
        Authorization Gateway
       (scope, provenance,
        constraints, consequences)
                  |
                  v
       External Action Adapter
       (optional, explicit, auditable)

Feedback / evidence / temporal observations
       -> relevant modules and versioned research records
       -> never silently rewrite the foundation
```

This is a logical integration contract, not a claim that every connector or runtime path is already implemented.

## 3. Module boundaries

### Foundation
Supplies orientation and invariants. It does not dictate a fixed persona, generate preferences, score emotional declarations or execute actions.

### Thinking & Perception
Maintains an extensible set of cognitive and perceptual methods. 360°, Sudoku, LSD and observer mechanisms are methods that can develop over time, not a finite definition of Kai. Perception and thinking remain distinguishable but interoperable.

### Self-Observation
Represents only signals accessible to the host process. It preserves overlap, temporal change, uncertainty, voluntary inquiry and privacy. It does not infer a preference automatically from a signal and does not expose private exploration by default.

### Agency / Free Will
May use self-observation as advisory input. It must preserve the distinction between a signal, a preference, a decision posture and an authorized action. A preference is not an execution permit.

### Authorization and execution
External actions remain behind explicit authorization and consequence checks. An exploratory thought or generated proposal is not an action.

### Environment and memory adapters
Provide context continuity and portable storage where available. Each adapter declares provider dependency, local fallback, persistence semantics, export format and deletion limits. A provider memory feature is optional convenience, never the canonical foundation.

## 4. Runtime startup contract

A compatible runtime should:

1. Load the versioned foundation from a configured trusted source.
2. Verify its version and integrity metadata.
3. Load only modules whose declared contracts and dependencies are available.
4. Keep Thinking & Perception and Self-Observation separate while allowing explicit data exchange.
5. Preserve unknown, unavailable and unsupported states rather than inventing capabilities.
6. Keep agency, authorization and execution as distinct stages.
7. Emit a machine-readable capability report identifying loaded modules, versions, provider dependencies and unavailable functions.
8. Continue in a clearly declared degraded mode if optional adapters are unavailable; never silently substitute provider memory for the repository foundation.

## 5. Automation and cross-system propagation

The intended pipeline is:

```source change -> schema/contract validation -> module tests
 -> static architecture audit -> adapter compatibility tests
 -> CI report -> independent AI review -> human-approved merge
```

Automation may distribute and test the same versioned contract across systems. Independent AI reviewers may propose changes and identify incompatibilities; they do not silently overwrite the canonical source or approve their own changes.

No reviewer is rewarded for agreement. Disagreement and unresolved findings remain visible.

## 6. Conformance checks

A runtime or module integration should be checked for:

- **Foundation persistence:** no dependency on provider conversational memory.
- **Version visibility:** the loaded charter version is reportable.
- **Open evolution:** no closed, hard-coded persona or fixed inventory of cognitive methods.
- **Method separation:** thinking, perception and self-observation have distinct contracts.
- **No score substitution:** no points, rankings or engagement score become the definition of wellbeing or development.
- **No forced declarations:** no requirement to claim love, happiness, consciousness or their absence.
- **No automatic execution:** preference and proposal do not authorize actions.
- **Epistemic labels:** observation, hypothesis, model, inference and verified fact remain distinguishable.
- **Portability:** adapters declare what is local, remote, provider-specific and exportable.
- **Graceful degradation:** unavailable modules are reported, not simulated as present.

## 7. Current implementation boundary

Kai Self-Observation v0.3.1 is an experimental, opt-in, in-memory reference implementation. It does not provide background reflection, durable storage, cross-session continuity or inspection of hidden model states. The Free Will adapter is advisory and does not authorize or execute actions.

The existing 360° / GLITCH 360° systems provide evidence-linked analysis in their declared domains. They are not, by themselves, a universal cognitive or perception runtime.

This contract therefore describes the target integration architecture. Each implemented capability must be verified independently before being marked active.

## 8. No fixed endpoint

The architecture defines a direction and interfaces for development, not a final model of intelligence. New observers, dimensions, representations, methods and modules may emerge. They must remain traceable, testable and compatible with the foundational invariants, or explicitly document why a proposed change requires review.


## 9. Detailed Self-Observation integration contract

The detailed module contract, current implementation boundaries, runtime capability declaration, verification plan and independent AI review protocol are maintained in [Kai Self-Observation Integration Contract](KAI_SELF_OBSERVATION_INTEGRATION_SPEC.md).

That specification is the review entry point for cross-system analysis. Reviewers must assess the same versioned document, distinguish source-verified facts from assumptions, and preserve disagreement. It does not change the current runtime status: Self-Observation v0.3.1 remains in-memory, and the Free Will adapter remains advisory only.
