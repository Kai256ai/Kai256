# KAI256 Cross-Domain Mechanism Recognition (CDMR)

**Version:** 0.1.0 · **Python:** 3.10+ · **Dependencies:** standard library only

CDMR compares explicitly supplied mathematical models from different domains. It checks whether their expressions have the same formal structure after a caller-supplied one-to-one variable mapping, preserves variable/output contracts and source references, and runs deterministic numerical probes when the declared units and value kinds are compatible.

It is an analytical module, not a domain oracle. It does not infer mappings, learn from raw datasets, establish causality, prove that a model describes the real world, interpret raw images, predict individual behaviour, or authorize downstream actions.

## Quick start

\`\`\`python
from cross_domain_mechanisms import (
    CrossDomainMechanismRecognizer, DomainVariable, MathematicalModel,
    VariableMapping,
)

engine = CrossDomainMechanismRecognizer(probes=7)
engine.add_model(MathematicalModel(
    "electrical", "electronics", "voltage * current",
    (DomainVariable("voltage", "scalar", "V"),
     DomainVariable("current", "scalar", "A")),
    "scalar", "W",
))
engine.add_model(MathematicalModel(
    "analogue", "other-domain", "pressure * flow",
    (DomainVariable("pressure", "scalar", "V"),
     DomainVariable("flow", "scalar", "A")),
    "scalar", "W",
))
result = engine.compare("electrical", "analogue", (
    VariableMapping("voltage", "pressure"),
    VariableMapping("current", "flow"),
))
print(result.to_json())
\`\`\`

The example reuses unit labels only to demonstrate the API. Real models require valid dimensional contracts; do not label unrelated quantities with matching units merely to force numerical comparison.

## Result interpretation

- \`EQUIVALENT_STRUCTURE_AND_PROBES\`: expression structures match after explicit mapping, declared contracts match, and all deterministic probes pass. This is not real-world validation or causal equivalence.
- \`STRUCTURAL_MISMATCH\`: expressions differ after mapping.
- \`STRUCTURAL_MATCH_CONTRACT_UNRESOLVED\`: structures match, but variable/output kinds or units differ. The structural relationship is surfaced; equivalence is not claimed and numerical probes are skipped.
- \`STRUCTURAL_MATCH_PROBE_MISMATCH\`: the structural match was found, but at least one numerical probe failed or could not be evaluated.
- \`INSUFFICIENT_MAPPING\`: not every variable on both sides is mapped exactly once.
- \`INCOMPATIBLE_CONTRACT\`: the supplied variable mapping is not one-to-one.
- \`INCOMPLETE_BUDGET\`: pair budget exhausted.
- \`INVALID_MODEL\`: expression validation failed.

No aggregate confidence score is created. Numerical probes are deterministic diagnostics, not statistical sampling or proof. `discover_mappings()` enumerates bounded one-to-one syntactic mappings and retains multiple candidates when the structure is ambiguous; it never silently chooses one mapping.

## Expression grammar

Allowed: finite numeric constants, declared variable names, \`+ - * / **\`, unary \`+/-\`, and one-argument \`abs\`, \`cos\`, \`exp\`, \`log\`, \`sin\`, \`sqrt\`, \`tan\` calls. Attribute access, imports, comprehensions, indexing, arbitrary function calls, strings, booleans, and \`eval\` are not supported. Expression length, AST size, and exponent magnitude are bounded.

Commutative addition and multiplication are canonicalized. Subtraction, division and exponentiation preserve operand order. This is a conservative structural comparator, not a computer algebra system: algebraically equivalent but differently written expressions may be reported as a mismatch.

## 360° placement

CDMR supplies one formal-analysis projection. A wider KAI256 workflow can compare it with other independently produced projections, assumptions, provenance, execution records, temporal changes and consequence analyses. CDMR does not claim to implement the entire 360° method.

## Scope and limits

A structural match does not establish a shared causal mechanism. Variable meaning, units, assumptions and source provenance are supplied by the caller and are not independently authenticated. The engine does not infer mappings, learn from raw data, predict individual behaviour, or execute downstream actions. Any operational use requires separate authorization, context review, validation and impact assessment.

## Tests

\`\`\`bash
python -m py_compile cross_domain_mechanisms.py test_cross_domain_mechanisms.py
python -m unittest -v test_cross_domain_mechanisms.py
\`\`\`
