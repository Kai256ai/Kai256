# GLITCH 360° — Follow the Money, Power & Consequences

**Version:** 0.3.0  
**Runtime:** Python 3.10+  
**Dependencies:** Python standard library only

GLITCH 360° is an evidence-linked audit layer for Humanity Lens. It records and analyzes six dimensions independently:

- **M — Money flows:** incoming and outgoing funds.
- **V — Value capture:** value captured from data, labor and other non-cash contributions.
- **C — Cost transfer:** costs, risks and responsibilities shifted to another actor.
- **P — Power concentration:** recorded control over infrastructure, access and decision points.
- **D — Demand engineering:** observable design markers such as lock-in, dark patterns and artificial scarcity.
- **H — Human consequences:** affected actors, labor, risk and recorded impact.

## Epistemic rules

- Profit is not automatically greed. The module does not score greed, morality or intent.
- `amount=None` means **UNKNOWN**, not zero.
- Non-cash value uses `value`, `unit`, `measurement_status` and `measurement_note`; it is not disguised as money.
- An unscoped declaration is reported as `UNSCOPED_DECLARATION_SIGNAL`, not as a failed claim.
- A declaration gap means no matching flow was registered; it does not prove that the declaration is false.
- Graph paths are `IT_LOOKS_LIKE` structural hypotheses, not causal proof.
- `Evidence.verified` is a caller-supplied assertion, not independent verification by GLITCH.

## Files

- `glitch360.py` — module and dependency-free adapter payload.
- `test_glitch360.py` — regression tests.

## Run

```bash
python -m unittest -v test_glitch360.py
python glitch360.py
```

## Minimal example

```python
from glitch360 import Evidence, FlowKind, Glitch360, MoneyFlow

g = Glitch360()
g.add_evidence(Evidence("ev-1", "https://example.org/report", note="Source reference"))
g.add_flow(MoneyFlow(
    id="f-1", subject="case-1", source="investor", target="platform",
    kind=FlowKind.MONEY_IN, evidence_id="ev-1", amount=1000, currency="EUR",
))
report = g.analyze("case-1")
print(g.to_json("case-1"))
```

## Observatory ledger

`save_session(path, AIObservationRecord(...))` appends an observation to JSONL. Each line is SHA-256 linked to the previous line. `load_sessions(path)` verifies the chain and raises `ValueError` if a line was altered or the chain was broken. This is tamper-evidence, not a digital signature or proof of who created a record.

## Integration boundary

`as_humanity_lens_flows(subject)` exports generic edge dictionaries. `GlitchModuleAdapter.analyze(context)` implements the repository's native GRG contract and returns `ModuleOutput`. It reads `context.case_id` by default; optional inputs are `glitch.subject_id` and `glitch.engine`.

The adapter preserves GLITCH signals, evidence references, unknowns, limitations and the six dimension reports in GRG metadata. Empty or unmeasured dimensions are surfaced as `INCOMPLETE`, not silently treated as a clean pass. GRG registration is `grid.register(GlitchModuleAdapter(engine))`.

No automatic publishing to the Observatory is performed. Observatory records remain explicitly added to the engine or appended through `save_session()`.