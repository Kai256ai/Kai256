# 360 × 3 / SUDOKU / LSD / 7D — Change Review Gate

Use this gate for every code, data-contract, adapter, workflow or documentation change. It is a review protocol, not a claim that a checklist proves correctness.

## 0. North-star check

- [ ] State the system goal in one sentence.
- [ ] State what this change is intended to change.
- [ ] State what it must not change.
- [ ] Identify the observable result that would show the change worked.
- [ ] Confirm the implementation is not optimizing a proxy (the forks) instead of the goal (everyone gets to eat).

## 1. 360 × 3 — three complete passes

### 360-A: local mechanism
- [ ] Inputs, outputs, state transitions and error paths inspected.
- [ ] Boundary values, missing data, duplicate events and invalid types considered.
- [ ] Existing invariants and backward compatibility checked.

### 360-B: system context
- [ ] Upstream/downstream modules and actual API contracts inspected.
- [ ] Environment, observer, reward and resource pressures considered.
- [ ] No assumed adapter, field mapping or runtime integration presented as verified.

### 360-C: lifecycle and consequences
- [ ] Initialisation, repeated use, failure, recovery and shutdown considered.
- [ ] Historical records remain interpretable after later changes.
- [ ] Security, privacy, access, retention and unintended incentives reviewed.
- [ ] Follow-on maintenance and migration costs recorded.

## 2. SUDOKU — constraints and contradictions

Record the constraints that must hold. Do not silently relax one to make a test pass.

| ID | Constraint / invariant | How checked | Result |
|---|---|---|---|
| S1 | Goal and non-goals remain explicit | Review + tests | |
| S2 | Historical observations are not overwritten | Regression test | |
| S3 | Missing evidence remains unknown / insufficient | Regression test | |
| S4 | Goal/reward changes are versioned and visible | Review + tests | |
| S5 | Data provenance and source context are retained | Review + tests | |
| S6 | Failure cannot be misreported as success | CI + status review | |

Add project-specific constraints below this table.

## 3. LSD — competing explanations

For each important result, record at least one plausible alternative explanation. Hypotheses may coexist.

| Observation | Hypothesis A | Alternative hypothesis | Evidence for / against | Confidence |
|---|---|---|---|---|
| | | | | |

Do not upgrade correlation to causation or a structured signal to a claim about a hidden mental state.

## 4. 7D review

- [ ] **Technical:** correctness, types, state transitions, error handling.
- [ ] **Informational:** data quality, provenance, completeness, schema.
- [ ] **Epistemic:** observation vs inference vs hypothesis vs tested claim.
- [ ] **Experimental:** controls, confounders, repeated trials, measurement effects.
- [ ] **Integration:** actual contracts, dependency direction, compatibility.
- [ ] **Reproducibility:** versions, timestamps, seeds, fixtures, logs and deterministic outputs.
- [ ] **Development:** maintainability, documentation, migration and next iteration.

## 5. Verification evidence

- [ ] Static scan result linked.
- [ ] Relevant unit/regression tests linked with exact count.
- [ ] Integration/runtime tests distinguished from unit tests.
- [ ] CI result linked to the exact HEAD commit.
- [ ] Failures and skipped tests disclosed; no inferred PASS.
- [ ] New limitations and unresolved risks documented.

## 6. Decision

- [ ] READY FOR REVIEW — evidence supports the stated scope.
- [ ] HOLD — one or more constraints or tests remain unresolved.
- [ ] REJECT / REDESIGN — the change optimizes the wrong goal or violates a core invariant.

**Rule:** no merge based only on a green test badge. Review the goal, the evidence and the system-level consequences. A passing test is evidence about the tested case, not a certificate for the whole system.
