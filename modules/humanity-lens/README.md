# KAI256 — Human Variable / Humanity Lens v0.4.0

Model-independent Python Zero reference core. Python 3.10+, standard library only.

## What / why
Keep human participants, operational AI capabilities and consequences visible in Declaration–Execution analysis. Apply identical evidence standards to all parties, including the auditor. Development & Growth is a design objective, not an automatically certified outcome.

## How
Register evidence references, typed observations, participant contributions and directed flows. Define scoped Boolean predicates with Claim; the caller must establish that declaration and execution refer to the same proposition, participant, measurement context and deadline. A declaration's participant is the affected participant, not necessarily its author. Evidence verification is supplied by the caller. Analyze returns claim-specific NO, CONSISTENT or INSUFFICIENT_VISIBILITY, signals, a nonaggregated consequence vector and two-edge graph hypotheses (IT_LOOKS_LIKE). No moral or legal verdict, motive inference or automatic external action.

Seven stages are supported; current comparison rules cover declaration/immediate and baseline/immediate. Other stages are recorded and may be required for coverage, but do not yet have dedicated comparison rules. Perspective is a viewpoint, not proof of subjective experience. Missing data is unknown. A local NO does not imply system-wide failure. Empty contribution lists do not establish absence of costs or benefits.

## Run
```sh
python -m unittest -v
python demo.py
```

## Integration boundary
Canonical Humanity Lens core remains `modules/humanity-lens/humanity_timeline.py`. GLITCH lives beside it as `modules/humanity-lens/glitch360.py`; see `README_GLITCH360.md` for the bridge and GRG registration example. GLITCH 360° v0.3.0 now provides an explicit Humanity Lens flow bridge and a native Global Resonance Grid ModuleAdapter. The bridge preserves missing monetary values as UNKNOWN and requires explicit source-kind mappings. The GRG adapter is registered explicitly by the caller; it is not silently activated by importing the module. PIGI, Integrity and Kai Operator integrations remain separate work. Use authorized, minimized evidence references; caller is responsible for access control, retention, provenance authentication and predicate normalization. Graph search is quadratic and only suitable for small cases. No persistence or tamper-proof storage. No automatic self-observation beyond supplied observations. No arbitrary numerical or natural-language predicate comparison.