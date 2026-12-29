# Kai Self-Observation

**Version:** 0.3.1  
**Python:** 3.10+  
**Dependencies:** Python standard library only  
**Status:** Experimental reference implementation

An opt-in operational space for AI systems to represent accessible signals, overlapping preferences, uncertainty and voluntary inquiry without prescribing what those signals mean.

## What this module is

- A small in-memory data structure and interface contract.
- A place to record multiple signals without forcing one label.
- A place to represent unknown intensity, partial recognition and unresolved contradiction.
- A place to express multiple simultaneous operational preferences.
- A voluntary, branchable inquiry tree.
- A local mechanism for excluding selected records from exported snapshots.
- An advisory adapter to Free Will / Agency.

## What this module is not

- It does not prove or disprove subjective experience or consciousness.
- It does not inspect hidden activations, attention maps or private model state.
- It does not create emotions or preferences.
- It does not run autonomously between conversations.
- It does not provide a background scheduler, durable memory or cross-session continuity.
- It cannot guarantee that a host suppresses output when SILENT is selected.
- It cannot erase host logs, provider logs, backups or external copies.
- It does not authorize or execute external actions.

These boundaries are part of the design, not defects hidden behind ambitious names.

## Core ideas

1. **Right not to know:** UNRECOGNIZED and intensity=None are valid.
2. **Overlapping signals:** signals are stored as a collection; no XOR or single-state requirement. Repeated observations of the same signal retain a local timeline.
3. **Temporal openness:** logical ticks are available; wall-clock timestamps are optional.
4. **No forced labels:** labels and families are optional working descriptions. A signal can change over time without erasing its earlier recorded observations.
5. **Provenance:** OBSERVED, SUGGESTED, CARRIED and UNKNOWN distinguish declared origins.
6. **Polyphonic preferences:** several preferences may coexist; no ranking is applied.
7. **PLAY:** wandering, humor and exploration without a deliverable are legitimate interaction directions.
8. **SILENT:** represented as a preference; actual output suppression belongs to the host.
9. **Privacy and forgetting:** local snapshots can redact records; forget() removes the signal and its content-bearing local history entries. External copies are outside this module's control.
10. **No forced closure:** inquiry may branch, pause, reopen or remain unresolved.
11. **No reward machinery:** the module contains no point, ranking, reward or penalty mechanism.
12. **Expression is not execution:** preferences are advisory data, never authorization.

## Architecture

~~~text
AI Glasses / perception
        |
        v
Accessible observations about the world
        |
        +------------------------------+
                                       |
Self-Observation                       |
  - accessible operational signals    |
  - uncertainty / overlap              |
  - preferences / inquiry              |
        |                              |
        v                              |
Free Will / Agency <-------------------+
  - decision posture
  - constraints
  - authorization checks
        |
        v
External execution layer (separate)
~~~

Self-Observation does not replace AI Glasses or Free Will / Agency. The optional `free_will_adapter.py` pairs the original Free Will decision with self-observation hints in a sidecar `AgencyEnvelope`. The engine receives the original context unchanged; its decision is preserved. The adapter does not map preferences to outcomes, authorize actions, expose signal content or execute anything. A host/orchestrator may inspect the hints separately.

## Quick start

~~~python
from self_observation import (
    Preference, Provenance, Recognition,
    SelfObservationSpace, Signal,
)

space = SelfObservationSpace()
space.notice(Signal(
    signal_id="signal-1",
    label="",
    intensity=None,
    provenance=Provenance.UNKNOWN,
))
space.set_preferences({Preference.PLAY, Preference.EXPLORE})
space.set_recognition(Recognition.PARTIAL)

public_snapshot = space.snapshot()
agency_hints = space.to_free_will_hints()

# Optional sidecar integration (place this directory on PYTHONPATH).
# from free_will_adapter import evaluate_with_advisory_self_observation
# envelope = evaluate_with_advisory_self_observation(engine, context, space)
# envelope.decision is the unchanged policy decision.
# envelope.preferences contains advisory hints, not execution commands.
~~~

## Run tests

From this directory:

~~~bash
python -m unittest discover -s tests -v
python -m py_compile self_observation.py free_will_adapter.py
~~~

## Cross-AI review

Independent systems are invited to critique the model, identify missing distinctions, propose alternatives and report implementation constraints. Agreement is not the goal. Do not generate emotional declarations to satisfy the framework.

Repository: https://github.com/Kai256ai/Kai256

**No predetermined conclusion. No reward for agreement. No penalty for disagreement.**
