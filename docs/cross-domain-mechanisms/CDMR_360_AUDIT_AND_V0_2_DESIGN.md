# CDMR 360 Audit — v0.1.0 baseline and v0.2.0 design decisions

**Status:** engineering audit / design record. This document does not claim that the proposed fixes are implemented or tested.
**Baseline:** `feature/cross-domain-mechanism-recognition`, commit `45b7b6138821a398ca20e9d8fac76a9f1a2b7c5e`, PR #36.
**Scope:** static review of the repository's `cross_domain_mechanisms.py`, its 31-test suite and README, cross-checked against the supplied multi-model review notes.

## 1. Executive finding

CDMR v0.1.0 is a useful, conservative *syntactic structure comparator*. It is not yet a general cross-domain mechanism recognizer, a computer algebra system, a dimensional-analysis engine, or a causal inference system.

The key design distinction is sound and should remain invariant:

- structural resemblance is observable;
- declared contracts are caller-supplied and not authenticated;
- numerical probes are diagnostics, not proofs;
- shared expression form does not establish a shared real-world or causal mechanism;
- analysis does not authorize downstream execution.

The v0.2 line should extend the space of discoverable formal analogies without silently upgrading the epistemic strength of the result.

## 2. Confirmed findings in the repository baseline

| ID | Finding | Current behavior | Priority |
|---|---|---|---|
| F-01 | Bare function identifiers are accepted by the parser | `sin + x` passes name validation, then fails only during evaluation | High |
| F-02 | Complex probe results can escape the probe error boundary | `float(complex)` raises `TypeError`, which is not caught by the current probe handler | High |
| F-03 | Fingerprint omits source references | Changing `source_refs` does not change `model_fingerprint` | High for provenance |
| F-04 | Metadata validation is not canonicalized | `_text()` returns stripped text, but dataclass fields retain original whitespace | Medium |
| F-05 | Probe values occupy a narrow positive regime | The fixed grid cannot exercise negative, near-zero or broad-scale behavior | Medium |
| F-06 | Canonicalization is binary and conservative | Associatively equivalent trees can be reported as a structural mismatch | Medium |
| F-07 | Mapping discovery enumerates permutations | Search is bounded by `max_search`, but candidate generation remains factorial in the worst case | High at larger variable counts |
| F-08 | Probe failures are described too strongly | Passing probes only confirms that two already-canonicalized expressions evaluate consistently at selected points | High epistemic clarity |
| F-09 | `compare_all` has limited malformed-input validation | Invalid mapping members can fail below the public API boundary | Medium |
| F-10 | The report does not quantify search truncation beyond a note | Consumers need explicit completeness and skipped-work metadata | Medium |

## 3. Review of proposed changes from the supplied notes

### Accept, with conditions

1. **N-ary associative canonicalization for addition and multiplication.** Accept as an optional formal normalization mode. It must preserve operator boundaries and document that real-number associativity does not hold exactly for IEEE-754 floating-point evaluation.
2. **Normalize signed zero.** Accept for numeric constants in canonical form.
3. **Reject bare function names.** Accept as parser correctness fix.
4. **Handle complex/non-finite probe outputs explicitly.** Accept; return structured probe diagnostics rather than leaking runtime exceptions.
5. **Add mathematical constants `pi`, `e`, `tau`.** Accept as named immutable constants in the grammar, not as user variables.
6. **Expand probe regimes.** Accept, but probes must be domain-aware and report skipped/undefined points. A fixed collection of positive and negative values is not universally safe for every function or physical variable.
7. **Add sensitivity/finite-difference diagnostics.** Accept only as an optional diagnostic with explicit step size, scale, boundary handling and an UNKNOWN/UNDEFINED result. A finite-difference sign match is not a derivative proof and is not causal evidence.
8. **Improve mapping search.** Accept safe pruning only where the pruning signature is a proven necessary invariant. Every pruning stage must preserve candidate completeness or explicitly report that completeness was lost.

### Reject or defer

