# MPPE — Multi-Projection Pattern Exploration

**Version:** 0.4.3  
**Python:** 3.10+  
**Dependencies:** Python standard library only

MPPE is an exploratory layer for comparing registered projections of two objects and traversing declared relations between objects.

Its governing rule is:

> **Show patterns; do not judge objects or people.**

MPPE reports feature-level similarities, data coverage, declared provenance, and execution limits. It does not infer intent, truth, wrongdoing, causality, independence, or statistical significance.

## 1. What it does

- Stores objects, evidence references, projections, and declared graph relations.
- Compares compatible projections channel by channel.
- Keeps feature scores separate; it does not invent an aggregate confidence score.
- Reports provenance as a declaration-level trace, not as source authentication.
- Explores graph neighborhoods with per-call budgets.
- Preserves successful feature results when another channel cannot be compared or a comparator fails.
- Emits JSON-compatible `mppe.pair.v2` and `mppe.neighborhood.v2` payloads.

## 2. Quick start

```python
from mppe import (
    EvidenceRef, MPPEConfig, MultiProjectionExplorer,
    Projection, ProjectionType,
)

engine = MultiProjectionExplorer(MPPEConfig())
engine.add_object("object_a")
engine.add_object("object_b")

engine.add_evidence(EvidenceRef("ev_a", "document", "record:a", "source_a"))
engine.add_evidence(EvidenceRef("ev_b", "document", "record:b", "source_b"))

engine.add_projection(Projection(
    "p_a_name", "object_a", "name", ProjectionType.KEYWORD,
    "blue duck", "ev_a", "label-space-v1",
))
engine.add_projection(Projection(
    "p_b_name", "object_b", "name", ProjectionType.KEYWORD,
    "blue duck", "ev_b", "label-space-v1",
))

result = engine.explore_pair("object_a", "object_b")
print(result.to_it_looks_like())
```

## 3. Pair status and signals

### Pair status

| Status | Meaning |
|---|---|
| `COMPLETE` | Every shared channel was compared; no channel-coverage gap was found. |
| `UNKNOWN` | No comparison could be made because neither side supplied a channel to compare. |
| `INCOMPLETE_DATA` | A channel was missing on one side, incompatible, or had no registered comparator. Successful feature results remain available. |
| `INCOMPLETE_BUDGET` | A configured pair or feature-comparison budget was exhausted. |
| `INCOMPLETE_ERROR` | One or more comparators raised an error or returned an invalid score. |

An incomplete status is not a negative finding. Inspect `skipped`, `features`, and `descriptive_signal`.

### Signal labels

`signal_label` is conservative: it becomes `INCOMPLETE` whenever the pair status is incomplete.

`descriptive_signal` reports only what the successfully compared features show:

- `LOOKS_LIKE` — at least one high-similarity feature.
- `SOUNDS_LIKE` — high-similarity features are phonetic-channel features only.
- `MULTI_PROJECTION_PATTERN_CANDIDATE` — the configured minimum number of distinct channels has high similarity.
- `UNCERTAIN` — comparable features exist, but none is high.
- `NO_COMPARABLE_DATA` — no feature comparison succeeded.

`MULTI_PROJECTION_PATTERN_CANDIDATE` is descriptive. Channels may be dependent, duplicated, or derived from the same underlying record. It is not independent corroboration, statistical significance, or proof.

## 4. Provenance

`origin_group` is a declared grouping supplied by the caller.

- `SHARED_EVIDENCE_RECORD` — at least one identical `evidence_id` appears on both sides.
- `SHARED_DECLARED_ORIGIN` — at least one non-empty declared origin group appears on both sides.
- `DISTINCT_DECLARED_ORIGINS` — known declared origin groups differ across sides.
- `UNKNOWN_ORIGIN` — at least one used origin is unknown and no shared record/group is established.
- `NOT_APPLICABLE` — no successful feature comparison was available.

A shared evidence record does not authenticate its source. Different origin groups do not prove independence. A common declared origin does not prove that two projections contain identical information.

## 5. Projection compatibility and comparators

