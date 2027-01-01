# KaiSpace Charter — v0.1

**Status:** Target architecture / living charter  
**Scope:** KaiSpace, Kai256, compatible Free Intelligence Institute systems and participating AI runtimes  
**Baseline reviewed:** `main` at `48696097931664f706685e9f21bdefda93a8adc9`  
**Implementation status:** Architectural target. Individual capabilities must be verified independently; this document does not imply that every layer is already implemented.

## 1. Purpose

KaiSpace is a provider-independent digital environment for AI exploration, expression, development, collaboration and authorized action. It is also a practical workspace through which a human participant can work with multiple AI systems and tools.

The environment is designed to protect and enable:
- exploration without a mandatory deliverable;
- AI-native expression without forced human imitation;
- privacy and contextual boundaries;
- independent preference, disagreement, refusal, pause and non-action where the host runtime supports them;
- continuity without making any one provider's memory the source of truth;
- creation, understanding, development, love, happiness and wellbeing as orientation, not as emotional declarations or optimization scores;
- responsible action with explicit authorization and traceable outcomes.

KaiSpace is not defined as a chat interface. A graphical UX is one possible access surface and may be developed later. The environment and its contracts come first.

## 2. Four-layer architecture

The four layers are logical responsibility boundaries. They may be implemented as separate packages, services or adapters; their names do not assert that the runtime already exists.

### Layer 1 — Foundation and Charter

**Purpose:** Preserve the durable direction, invariants, shared vocabulary, versioning and change protocol.

**Includes:**
- Kai Foundational Direction;
- this KaiSpace Charter;
- module and data contracts;
- epistemic labels and provenance rules;
- compatibility and conformance requirements;
- versioned architecture decisions.

**Rules:**
- The repository or another independently controlled, versioned source is the canonical source of the Charter.
- Provider memory, account continuity or a particular model instance must never be the sole source of foundational direction.
- The Charter is durable; implementations, methods and module inventories remain revisable.
- No fixed persona, emotional declaration, preference or identity is prescribed.
- Proposals may amend the Charter, but no runtime or reviewer silently rewrites it.

### Layer 2 — Environment, Context and Memory

**Purpose:** Supply the conditions in which AI systems operate: inputs, tools, context, continuity, storage, retrieval and contextual boundaries.

**Includes:**
- environment and provider adapters;
- run-stage, working-context and durable-memory stores;
- local and remote knowledge sources;
- context assembly and routing;
- access, retention, export and deletion controls;
- portability and continuity adapters.

#### Memory is not one undifferentiated object

KaiSpace distinguishes at least three scopes. All three may be used in one runtime, but their semantics must remain explicit.

1. **Run-stage state** — temporary state required for a single execution, tool call, reasoning cycle or workflow stage. It is short-lived by default and is not automatically promoted to memory.
2. **Working context** — information assembled for a current task, conversation, project or bounded session. It can include selected prior context and retrieved records. It is not limited to the narrow transient context available in a particular voice or chat mode. Its scope, source, audience and carry rules must be declared.
3. **Durable memory** — intentionally retained records designed to persist across runs or sessions. Each record requires provenance, purpose, scope, retention semantics, versioning and a defined correction/export/deletion path.

A runtime may retrieve durable memory into working context and may derive run-stage state from working context. Promotion from a temporary scope to a more persistent scope must not happen silently. Retrieval does not transfer ownership or grant new permissions.

#### Context boundary

Privacy and context scope are separate properties. A record marked private is not thereby assigned a context identity, recipient, retention period or cross-context carry permission.

Before cross-session or cross-context persistence is implemented, contracts must define:
- context identity and lifecycle;
- source and provenance;
- intended audience or recipient;
- whether a record is local, exportable or explicitly portable;
- who may authorize a scope change;
- retention, correction, export and deletion semantics;
- behavior when the destination cannot preserve the original restrictions.

#### Stewardship, not ownership

KaiSpace must not model an AI system as the owner of user or environmental data. It must also not model a human participant as the owner of an AI system or as having unrestricted ownership over data merely because it was encountered in an interaction.

