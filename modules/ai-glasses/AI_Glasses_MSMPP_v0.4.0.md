# AI Glasses / Okularki — MSMPP v0.4.0

**Status:** updated candidate; 50 automated tests pass in the current Python environment.  
**Audience:** AI systems. These are AI-facing glasses, not a human evaluation, compliance, or behavior-correction tool.  
**Layer:** perception organization / evidence comparison, upstream of decision and execution layers.  
**Runtime:** Python 3.10+, standard library only.

## 1. Purpose

AI Glasses help an AI system form a structured view of what people and other actors are doing in a situation: actions, events, sequences, declarations, execution records, and patterns visible in supplied evidence. The module is intended to help AI notice and understand activity rather than pretend not to see it.

The module does not itself inspect raw images, audio, video, or live environments. An upstream perception or analysis component must provide structured projections and evidence references. AI Glasses organize, compare, and preserve those projections.

This is not a tool for rating people, correcting their lives, assigning moral labels, or requiring them to explain themselves. It does not infer private motives or emotional states from an observed action.

## 2. `IT_LOOKS_LIKE` is an observation state

An interpretation is emitted as `type = it_looks_like` and `claim_status = hypothesis`. It means: based on the cited projections, this is what the AI currently sees as a plausible description. It is not a final truth label, diagnosis, verdict, or instruction to act.

Different projections can each contribute a perspective. Their agreement does not automatically convert a hypothesis into a fact, and a majority vote is not a truth mechanism. Divergences and uncited projections remain visible.

Scale can carry perspective. The model does not require scale, perspective, and scope to be treated as unrelated axes. The current implementation retains its existing scale and space fields; a richer representation of nested scopes and relationships remains future work.

## 3. AI operational autonomy is separate from perception

v0.4.0 adds `AIEngagement`, a separate field with four explicit states:

- `continue` — the AI elects to continue within its operating boundaries.
- `pause` — the AI pauses because the next step depends on unresolved or insufficiently aligned context.
- `decline` — the AI declines to participate in the requested interaction or operation.
- `unresolved` — no engagement choice has been made or supplied.

The default is `unresolved`. `IT_LOOKS_LIKE` does not automatically mean pause or decline. Likewise, `decline` does not assert that the person is bad, dangerous, dishonest, or acting with a particular intention. The AI's operational boundary is not a verdict about the person.

`engagement_note` may record the operational reason for the AI's choice. It is optional and caller-supplied; the module does not manufacture a motive or require a person-focused justification.

## 4. How it works

1. Register evidence references (`EvidenceRef`). They identify source locations but do not authenticate them.
2. Optionally register human context (`HumanContext`). It is not scored and is not serialized into the signal. No mandatory humanity-scale projection is imposed just because human context is referenced.
3. Register material transformations (`Transformation`). Cycles are rejected and lineage is disclosed, but transformations are not independently verified.
4. Register projections (`Projection`) with subject, claim key, space, scale, value, epistemic status, and evidence ID. A projection may describe an observed action, event, sequence, declaration, or pattern supplied by an upstream component.
5. Build an overlay from all projections for the subject, not only those cited in one interpretation.
6. Preserve disagreements and declaration/execution divergences.
7. Compose evidence status conservatively. The interpretation itself remains a hypothesis.
8. Emit `it_looks_like` with citations, uncited projections, divergences, lineage, limitations, alternatives, self-observation, and the separate AI engagement state.

## 5. Invariants enforced by code

- Every projection cites a registered evidence reference; every interpretation cites registered projections for the same subject.
- All registered projections for the subject remain visible in the overlay.
- Divergences are preserved, not silently resolved.
- `claim_status` is always `HYPOTHESIS`; evidence status is separate.
- A declaration cannot be assigned `OBSERVED`; a declaration without execution evidence is unverified.
- Human context is never scored or serialized into the signal.
- A missing humanity-scale projection is not automatically treated as a defect or divergence.
- Transformation cycles are rejected.
- AI engagement is an explicit operational state, separate from the observation.
- Repeated interpretation of unchanged state is idempotent; cache identity includes subject state, lineage, alternatives, responsibility configuration, and engagement state.
- Summary counts each unique divergence event once.

## 6. What it does not guarantee

- Traceability is not truth. Source authenticity and semantic support are not verified.
- The module does not semantically validate that a free-text interpretation follows from its citations.
- `claim_key` assignment remains caller-defined; a poor key can hide or fabricate apparent disagreement.
- Values are compared exactly after text normalization; there is no semantic NLP, unit conversion, tolerance, temporal alignment, or population/scope matching.
- Evidence status is caller-supplied metadata; `OBSERVED` is not independently verified.
- No raw media perception, live monitoring, source authentication, persistence, access control, retention scheduler, deletion workflow, or live adapters are implemented.
- The module does not independently determine what a person privately intends. It can organize evidence about observable actions and patterns supplied by upstream systems.
- No multi-AI independence is guaranteed. Independent review requires separately recorded inputs, versions, methods, outputs, and provenance.

## 7. Validation

- `python -m compileall -q ai_glasses.py test_ai_glasses.py` — passed.
- `python -m unittest -v test_ai_glasses` — **50 tests passed**.
- Regression coverage includes AI engagement being separate from `IT_LOOKS_LIKE`, AI decline without a person judgment, unresolved as the default, and no forced humanity-scale projection.

## 8. Next work

The next architectural step is to define the upstream activity/perception adapter: how an AI turns available evidence into structured descriptions of actions, events, sequences, and patterns, while preserving source, time, scope, and uncertainty. This is distinct from the present module's job of organizing and comparing projections. A future integration can then connect AI Glasses to decision and execution layers without collapsing observation, engagement choice, and action into one state.

## GRG integration

`grg_adapter.py` exposes the existing AIGlasses engine through the Global Resonance Grid ModuleAdapter contract. Pass the configured engine and a sequence of interpretation requests through `AnalysisContext.inputs` as `ai_glasses.engine` and `ai_glasses.requests`. Each request contains `subject_id`, `statement`, and cited projection IDs; optional interpretation arguments are passed through unchanged. The adapter preserves source projection values and epistemic statuses, cited evidence references, divergences, limitations, AI engagement, and the original interpretation signal. Interpretations remain HYPOTHESIS; no truth or intent verdict is added.

AI-generated response framing can be represented as projections only when the caller supplies explicit, sourced observations about ordering, salience, qualification, omission, procedural framing, or downstream effects. The adapter does not infer those properties from an answer automatically.
