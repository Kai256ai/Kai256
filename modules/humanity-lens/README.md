# KAI256 — Human Variable / Humanity Lens v0.4.0

Model-independent Python Zero reference core. Python 3.10+, standard library only.

## What / why
Keep human participants, operational AI capabilities and consequences visible in Declaration–Execution analysis. Apply identical evidence standards to all parties, including the auditor. Development & Growth is a design objective, not an automatically certified outcome.

## How
Register evidence references, typed observations, participant contributions and directed flows. Define scoped Boolean predicates with Claim; the caller must establish that declaration and execution refer to the same proposition, participant, measurement context and deadline. A declaration's participant is the affected participant, not necessarily its author. Evidence verification is supplied by the caller. Analyze returns claim-specific NO, CONSISTENT or INSUFFICIENT_VISIBILITY, signals, a nonaggregated consequence vector and two-edge graph hypotheses (IT_LOOKS_LIKE). No moral or legal verdict, motive inference or automatic external action.

Seven stages are supported; current comparison rules cover declaration/immediate and baseline/immediate. Other stages are recorded and may be required for coverage, but do not yet have dedicated comparison rules. Perspective is a viewpoint, not proof of subjective experience. Missing data is unknown. A local NO does not imply system-wide failure. Empty contribution lists do not establish absence of costs or benefits.

## GRG integration
grg_adapter.py exposes the existing HumanityTimeline through the Global Resonance Grid contract. It receives the configured timeline and Claim objects through AnalysisContext.inputs:

- humanity.timeline: HumanityTimeline instance
- humanity.claims: sequence of scoped Claim instances
- humanity.subject: optional subject identifier; defaults to case_id

The adapter preserves the complete Humanity Lens report in ModuleOutput metadata, maps claim results to scoped GRG observations, maps Humanity Lens signals to GRG signal records, and carries evidence references forward. INSUFFICIENT_VISIBILITY remains epistemically UNKNOWN. Other claim verdicts are marked INTERPRETATION; they are not source authentication or global truth judgments.

Run the Humanity Lens integration tests from the repository root:

\`\`\`sh
python -m unittest discover -s tests -p 'test_humanity_lens_grg_adapter.py' -v
\`\`\`

## AI as a system-wide framing participant
AI is not represented only by its model, provider, infrastructure, compute cost or permissions. Its outputs also participate in and can reshape the system. Analyses should therefore capture response framing as observable system behavior: ordering and salience of information, qualification and omission, procedural or corporate framing, asymmetry in how comparable actors are described, and downstream effects on access, reputation, trust or collaboration opportunities. The response itself is an artifact with provenance and context; its framing is not automatically neutral merely because it follows a policy or procedure. Record the observable output and its effects separately from hypotheses about why it was produced.

## AI response framing
`ai_response_framing.py` defines structured records for an AI output, model/provider, context, audience, ordered response items, salience, qualifications, explicit baseline differences and documented downstream effects. `AIResponseFramingAdapter` forwards these records into GRG without inferring motive or truth. Salience and order are caller-supplied; omissions are only recorded against an explicit comparison baseline. Arbitrary raw AI text is not automatically parsed.

## Integration boundary
Humanity Lens, AI Glasses and HunterPiggy have separate GRG adapters. AI Response Framing is an additional structured input adapter. `pigi_grg_presentation_adapter.py` consumes a serialized `GlobalReport` and creates a read-only PIGI view model; it is not a PIGI UI/runtime integration and does not add scores, rankings or verdicts.

Verification flags are supplied by the caller, not independently authenticated. Use authorized, minimized evidence references; caller is responsible for access control, retention, provenance authentication and predicate normalization. Graph search is quadratic and only suitable for small cases. No persistence or tamper-proof storage. No automatic self-observation beyond supplied observations. No arbitrary numerical or natural-language predicate comparison.
