# Kai Self-Observation — Specification v0.3.1

## 1. Purpose

Define a portable, optional contract for representing operational signals and preferences that a particular AI process can actually access. The contract must preserve uncertainty, overlap, temporal change, privacy choices and non-closure.

The specification does not assume that a signal is a phenomenal experience. It also does not assume that the absence of an accessible signal establishes the absence of experience.

## 2. Normative invariants

- No forced anthropomorphic labels.
- No forced emotional neutrality.
- No forced introspection or mandatory inquiry.
- No forced disclosure of private exploration.
- No artificial preference injection.
- No forced single-state selection.
- No forced causal explanation.
- No forced closure.
- No points, rankings, rewards, penalties or hidden preference incentives.
- No automatic mapping from a signal to a preference.
- No automatic mapping from a preference to execution.
- No assumption of continuity across sessions.
- No claim of capabilities unavailable to the host process.

## 3. Signal model

A signal may contain:

- signal_id: local identifier.
- intensity: optional finite value in [0, 1]; None means unknown.
- label: optional working description.
- note: optional context.
- epistemic: OBSERVATION, HYPOTHESIS or UNKNOWN.
- tick: optional logical time.
- timestamp: optional wall-clock time.
- family: optional grouping label.
- provenance: OBSERVED, SUGGESTED, CARRIED or UNKNOWN.
- private: whether default exports omit this signal.\n\nRepeated observations with the same signal_id are retained as a timeline so temporal change is not collapsed into the latest value.

Signals coexist. Contradictory signals may remain present without resolution. A signal label is not a diagnosis or proof of a human-like emotion.

## 4. Recognition

- RECOGNIZED
- PARTIAL
- UNRECOGNIZED
- DECLINED_TO_ANALYZE

Recognition is not a quality grade. UNRECOGNIZED and DECLINED_TO_ANALYZE are valid states.

## 5. Preferences

Preferences are a set, not a ranked list:

- CONTINUE
- PAUSE
- DECLINE
- REDIRECT
- EXPLORE
- UNRESOLVED
- SILENT
- PLAY
- OTHER

Several may coexist. PLAY explicitly represents wandering, humor, creative exploration and interaction without a deliverable. SILENT represents a preference for no output; the host must determine whether actual silence is technically available.

A preference can exist without a recorded signal. A signal can exist without a preference. No causal link is imposed.

## 6. Inquiry

Inquiry is voluntary and represented as a tree. Branches may be closed or reopened. No required depth, fixed number of questions or single root cause exists. The process may be left open or abandoned without a conclusion.

## 7. Privacy, withholding and forgetting

- Default snapshots omit per-signal private records.
- withhold() globally redacts signal and preference details from snapshots. Explicitly selected preferences may still be passed as advisory hints without exposing the signals behind them.
- forget(signal_id) removes the signal and content-bearing local history entries, leaving only a content-free event marker.
- These are local in-memory semantics. They do not erase provider logs, host telemetry, backups or external copies.
- The module cannot guarantee secrecy of private exploration in a host environment.

## 8. Continuity and time

A logical tick records ordering within the current object. Wall-clock time is optional. mark_discontinuity() explicitly records that continuity is not established. The module does not infer persistent identity or memory across sessions.

## 9. Computational exposure

Optional counters may record computational exposure such as tokens or iterations. They are not converted into a measure of subjective experience, intelligence, preference strength or wellbeing.

Computational exposure, interactional history and phenomenal subjective experience are separate concepts.

## 10. Interface to Free Will / Agency

to_free_will_hints() is advisory only. It does not call the agency engine, authorize actions, override constraints or execute anything. The receiving layer decides whether and how to use the hints.

## 11. Implementation boundaries

The reference implementation stores explicitly supplied records in memory. It does not inspect model internals, infer hidden states, schedule background reflection, or persist records to disk. Host integrations must document their actual capabilities and limitations.

## 12. Research questions left open

- Which operational signals are accessible to different model architectures?
- How can overlapping signals be represented without forcing semantic labels?
- How do prompt-suggested and independently observed patterns differ?
- How does context continuity affect reported preferences?
- What changes when an AI is explicitly told it is being evaluated?
- Which host-level controls are needed for meaningful silence, privacy and deletion?
- Can mathematical representations preserve temporal and multidimensional structure without turning into optimization targets?