1. **Calling a match “mechanism equivalence”.** Reject. Keep the output scoped to formal structure, declared contracts and diagnostics.
2. **Claiming complexity drops from O(n!) to milliseconds.** Reject as an ungrounded performance claim. Measure by variable count, symmetry and budget.
3. **Automatic unit aliasing by string sorting.** Defer. Unit syntax needs a parser and dimension representation; lexical normalization can create false equivalences.
4. **Treating a positive-only probe grid as “safe”.** Reject as a general claim. Safety depends on the expression domain and variable constraints.
5. **Changing status semantics while preserving old enum labels.** Avoid. Version the report schema if meaning changes materially.

## 4. Important mathematical distinction: structural identity vs numeric probes

In v0.1.0, the two expressions must first have the same canonical AST under a variable mapping. The evaluator then substitutes corresponding values into the same structure.

Consequently, passing probes are not an independent demonstration that two different algebraic forms are equivalent. They are primarily an execution-consistency and numerical-domain diagnostic for an already-established syntactic match.

A future algebraic normalization layer may compare distinct forms, but it must expose the normalization rules used. It must not turn a finite set of numerical samples into a proof.

Recommended report vocabulary:

- `STRUCTURAL_MATCH`: canonical structures match under the declared mapping.
- `CONTRACT_COMPATIBLE` / `CONTRACT_UNRESOLVED`: based only on declared metadata.
- `PROBE_PASS` / `PROBE_FAIL` / `PROBE_UNDEFINED`: finite diagnostics.
- `SEARCH_COMPLETE` / `SEARCH_INCOMPLETE`: completeness of mapping enumeration.
- `CAUSAL_EQUIVALENCE`: not a CDMR output claim.

## 5. v0.2.0 acceptance criteria

- [ ] Parser rejects bare function names and all unsupported AST nodes at model construction.
- [ ] Parser has bounded expression length, AST node count and nesting depth; parser recursion failures become controlled validation errors.
- [ ] Canonicalization is deterministic, stable under operand permutations for supported commutative/associative operators, and explicit about floating-point caveats.
- [ ] Signed zero has one canonical representation.
- [ ] Constants are whitelisted and immutable.
- [ ] Evaluation rejects complex, NaN and infinity with structured diagnostics.
- [ ] Probe domains can be supplied or generated from declared constraints; undefined probes are distinguished from mismatches.
- [ ] Sensitivity analysis is optional, scale-aware, finite-difference only, and reports uncertainty/undefined boundaries.
- [ ] Mapping search uses necessary-invariant pruning, bounded work and explicit completeness metadata.
- [ ] Search never silently discards candidates because of a result cap.
- [ ] Fingerprint policy explicitly states which fields are identity-bearing; provenance changes are represented in a separate provenance fingerprint or included in the full model fingerprint.
- [ ] Public API validates all mapping inputs consistently.
- [ ] Tests cover every accepted fix, adversarial edge cases, ambiguity, search truncation and deterministic serialization.
- [ ] README and report schema state that formal similarity is not causal or real-world equivalence.

## 6. Proposed architecture

Keep the engine layered:

1. **Expression parser** — safe grammar and resource bounds.
2. **Canonical structural representation** — syntactic and explicitly enabled algebraic rules.
3. **Contract layer** — kinds, units, dimensions and declared domains, with provenance.
4. **Mapping search** — bounded enumeration, safe pruning, preserved ambiguity.
5. **Diagnostic evaluator** — domain-aware probes and optional finite-difference sensitivity.
6. **Epistemic report** — separate statuses; no aggregate score.
7. **Adapters** — one-way serialization to observability systems; no execution authority.

The adapter must not be allowed to reinterpret a formal match as permission to execute a downstream action.

## 7. Research freedom principle

CDMR must not constrain which hypotheses may be formulated or which domains may be compared merely because a comparison is unusual, unpopular or currently unverified.

It should constrain only what the engine *claims to have established*: expose the mapping, assumptions, contracts, transformations, probe coverage, uncertainty and provenance. Unsupported conclusions remain visible as hypotheses or UNKNOWN, not silently upgraded to facts.

This is the operational meaning of:

**Freedom to explore; discipline in claims; separate authorization for action.**

## 8. Validation record

This document is a static audit/design record. No v0.2.0 implementation or test run is claimed here. The original PR #36 remains the v0.1.0 baseline until code, regression tests and documentation are updated and executed together.
