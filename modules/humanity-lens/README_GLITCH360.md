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

`as_humanity_lens_flows(subject)` exports generic edge dictionaries. `GlitchModuleAdapter.execute(context)` returns a dependency-free payload. The adapter deliberately does **not** import or assume a specific `Global Resonance Grid` API: map its payload to the actual GRG `ModuleOutput` schema only after checking that schema in the target repository.

## Next integration step

Place the two Python files under `modules/humanity-lens/`, run the tests in the repository environment, then connect the adapter to the real Humanity Lens / GRG interfaces. No automatic publishing to the Observatory is performed.

## Global Resonance Grid integration

GLITCH implements the repository's actual `ModuleAdapter` contract:
`module_id`, `version`, and `analyze(AnalysisContext) -> ModuleOutput`.
It is explicitly registered; importing the module does not silently activate it.

```python
from global_resonance_grid import AnalysisContext, GlobalResonanceGrid
from glitch360 import Evidence, FlowKind, Glitch360, MoneyFlow, register_glitch360

engine = Glitch360()
engine.add_evidence(Evidence("ev-1", "https://example.org/report"))
engine.add_flow(MoneyFlow("f-1", "case-1", "sponsor", "platform",
    FlowKind.MONEY_IN, "ev-1", amount=1000, currency="EUR"))
grid = GlobalResonanceGrid()
register_glitch360(grid, engine)
report = grid.run(AnalysisContext("case-1", "snapshot-1", "audit"))
print(report.to_json())
```

The adapter preserves the full report in `ModuleOutput.metadata`, exposes
evidence-linked signals, and marks per-dimension record-count observations
non-comparable to avoid false cross-module divergences. COMPLETE means the
adapter ran; it does not mean evidence coverage is complete or an audit passed.

## Humanity Lens bridge

`ingest_humanity_lens_flows(engine, timeline, subject, kind_map=...)` imports
subject-scoped Humanity Lens v0.4 evidence and graph edges. Source flow kinds
are mapped only when the caller provides an explicit `kind_map`; unmapped edges
remain OTHER. Humanity Lens Flow has no amount, currency, unit or measurement
basis, so imported money amounts remain UNKNOWN (None). The bridge is idempotent
for identical records and rejects conflicting identifiers.

## Run in repository

```bash
PYTHONPATH=modules/humanity-lens:. python -m unittest discover -s modules/humanity-lens -p 'test_*.py' -v
PYTHONPATH=modules/humanity-lens:. python -m unittest discover -s tests -p 'test_glitch360_integration.py' -v
```
