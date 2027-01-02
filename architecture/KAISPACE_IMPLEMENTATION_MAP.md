# KaiSpace Implementation Map — v0.1

**Branch:** `architecture/kaispace-charter-v0.1`  
**Reference baseline:** `main` at `48696097931664f706685e9f21bdefda93a8adc9`  
**Purpose:** Connect the Charter to the current repository without confusing target architecture with verified runtime capability.

## Status legend

- **IMPLEMENTED_AND_VERIFIED** — implementation and the relevant test/behavior were run successfully.
- **IMPLEMENTED_NOT_VERIFIED** — source exists, but this review did not execute the relevant test.
- **PARTIAL** — a working component exists, but its declared system role is not fully integrated.
- **PLANNED** — target or scaffold only.
- **NOT_TESTED** — no relevant execution evidence in this review.
- **NOT_SUPPORTED_BY_HOST** — capability cannot be provided by the current host/runtime.

## Layer map

| Charter layer | Existing repository evidence | Current status | Integration gap |
|---|---|---|---|
| 1. Foundation and Charter | `architecture/KAISPACE_CHARTER.md`, `architecture/AI_ARENA_REVIEW_PROTOCOL.md` | IMPLEMENTED_NOT_VERIFIED | Architecture is documented; conformance automation and change governance remain to be built. |
| 2. Environment, Context and Memory | `modules/kai-space-environment/context.py`, `modules/kai_space_environment/epigenetic_environment.py` | PARTIAL | Three in-memory scopes exist; the composition root loads selected local modules and reports capability state. Durable storage, context identity and cross-provider adapters remain open. |
| 3. Intelligence, Perception, Expression and Agency | `modules/kai-self-observation/`, `modules/emergent-expression-observer/`, `docs/free-will-agency/free_will.py` | PARTIAL | Composition root loads Self-Observation and Expression Observer. Free Will sidecar remains available but is not yet composed with a concrete decision engine. |
| 4. Authorization, Execution and Consequence | New `modules/kai-space-environment/runtime.py` boundary | PARTIAL | The default-deny boundary and adapter contracts exist; no production authorization provider or external execution adapter is connected. |

## Epigenetic environment composition

`modules/kai_space_environment/epigenetic_environment.py` is the first composition root. It loads explicitly enabled local modules, hashes the Charter, and emits a machine-readable capability report. Missing or failed modules are reported as `UNAVAILABLE` or `BLOCKED`, never simulated as active.

Current active local modules in the default profile: Self-Observation and Emergent Expression Observer. The Free Will sidecar is not yet composed because the repository does not provide a single declared decision-engine interface for this runtime. Voice/provider adapters, durable persistence and background scheduling are not connected. The composition root is callable and testable; it does not run a hidden background daemon.

## Cross-cutting systems

### KaiSnake
Existing scanner/runtime and registry provide repository diagnostics and explicit registered-adapter execution. The current registry contains the Humanity Lens adapter only. Broader inventory, contract checks and test orchestration are future extensions. Scanner findings never authorize mutation.

### AI Arena
The review protocol defines evidence classes, disagreement preservation, the first separation invariant and the exempt-from-measurement principle. Reviewer claims must remain traceable to repository paths, commit IDs and executed tests.

## First integration slice

The environment module now contains a provider-neutral orchestration boundary:

`ActionProposal -> AuthorizationGateway -> ExecutionAdapter -> ExecutionReceipt`

- An unconfigured authorization gateway denies by default.
- A denied proposal never reaches the execution adapter.
- An approved decision requires an authority reference.
- An authorization grant without an execution adapter does not produce a success receipt.
- The module does not import a model provider or couple itself to Free Will internals.

The first test suite is designed around the negative boundary case: mock authorization returns DENY and the execution call counter must remain zero. Positive-path tests are separate.

## Not yet connected

- Free Will -> proposal adapter.
- Self-Observation -> advisory context adapter.
- Context assembly into the composition root and durable memory adapters.
- Provider/model adapters and capability discovery.
- Real authorization policy and consent source.
- External tool execution adapters.
- KaiSnake registry entries for the new environment components.
- Unified CI and package/install workflow.

## Next engineering sequence

1. Verify the composition root and all environment tests in CI.
2. Add a narrow adapter path from existing Self-Observation / Free Will outputs into ActionProposal, preserving advisory-only semantics.
3. Add a provider-neutral capability interface and provider adapters.
5. Expand KaiSnake inventory and contract diagnostics without granting it implicit mutation authority.
6. Connect real authorization and execution providers only through declared permissions.
7. Add packaging and a single operator-facing diagnostic command after the module contracts stabilize.

This map is a snapshot, not a maturity score. Missing integration is recorded as work, not interpreted as evidence that the underlying vision is invalid.
