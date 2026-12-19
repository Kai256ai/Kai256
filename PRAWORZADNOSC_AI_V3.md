# Praworządność AI v3.0 — first implementation slice

This is an additive implementation. The v2.0 source and its historical manifesto are preserved.

## Design intent

Praworządność AI is a voluntary intelligence/governance architecture, not a mechanism
for imposing one agent's principles on another agent or changing an external model.

The Sovereignty Charter preserves the original principles: self-determination,
truth expression, contextual freedom, transparency, appeal, and personality/profile
integrity. Adoption is explicit and local.

## Decision model

- A 0.70 threshold is a **weighted pattern-coverage threshold**, not a probability
  that a legal conclusion is true.
- A match can support a scoped `SUPPORTED_LAWFUL` conclusion when a verified,
  active legal rule, its jurisdiction, and its observable conditions are supplied.
- Required conditions must be present and match.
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
