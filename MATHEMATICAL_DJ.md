# Mathematical DJ — v0.7.0

**KaiSpace / KAI256 research module** · Python 3.10+ · standard library only

Mathematical DJ is an adaptive task-classification and allocation prototype. It combines a stateful urgency signal, a Navigator that applies accumulated facts, an allocator, and an optional Explorer. It is deliberately not a rigid priority queue and it does not claim to model consciousness.

## Design principles

- **DJ classifies; it does not pretend to prove feasibility.** Slack plus hysteresis creates a changing urgency signal. `enter_ms`, `exit_ms`, and `min_dwell` are tunable; the DJ keeps state between updates.
- **No scalar priority collapse.** Importance, urgency, play/protection, and allocation cost remain separate dimensions. Decks order greedy contention; cost weights express a trade-off, not a physical unit.
- **Exploration is not failure.** Play tasks are protected from Navigator elimination/reduction. A `PlayBudget` may defer them, and its rotating start position avoids stable-order starvation. An empty Explorer result is a valid outcome.
- **Three-valued reasoning.** A fixed allocation is `FEASIBLE`, `INFEASIBLE`, or `UNKNOWN`. Search exhaustion is `UNKNOWN`, never a fabricated proof. Greedy shedding is not proof of infeasibility.
- **One clock.** Scheduling helpers consume deadlines relative to their own time zero. `Orchestrator.step()` accepts absolute deadline timestamps, normalizes them to remaining time once, and returns completion timestamps in absolute time.

## Scheduling model and limits

All jobs are available at the beginning of a scheduling step; there are no release times and no preemption. A node has identical parallel lanes. A `Part(task, node, units)` is one non-preemptive job on one lane, with duration `units * node.ms_per_unit`. A task may be split across nodes, but the canonical model permits at most one part for a given `(task_id, node_id)` pair. A task completes when its slowest part completes, and every part must meet the task deadline.

For one lane, earliest-deadline-first scheduling is optimal. For multiple lanes, the EDF list schedule is a sufficient constructive check, not a complete test; if it fails, bounded exhaustive lane assignment may find a schedule or prove none exists. If its budget runs out, the result is `UNKNOWN`.

The DJ slack estimate uses the fastest per-unit node as a reference. It is an urgency signal, not a schedule forecast or feasibility proof; it intentionally does not claim to model cross-node parallel splitting. The scheduler is authoritative.

## Important result fields

- `verdict`: feasibility of the returned allocation / full scheduled set as described by `reason`.
- `solver`: optional exact-search status (`OPTIMAL`, `FEASIBLE`, `INFEASIBLE`, `UNKNOWN`). Exact search considers allocations for the complete scheduled task set; it does not silently choose a subset.
- `cost`: weighted cost of the allocation that was actually placed.
- `cost_scope`: `all_scheduled`, `allocated_subset`, or `none`; do not compare a partial cost as if it covered all tasks.
- `lower_bound`: time-relaxed lower bound for the complete scheduled workload, or `None` when total work exceeds total capacity.
- `hit_rate`: on-time regular tasks divided by **all** active regular tasks; unplaced tasks count as misses.
- `placed_fraction`: share of active regular tasks with a concrete completion result.
- `completion`: absolute completion timestamps, not remaining durations.
- `notes`: Navigator notes, including unknown fact targets and protected play-task facts.

## Quick start

```python
from mathematical_dj import Node, Task, Orchestrator

nodes = [
    Node("local", capacity=100, lanes=2, ms_per_unit=3.0, energy_per_unit=0.2),
    Node("remote", capacity=200, lanes=4, ms_per_unit=1.0, energy_per_unit=0.8),
]
tasks = [
    Task("urgent-important", work=12, deadline_ms=250, important=True),
    Task("explore", work=3, deadline_ms=500, play=True),
]

dj = Orchestrator(nodes)
result = dj.step(tasks, now_ms=100)
print(result.verdict, result.decks, result.parts)
```

## Tests

Run from the repository root:

```bash
python -m unittest discover -s tests -v
```

The tests cover validation, single- and multi-lane scheduling, bounded-search semantics, exact-search visit limits, deadline normalization, cache invalidation, capacity proofs, metrics, hysteresis, play protection, and Explorer's empty-result behavior.

## Research status and next experiments

This is a research prototype, not a production scheduler. The model assumes identical lanes within each node, static per-unit costs, all tasks available at step start, and no preemption. Floating-point comparisons use an explicit `EPS` tolerance, so numerical proofs are relative to that tolerance. Before production use, compare against an independent brute-force oracle on generated small instances, measure real execution/energy overhead, calibrate cost weights, and study whether the task/node part model should evolve to support multiple independently scheduled chunks on one node.