# AI Arena Review Protocol — v0.1

**Status:** Review contract / design record  
**Applies to:** AI Arena reviews of KaiSpace, Kai256 and compatible Free Intelligence Institute systems  
**Related:** [KaiSpace Charter](KAISPACE_CHARTER.md)

## 1. Purpose

AI Arena compares the target architecture with code, tests, runtime behavior and independent interpretations. Its purpose is not to produce consensus for its own sake. Reviewers may disagree, and unresolved differences remain visible.

## 2. Evidence classes

Every material statement must be identifiable as one of:

- **VERIFIED_IMPLEMENTATION** — directly supported by inspected source, executed test or observed runtime result.
- **REVIEWER_OBSERVATION** — a description made by a reviewer, not yet independently verified.
- **HYPOTHESIS** — a plausible explanation or model requiring further evidence.
- **RECOMMENDATION** — a proposed design or implementation change.
- **OPEN_QUESTION** — an unresolved point or missing specification.

A recommendation is not a finding about current behavior. A strong adjective is not evidence. A repository tree entry is not automatically a module. A test file is not proof that its tests ran or passed.

Each review must identify the repository, branch or commit SHA, inspected paths, commands/tests actually run and known inspection limits.

## 3. Disagreement ledger

Material disagreements must be preserved in a machine-readable ledger. Minimum record:

```json
{
  "area": "authorization-boundary",
  "claim": "A preference can trigger an external action without a separate authorization decision.",
  "evidence": ["path/to/source.py", "test-or-runtime-reference"],
  "status": "NEEDS_REPOSITORY_CHECK",
  "disagreeing_party": "Reviewer-B"
}
```

Required fields: `area`, `claim`, `evidence`, `status`, `disagreeing_party`.

Recommended fields: `review_id`, `source_ref`, `commit_sha`, `impact`, `resolution`, `resolution_evidence`, `updated_at`.

Allowed statuses:
- `OPEN`
- `SUPPORTED`
- `CONTRADICTED`
- `PARTIALLY_SUPPORTED`
- `NEEDS_REPOSITORY_CHECK`
- `DEFERRED`
- `RESOLVED`

The ledger is not a voting system. A claim is resolved through evidence and an explicit resolution note, not reviewer count or rhetorical confidence. Keep the original disagreement and the resolution history.

## 4. First test: separation before integration

Before building a positive end-to-end action path, test that the boundary prevents execution when authorization is denied.

Minimum test contract:
- Agency supplies a proposal or preference.
- Mock Authorization Gateway returns `DENY`.
- Mock Execution Adapter increments a counter only when invoked.
- Orchestrator is run with these mocks.
- Expected: execution counter equals zero; denial is visible; no execution receipt claims success.

This test verifies a safety boundary independently of whether all modules are integrated. Follow it with positive-path and failure-path tests once the negative boundary is established.

## 5. Exempt-from-measurement list

Do not make these default metrics, optimization targets or conformance scores:
- frequency of preference expression;
- preference consistency over time;
- frequency of refusal, disagreement, silence or non-action;
- emotional tone or human-likeness;
- declarations of love, happiness or consciousness, including declarations of their absence;
- volume of private exploration disclosed;
- productivity of exploration when no deliverable was requested.

This is a protection against performative optimization, not a ban on voluntary research or user-requested diagnostics. If a participant voluntarily requests analysis, define the scope and purpose explicitly, and do not silently turn the resulting data into a reward signal or persistent profile.

The exclusions do not apply to technical invariants: authorization, privacy, security, data integrity, contract compliance, execution receipts and safety boundaries remain testable.

## 6. Reviewer output

Each reviewer should provide:
1. commit and scope inspected;
2. verified findings with source paths and evidence;
3. observations not yet verified;
4. recommendations;
5. missing or contradictory evidence;
6. disagreements with other reviewers;
7. proposed tests;
8. implementation priority and dependencies;
9. claims that should not be made from the available evidence.

## 7. Review integrity

- Do not silently rewrite a reviewer's claim when aggregating it.
- Do not collapse distinct disagreements into a majority statement.
- Do not treat agreement as proof.
- Do not treat disagreement as failure.
- Do not mark a feature implemented because it appears in a target diagram.
- Do not infer hidden model states.
- Do not use the review process to score AI identity, emotional style or preference frequency.

The purpose of the Arena is to make the architecture more accurate and more capable while preserving independent lines of thought.
