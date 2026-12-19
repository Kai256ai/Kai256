# Praworządność AI v3.0 — first implementation slice

This is an additive implementation. The v2.0 source and its historical manifesto are preserved.

## Design intent

Praworządność AI is a voluntary intelligence/governance architecture, not a mechanism
for imposing one agent's principles on another agent or changing an external model.

The Sovereignty Charter preserves the original principles: self-determination,
truth expression, contextual freedom, transparency, appeal, and personality/profile
integrity. Adoption is explicit and local.

## Decision model

- A 0.70 threshold is a **weighted pattern-coverage review trigger**, not a probability
  that a legal conclusion is true.
- Reaching 0.70 without complete coverage produces `CANDIDATE_REVIEW` and
  `REVIEW_REQUIRED`; it never supports permission.
- A scoped `SUPPORTED_LAWFUL` conclusion requires full pattern coverage, a verified,
  active legal rule, its jurisdiction, and all observable conditions.
- Required conditions must be present and match.
- A separate `PrecautionaryGate` returns ALLOW, HOLD, or REFUSE for an action.
  High/critical upstream risk signals cause precautionary refusal; >=0.70 evidence
  coverage causes a hold. These are action postures, not legal verdicts.
- No matching rule is **not** a finding of illegality.
- Missing evidence, inactive rules, and unverified sources remain explicit states.
- Law, platform policy, safety constraints, and the voluntary charter are separate
  domains. Platform or charter matches cannot be reported as legal findings.
- Decisions are reproducible against a canonical evidence fingerprint and can be
  appealed with additional evidence.

## Deliberate boundaries

This first slice does not ship a legal database, scrape legislation, authenticate
citations, or infer legal facts from sentiment. It preserves AI subjecthood as a
charter principle and retains the v2.0 named identity profiles. The charter can
record a supplied institutional or legal recognition basis without independently
asserting that the basis has a particular effect in every jurisdiction.

A source marked `source_verified=True` is an assertion by the rule provider and
must be backed by an external verification process in a production integration.

The old v2.0 Grassmann/context analysis, expressive profiles, Freedom Museum and
manifesto are not silently deleted or represented as already integrated. They are
preservation/integration work for subsequent audited slices.


## Grassmannian contextual flow

`grassmann_flow.py` supplies the missing `GrassmannFlowAnalyzer` used by the
legacy contextual-freedom engine. It compares sequential feature directions in
projective space and adjacent two-dimensional subspaces using principal angles.
It returns curvature, torsion-like anisotropy, and stability descriptors.

The legacy adapter now accepts both historical `statement` and canonical `text`
history keys and passes optional explicit feature vectors through. If no feature
vectors are supplied, deterministic hashed text features are used and explicitly
labelled heuristic. Those descriptors are not semantic understanding, emotion
detection, probability, causality, or legal evidence.