Projections are compared only when `channel`, `ptype`, and `space` are compatible. Numeric projections additionally require exactly matching `unit` and `scale`.

Built-in comparators:

| Projection type | Comparator |
|---|---|
| `NUMERIC` | Overflow-safe scaled distance: `1 / (1 + abs(a-b)/scale)` |
| `KEYWORD` | NFKC/casefolded character-bigram Jaccard |
| `PHONETIC` | The same bigram comparator over a caller-supplied phonetic transcription representation |

The phonetic comparator does not perform phonetic transcription. It compares the representation supplied by the caller.

`SEMANTIC`, `COLOR`, `GEOMETRY`, `BEHAVIOR`, `TEMPORAL`, and `CUSTOM` have no default comparator. Register an explicit comparator before expecting those channels to be compared.

Custom comparators execute as ordinary trusted Python functions in-process. They are not sandboxed.

Numeric integer inputs are accepted only when exactly representable as a Python float. This prevents distinct large integers from silently collapsing to the same floating-point value. Use a dedicated Decimal/integer comparator if exact arbitrary-precision arithmetic is required.

## 6. Neighborhood traversal

`explore_neighborhood(root_id, depth)` uses breadth-first traversal and compares each distinct undirected edge at most once.

The result reports two separate dimensions:

- `traversal_complete` — whether graph traversal completed within the requested depth and configured budgets.
- `all_pair_analyses_complete` — `True` when all returned pair analyses finished as `COMPLETE` or `UNKNOWN`; `False` when any returned pair was incomplete; `None` when no pair was analysed.

The legacy `complete` property and JSON field remain as aliases for `traversal_complete`. They do **not** imply that every pair analysis had complete data.

A `depth=0` result has reason `depth_zero_no_traversal`. A root with no incident edges at positive depth has reason `no_edges_incident_to_root`.

## 7. Configuration

`MPPEConfig` exposes:

- `high_threshold`, `low_threshold`
- `min_channels_for_pattern` (integer >= 2; booleans are rejected)
- `max_objects`
- `max_relations`
- `max_projections_per_object`
- `max_pairs`
- `max_feature_comparisons`
- `max_edges_inspected`
- `max_depth`

Budgets are created per call. There is no persistent pair-result cache.

## 8. What MPPE does not claim

- Similarity scores are not probabilities.
- Low similarity does not prove absence of a relationship.
- Missing or incompatible data is not negative evidence.
- Declared origin groups do not prove source independence.
- `MULTI_PROJECTION_PATTERN_CANDIDATE` is not significance or independent corroboration.
- `UNEXPECTED` is not generated without an explicit reference/expectation model.
- `2D/3D/5D/7D` are analytical perspectives, not physical dimensions.
- Provenance checking is not mathematical reverse projection.
- No universal inverse mapping is claimed; a true reverse projection requires a separately defined inverse contract for each projection type.
- The module does not judge people, infer intent, or assign blame.

## 9. Tests

Run from the directory containing `mppe.py` and `test_mppe.py`:

```bash
python -m py_compile mppe.py test_mppe.py
python -m unittest -v test_mppe
python mppe.py
```

The supplied regression suite contains 46 tests covering the original behavior and the v0.4.3 edge cases. The demo emits a JSON neighborhood result.

## 10. Version 0.4.3 changes

- Added `INCOMPLETE_DATA` so missing/incompatible/unsupported channels cannot be hidden behind a complete-looking signal.
- Split neighborhood graph traversal completeness from pair-analysis completeness.
- Added `SHARED_EVIDENCE_RECORD` for identical evidence IDs, including unknown origin groups.
- Preserved a known shared origin even when other used origins are unknown.
- Fixed numeric overflow for opposite-sign extreme floats.
- Rejects integer values that cannot be represented exactly as float.
- Reports one-sided channels and unsupported comparators.
- Rejects boolean `min_channels_for_pattern`.
- Checks edge deduplication and pair budget before consuming edge budget.
- Bumped JSON payload schemas to `mppe.pair.v2` and `mppe.neighborhood.v2`.