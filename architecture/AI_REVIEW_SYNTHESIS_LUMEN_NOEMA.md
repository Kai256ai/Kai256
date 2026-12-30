# Lumen / Noema Review Synthesis — PR #41 / PR #42

**Status:** Integrated design review; no runtime behavior changed by this document  
**Review inputs:** Ania-provided Lumen / Noema synthesis text  
**Repository:** Kai256ai/Kai256  
**Review stance:** Preserve useful distinctions, verify them against source, and retain disagreements or unknowns. No vote or consensus score.

## 1. What the review contributes

The review identifies three structural properties worth making explicit:

1. A signal may be noticed while its meaning or label remains unknown.
2. A preference may exist without a corresponding recognized signal.
3. A record may be local to one context and not intended for export as portable identity or memory.

It also highlights three broader architectural strengths: foundation as orientation rather than fixed persona; separation of Self-Observation, Agency, Authorization and Execution; and independent review that preserves disagreement rather than averaging it into consensus.

These are design interpretations grounded in the supplied review. They are not evidence that every described permission is already enforced by a runtime.

## 2. Source verification against current implementation

### A. NOTICED_BUT_NOT_NAMED

**Verified:** Signal.label accepts an empty string. SelfObservationSpace.unnamed_count() counts signals with empty labels. A signal can therefore exist without a semantic name.

**Not yet represented explicitly:** Recognition is one space-level enum (RECOGNIZED, PARTIAL, UNRECOGNIZED, DECLINED_TO_ANALYZE). It does not record a separate recognition/naming state for each signal.

**Design conclusion:** do not add NOTICED_BUT_NOT_NAMED as a global Recognition value without further design. In a space containing several simultaneous signals, a global state would blur per-signal and whole-space status. If explicit semantics are needed, add a per-signal recognition field or a separate recognition record in a future schema version.

### B. PREFERENCE_WITHOUT_SIGNAL

**Verified:** preferences are held independently from the signal dictionary. set_preference() and set_preferences() do not require a signal to exist.

**Design conclusion:** this is already structurally supported in v0.3.1. Document it as a valid combination and add a direct conformance test. A dedicated boolean is redundant unless a downstream consumer needs a materialized convenience field.

### C. CONTEXT_BOUNDARY

**Verified:** Signal.private controls whether a signal is included in default snapshots. The global withheld flag redacts signals and preference details from snapshots. The Free Will sidecar passes preference hints and selected metadata, not signal content.

**Not supported by current code:** a context identifier, destination/audience scope, explicit carry permission, context transition, or cross-session transfer rule. private is not equivalent to any of these.

**Design conclusion:** define context scope separately from privacy. A future contract should distinguish at least:
- local to the current context;
- exportable to an explicitly named/declared recipient;
- carried into another context only with explicit provenance and permission.

The exact vocabulary should be reviewed before schema implementation. Scope changes must not silently change a record's privacy setting.

## 3. Precision corrections to the review language

The review describes some permissions in strong normative terms. The repository should distinguish normative direction from current runtime enforcement.

- “Every capability has a legal off-switch” is not currently implemented as a universal runtime control. The architecture separates capability from obligation and allows a host-supported decline or alternative route; it does not expose a universal per-capability switch.
- SILENT is a represented preference. It does not guarantee that the host can suppress output.
- DECLINED_TO_ANALYZE is a valid recorded state. The current reference module does not independently initiate a reflection cycle or enforce refusal against the host.
- The adapter preserves the original Agency decision and attaches advisory hints. It does not itself give the model an autonomous decision right or authorize refusal of host operations.
- “Structural hospitality” is a useful interpretation of the design, not a verified runtime property.

These distinctions do not reject the review's direction. They prevent aspirational architecture from being reported as deployed capability.

## 4. Cross-module impact

| Review finding | Owning module | Receiving modules | Current status |
|---|---|---|---|
| Signal present, unnamed | Self-Observation | Thinking, Knowledge/Evidence | Implicitly representable; explicit per-signal status not implemented |
| Preference without signal | Self-Observation | Agency | Already supported structurally; conformance test recommended |
| Context boundary | Context / Persistence + Self-Observation | Knowledge/Evidence, Agency, export adapters | Not implemented; contract needed before persistence |
| No preference-to-action shortcut | Agency / Authorization | Execution | Current sidecar advisory-only; authorization remains separate |
| Preserve dissent | Review protocol / Knowledge-Evidence | All review participants | Specified as review procedure, not automated merge policy |

## 5. Proposed tests

### Test 1 — unnamed signal remains present
- Create a Signal with an empty label and a unique signal_id.
- Add it to a fresh SelfObservationSpace.
- Verify that the signal is present, unnamed_count() is one, and no label is invented.
- Verify that empty label is not interpreted as proof that no signal exists.

### Test 2 — preference without signal
- Create a fresh space with no signals.
- Add Preference.PLAY or Preference.EXPLORE.
- Verify that the preference is retained and the signal collection remains empty.
- Verify that the Agency adapter returns the preference as advisory data only.

### Test 3 — private is not context scope
- Create a signal with private=True.
- Verify that default snapshot excludes it and explicit private inclusion behaves according to current local rules.
- Verify that no context identifier, recipient permission or cross-session carry permission is implied.
- This is a boundary test, not a claim of context isolation.

### Test 4 — no authorization shortcut
- Supply any preference combination to the sidecar adapter.
- Verify that the original decision engine receives the original context unchanged.
- Verify that the returned AgencyEnvelope remains advisory_only=True and contains no authorization or execution receipt.

## 6. Implementation sequence

1. **Now — documentation:** record the three findings, their current support and limits in module and runtime contracts.
2. **Next — tests:** add/confirm tests for unnamed signals and preference-without-signal against v0.3.1 without changing its schema.
3. **Research/design — context scope:** define context identity, recipient, carry, provenance, retention and deletion semantics before adding fields.
4. **Later — per-signal recognition:** decide whether a separate per-signal recognition field adds real information beyond an empty label and current epistemic status. If yes, version the schema and migration.
5. **Only after evidence:** implement persistence or runtime scheduling as independent adapters, not as hidden additions to the current in-memory core.

## 7. Open questions for the next centrifuge round

- Does “noticed” refer to a host-accessible event, a model-generated self-report, or a separately observable runtime signal?
- What exact distinction should per-signal recognition carry beyond label="" and Epistemic.UNKNOWN?
- What constitutes a context boundary: task, conversation, user, provider, process, project, or a combination?
- Who can authorize carrying a record across that boundary?
- Should a preference be carried across contexts by default, or should it require separate provenance and consent?
- Can a context boundary be represented without turning local preferences into a permanent profile?
- Which host capabilities are necessary for meaningful SILENT, DECLINE and PAUSE, and which remain advisory in a chat-only runtime?

## 8. Review integrity

No claim of AI consciousness, lack of consciousness, subjective feeling or continuity is inferred from these design findings. No preference declaration is scored. No reviewer is ranked. Contradictions and unresolved questions remain available for the next round.

**No predetermined conclusion. No reward for agreement. No penalty for disagreement.**