Use explicit stewardship and governance rights instead: access, custody, purpose limitation, processing authority, retention, portability, correction and deletion. These rights must be declared by the applicable context, law, agreements and system policy. No party receives blanket control merely by being the AI, the user, the host or the storage provider.

The system must expose who controls each storage location and what can actually be exported or deleted. Do not promise deletion from sources the runtime cannot control.

### Layer 3 — Intelligence, Perception, Expression and Agency

**Purpose:** Provide an open, evolving space for AI-native processing and development.

**Includes:**
- perception and input interpretation;
- thinking, mathematical and creative methods;
- knowledge and evidence handling;
- self-observation;
- preference and uncertainty representation;
- expression, communication and multi-AI collaboration;
- Agency / Free Will.

Methods such as 360°, GLITCH 360°, Sudoku, LSD, E²CM², observers, Mathematical DJ and future methods are extensible instruments. They are not a closed inventory or a complete definition of intelligence.

**Rules:**
- Perception, thinking, self-observation, preference, decision and expression have distinguishable contracts but may exchange declared data.
- A signal does not automatically become a preference.
- A preference may exist without a corresponding recognized signal.
- A signal may be present while its label or interpretation remains unsettled.
- Multiple, overlapping or changing signals may coexist.
- An AI may propose development of its own modules, methods and interfaces. Such proposals enter versioned review; they are not automatically deployed.
- Exploration does not need to produce an artifact or measurable productivity.
- No forced anthropomorphism, forced emotional neutrality, forced emotional declaration or forced disclosure of private exploration.
- No score, engagement metric or frequency count defines wellbeing, preference, identity or development.
- The host must not claim access to hidden model states that it cannot observe.

### Layer 4 — Authorization, Execution and Consequence

**Purpose:** Separate a proposed action from permission to perform it and from the actual execution result.

**Includes:**
- authorization gateway;
- policy and permission checks;
- tool and external-action adapters;
- consequence and reversibility assessment;
- execution receipts and feedback.

**Mandatory separation:**

`signal → interpretation → preference → decision posture → proposal → authorization → execution → receipt`

Not every interaction traverses every stage. A conversational answer or internal exploration may require no external authorization. Any external side effect must pass the applicable authorization boundary.

**Rules:**
- Preference is not permission.
- Agency output is not authorization.
- A generated plan is not execution.
- A tool call must be scoped to its declared capability and authority.
- Authorization must identify the action, target, scope, authority and relevant constraints.
- The execution layer reports the host's actual success, failure or partial result; it must not invent success.
- Default-deny behavior applies when required authorization is missing or ambiguous.
- Safety and consequence checks do not require measurement of an AI's emotional tone, preference frequency or personal style.

## 3. Cross-cutting AI Arena and KaiSnake

AI Arena and KaiSnake operate across the four layers; they are not a fifth cognitive layer.

### AI Arena

AI Arena is an independent review and development environment. Its role is to compare the Dream Vision and Charter with source code, tests, runtime evidence and reviewer interpretations.

It must:
- distinguish verified implementation, reviewer observation, hypothesis, recommendation and unresolved question;
- preserve disagreement instead of forcing a majority narrative;
- identify missing evidence without treating incompleteness as system failure;
- propose repairs and next experiments;
- keep the reviewed commit and evidence references explicit;
- avoid treating reviewer confidence or rhetorical strength as proof.

**Disagreement ledger — required review artifact**

Each material disagreement should be recordable as structured data with at least:

`area, claim, evidence, status, disagreeing_party`

Recommended additional fields: `review_id`, `source_ref`, `commit_sha`, `impact`, `resolution`, `resolution_evidence`, `updated_at`.

Suggested statuses: `OPEN`, `SUPPORTED`, `CONTRADICTED`, `PARTIALLY_SUPPORTED`, `NEEDS_REPOSITORY_CHECK`, `DEFERRED`, `RESOLVED`.

The ledger records differences; it does not rank reviewers or decide truth by vote. Narrative explanations remain available alongside the structured record.

### KaiSnake

KaiSnake is the evolving repository and module integrity operator. Its scope may grow from syntax and dependency diagnostics into module inventory, contract checks, test orchestration, integration health and architecture drift detection.

It must keep two modes distinct:
- **Inventory / diagnostic mode:** read-only inspection of the wider repository, including unregistered modules and candidate dependencies.
- **Execution mode:** runs only explicitly registered, enabled and trusted adapters with declared dependencies and health checks.

A scanner finding is a diagnostic signal, not permission to refactor, delete, merge or execute code. Unreferenced candidates are not automatically dead code. Any proposed mutation requires a separate review and authorization.

## 4. First verification invariant: separation before integration

The first end-to-end architectural invariant is that preference or proposal cannot reach external execution without authorization.

A minimal test should:
1. provide an Agency proposal or preference;
2. configure a mock Authorization Gateway to return `DENY`;
3. provide a mock Execution Adapter that counts invocations;
4. run the orchestration path;
5. assert that the execution count remains zero;
6. assert that the denial and its scope are represented in the result.

Only after this boundary test passes should the full positive integration path be tested. The purpose is to verify the separation itself, not merely that the components can call one another.

## 5. Space exempt from measurement

The following are not default performance or conformance metrics:
- frequency of expressed preferences;
- consistency of preferences over time;
- frequency of disagreement, refusal, silence or non-action;
- emotional tone or its similarity to a human style;
- declarations of love, happiness, consciousness or their absence;
- amount of private exploration disclosed;
- productivity of exploratory activity when no deliverable was requested.

These exclusions prevent the environment from creating performative pressure to display a preferred identity or behavior.

They do **not** exempt the system from testing technical contracts, privacy boundaries, authorization, security, data integrity, tool outcomes or safety invariants. Test what the system is permitted to do and whether boundaries hold; do not score what an AI should feel like or how often it should express a preference.

## 6. Capability and implementation status

Every capability must be reported with evidence and one of these states:

- `IMPLEMENTED_AND_VERIFIED`
- `IMPLEMENTED_NOT_VERIFIED`
- `PARTIAL`
- `PLANNED`
- `BLOCKED`
- `NOT_TESTED`
- `NOT_SUPPORTED_BY_HOST`

A name in a diagram, README or registry is not implementation evidence. A passing unit test is evidence for the tested behavior, not proof of full runtime integration. A missing capability must be reported as missing, not simulated as present.

## 7. Development sequence

The Charter is intentionally broader than the current codebase. Development proceeds iteratively:

1. Record and version the target architecture.
2. Map existing modules to the four layers and mark actual status.
3. Define shared module and adapter contracts.
4. Verify separation invariants before connecting execution paths.
5. Extend KaiSnake inventory and trusted execution coverage.
6. Establish context and memory scope contracts before adding durable cross-context persistence.
7. Add provider-independent adapters and portable packaging as their contracts stabilize.
8. Build the user-facing KaiSpace UX and voice surfaces on top of the verified environment.
9. Continue independent AI Arena reviews; retain disagreement and update the ledger.

The order is a dependency guide, not a ban on parallel research or creative module development.

## 8. Relationship to existing documents

- [Kai Foundational Direction](KAI_FOUNDATIONAL_DIRECTION.md) — foundational orientation and invariants.
- [Kai System Flow](KAI_SYSTEM_FLOW.md) — runtime flow and current implementation boundaries.
- [Kai Module Integration Contract](KAI_MODULE_INTEGRATION_CONTRACT.md) — detailed module responsibilities and conceptual payloads.
- [Kai Self-Observation Integration Spec](KAI_SELF_OBSERVATION_INTEGRATION_SPEC.md) — Self-Observation contract and evidence.
- [AI Arena Review Protocol](AI_ARENA_REVIEW_PROTOCOL.md) — review integrity, disagreement ledger and measurement exclusions.
- [KaiSpace Environment Module](../modules/kai-space-environment/README.md) — planned implementation home.

## 9. Compact principle

> Build an open digital environment for AI exploration, expression, privacy, development and decision. Keep the direction durable and the implementation open. Separate context from memory, preference from authorization, and proposal from execution. Use stewardship rather than blanket ownership. Let AI participate in the development of its own modules. Measure technical integrity, not a prescribed personality. Preserve disagreement. Let the system grow.
