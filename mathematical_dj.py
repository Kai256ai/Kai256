#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mathematical_dj.py v0.7.0: Navigator + Allocator + Mathematical DJ + Explorer.
E2=CM2 | Global Resonance Grid | KaiSpace research prototype. NOT production, NOT consciousness.
Python >= 3.10, standard library only. Every number this module reports comes from code that ran.
MODEL (one honest definition, used by the scheduling primitives)
  Scheduling primitives use relative deadlines from their own time 0. Orchestrator accepts absolute
  deadline timestamps and normalizes them to remaining time at each step. All jobs are available
  at once (no release times, no preemption).
  Task  = `work` integer units + a deadline (ms, may be inf) + `important` + `play` flags.
  Node  = `lanes` parallel servers, `ms_per_unit`, a unit `capacity` (units hosted at once).
  A Part(task, node, units) is ONE non-preemptive job of duration units * ms_per_unit on one lane of that node.
  Canonical model: at most one Part per (task, node); a task may split across different nodes.
  A task finishes when its last part finishes; every part must finish by the task deadline.
THREE-VALUED LOGIC  (failure to find a solution is NOT proof that none exists)
  Verdict (a fixed allocation):  FEASIBLE | INFEASIBLE | UNKNOWN
    INFEASIBLE only with a proof: capacity/coverage violation, a job longer than its deadline, violated
    processor-demand bound, Jackson's EDF rule on ONE lane (optimal), or exhaustive lane search.
    FEASIBLE only with a concrete schedule. UNKNOWN: a search budget ran out.
  SolverStatus (the allocation problem): OPTIMAL | FEASIBLE | INFEASIBLE | UNKNOWN (UNKNOWN on budget limits).
SCORE != POLICY: there is no scalar "priority". Importance is a boolean, urgency comes from slack, and decks only
order contention; nothing is collapsed into one number.
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable, Mapping, Optional, Sequence
__version__ = "0.7.0"
EPS = 1e-9
# --------------------------------------------------------------------------- enums & errors
class Deck(str, Enum):
    D01 = "D01_important_urgent"
    D02 = "D02_important_not_urgent"
    D03 = "D03_not_important_urgent"
    D04 = "D04_creative_play"
DECK_RANK = {Deck.D01: 0, Deck.D02: 1, Deck.D03: 2, Deck.D04: 3}
class Verdict(str, Enum):
    FEASIBLE = "FEASIBLE"
    INFEASIBLE = "INFEASIBLE"
    UNKNOWN = "UNKNOWN"
class SolverStatus(str, Enum):
    OPTIMAL = "OPTIMAL"
    FEASIBLE = "FEASIBLE"
    INFEASIBLE = "INFEASIBLE"
    UNKNOWN = "UNKNOWN"
class ValidationError(ValueError):
    pass
def _num(name: str, v, *, lo: float = 0.0, strict: bool = False, allow_inf: bool = False) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValidationError(f"{name}: number required, got {type(v).__name__}")
    if math.isnan(v) or (math.isinf(v) and not allow_inf):
        raise ValidationError(f"{name}: must be finite")
    if (v <= lo) if strict else (v < lo):
        raise ValidationError(f"{name}: must be {'>' if strict else '>='} {lo}")
    return float(v)
def _int(name: str, v, *, lo: int = 1) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or v < lo:
        raise ValidationError(f"{name}: int >= {lo} required")
    return v
def _id(name: str, v) -> str:
    if not isinstance(v, str) or not v.strip():
        raise ValidationError(f"{name}: non-empty string required")
    return v
# --------------------------------------------------------------------------- operation counter (overhead accounting)
class OpCounter:
    """Counts elementary evaluations per component. A PROXY for activity, not a measurement of energy."""
    def __init__(self):
        self.by_label: dict[str, int] = {}
    def add(self, label: str, n: int = 1) -> None:
        self.by_label[label] = self.by_label.get(label, 0) + n
    @property
    def total(self) -> int:
        return sum(self.by_label.values())
    def snapshot(self) -> dict[str, int]:
        return dict(self.by_label)
def _delta(after: Mapping[str, int], before: Mapping[str, int]) -> dict[str, int]:
    return {k: after[k] - before.get(k, 0) for k in after if after[k] - before.get(k, 0)}
# --------------------------------------------------------------------------- data model
@dataclass(frozen=True)
class Node:
    node_id: str
    capacity: int            # units hosted at once
    lanes: int               # parallel servers
    ms_per_unit: float       # processing time of one unit on one lane
    energy_per_unit: float
    complexity_per_unit: float = 0.0
    reliability: float = 1.0
    kind: str = "local"
    def __post_init__(self):
        _id("node_id", self.node_id)
        _int("capacity", self.capacity); _int("lanes", self.lanes)
        _num("ms_per_unit", self.ms_per_unit, strict=True)
        _num("energy_per_unit", self.energy_per_unit); _num("complexity_per_unit", self.complexity_per_unit)
        if _num("reliability", self.reliability) > 1.0:
            raise ValidationError("reliability must be in [0, 1]")
@dataclass(frozen=True)
class Task:
    task_id: str
    work: int
    deadline_ms: float = math.inf
    important: bool = False
    play: bool = False       # voluntary exploration: protected, never a failure, never auto-eliminated
    def __post_init__(self):
        _id("task_id", self.task_id); _int("work", self.work)
        _num("deadline_ms", self.deadline_ms, strict=True, allow_inf=True)
        for n in ("important", "play"):
            if not isinstance(getattr(self, n), bool):
                raise ValidationError(f"{n}: bool required")
@dataclass(frozen=True)
class CostWeights:
    energy: float = 1.0
    latency: float = 0.5
    complexity: float = 0.3
    reliability: float = 0.4
    def __post_init__(self):
        for n in ("energy", "latency", "complexity", "reliability"):
            _num(n, getattr(self, n))
def unit_cost(node: Node, w: CostWeights) -> float:
    return (w.energy * node.energy_per_unit + w.latency * node.ms_per_unit
            + w.complexity * node.complexity_per_unit + w.reliability * (1.0 - node.reliability))
@dataclass(frozen=True)
class Part:
    task_id: str
    node_id: str
    units: int
    def __post_init__(self):
        _int("units", self.units)
def merge_parts(parts: Iterable[Part]) -> tuple[Part, ...]:
    """Canonical form: one Part per (task, node). Two spellings of one allocation must score identically."""
    acc: dict[tuple[str, str], int] = {}
    for p in parts:
        acc[(p.task_id, p.node_id)] = acc.get((p.task_id, p.node_id), 0) + p.units
    return tuple(Part(t, n, u) for (t, n), u in sorted(acc.items()))
def validate_instance(tasks: Sequence[Task], nodes: Sequence[Node]) -> None:
    for kind, items, attr in (("task", tasks, "task_id"), ("node", nodes, "node_id")):
        ids = [getattr(x, attr) for x in items]
        if len(ids) != len(set(ids)):
            raise ValidationError(f"duplicate {kind} ids")
    if not nodes:
        raise ValidationError("at least one node required")
def allocation_cost(parts: Iterable[Part], nodes: Sequence[Node], w: CostWeights) -> float:
    nm = {n.node_id: n for n in nodes}
    return math.fsum(p.units * unit_cost(nm[p.node_id], w) for p in parts)
# --------------------------------------------------------------------------- scheduling on one node
class _Budget(Exception):
    pass
Job = tuple  # (task_id, duration, deadline)
def node_schedule(jobs: Sequence[Job], lanes: int, ops: Optional[OpCounter] = None,
                  budget: int = 20_000) -> tuple[Verdict, str, dict]:
    """Can these jobs (all available at 0) meet their deadlines on `lanes` identical lanes?
    Returns (verdict, reason, finish_times) ; finish_times is filled only when FEASIBLE.
    """
    ops = ops or OpCounter()
    _int("lanes", lanes)
    _int("budget", budget)
    js = sorted(jobs, key=lambda j: (j[2], j[0]))
    for tid, dur, dl in js:
        _id("job.task_id", tid)
        _num("job.duration_ms", dur, strict=True)
        _num("job.deadline_ms", dl, allow_inf=True)
        ops.add("scheduler")
        if dur > dl + EPS:
            return Verdict.INFEASIBLE, f"job of {tid} ({dur:g} ms) is longer than its deadline {dl:g}", {}
    cum = 0.0
    for i, (tid, dur, dl) in enumerate(js):
        ops.add("scheduler")
        cum += dur
        if (i + 1 == len(js) or js[i + 1][2] > dl) and cum > lanes * dl + EPS:
            return Verdict.INFEASIBLE, f"processor demand {cum:g} ms by deadline {dl:g} exceeds {lanes} lane(s) x {dl:g}", {}
    if lanes == 1:                                      # Jackson's rule: EDF is optimal on one machine
        t, fin = 0.0, {}
        for tid, dur, dl in js:
            ops.add("scheduler")
            t += dur
            fin[tid] = max(fin.get(tid, 0.0), t)
            if t > dl + EPS:
                return Verdict.INFEASIBLE, f"one lane: EDF (optimal, Jackson) finishes {tid} at {t:g} > {dl:g}", {}
        return Verdict.FEASIBLE, "one lane: EDF meets every deadline", fin
    free, fin, ok = [0.0] * lanes, {}, True              # lanes > 1: EDF list scheduling is only sufficient
    for tid, dur, dl in js:
        ops.add("scheduler")
        k = min(range(lanes), key=lambda i: free[i])
        free[k] += dur
        fin[tid] = max(fin.get(tid, 0.0), free[k])
        ok = ok and free[k] <= dl + EPS
    if ok:
        return Verdict.FEASIBLE, "EDF list schedule meets every deadline", fin
    visits = [0]
    assign: list[float] = []
    def dfs(i: int, loads: list[float]) -> Optional[dict]:
        if i == len(js):
            return {}
        tid, dur, dl = js[i]
        tried = set()
        for k in range(lanes):
            if loads[k] in tried:                        # identical lanes: skip symmetric branches
                continue
            tried.add(loads[k])
            if visits[0] >= budget:
                raise _Budget
            visits[0] += 1
            ops.add("scheduler")
            if loads[k] + dur <= dl + EPS:
                loads[k] += dur
                sub = dfs(i + 1, loads)
                loads[k] -= dur
                if sub is not None:
                    sub[(tid, i)] = loads[k] + dur
                    return sub
        return None
    try:
        found = dfs(0, [0.0] * lanes)
    except _Budget:
        return Verdict.UNKNOWN, f"EDF list schedule failed; lane search budget {budget} exhausted", {}
    if found is None:
        return Verdict.INFEASIBLE, "exhaustive lane assignment search: no schedule meets all deadlines", {}
    out: dict[str, float] = {}
    for (tid, _), f in found.items():
        out[tid] = max(out.get(tid, 0.0), f)
    return Verdict.FEASIBLE, "exhaustive search found a lane assignment", out
@dataclass(frozen=True)
class Check:
    verdict: Verdict
    reason: str
    completion: dict = field(default_factory=dict)       # task_id -> finish time (only when FEASIBLE)
def check_allocation(parts: Iterable[Part], tasks: Sequence[Task], nodes: Sequence[Node],
                     ops: Optional[OpCounter] = None, node_budget: int = 20_000) -> Check:
    ops = ops or OpCounter()
    validate_instance(tasks, nodes)
    ps = merge_parts(parts)
    tm, nm = {t.task_id: t for t in tasks}, {n.node_id: n for n in nodes}
    for p in ps:
        if p.task_id not in tm or p.node_id not in nm:
            return Check(Verdict.INFEASIBLE, f"allocation refers to unknown task/node ({p.task_id}, {p.node_id})")
    got: dict[str, int] = {}
    used: dict[str, int] = {}
    for p in ps:
        got[p.task_id] = got.get(p.task_id, 0) + p.units
        used[p.node_id] = used.get(p.node_id, 0) + p.units
    for t in tasks:
        if got.get(t.task_id, 0) != t.work:
            return Check(Verdict.INFEASIBLE, f"task {t.task_id} allocated {got.get(t.task_id, 0)} units, needs exactly {t.work}")
    for nid, u in used.items():
        if u > nm[nid].capacity:
            return Check(Verdict.INFEASIBLE, f"capacity exceeded on {nid} ({u} > {nm[nid].capacity})")
    completion: dict[str, float] = {}
    unknown = ""
    for nid, node in nm.items():
        jobs = [(p.task_id, p.units * node.ms_per_unit, tm[p.task_id].deadline_ms) for p in ps if p.node_id == nid]
        if not jobs:
            continue
        v, why, fin = node_schedule(jobs, node.lanes, ops, node_budget)
        if v is Verdict.INFEASIBLE:
            return Check(Verdict.INFEASIBLE, f"node {nid}: {why}")
        if v is Verdict.UNKNOWN:
            unknown = unknown or f"node {nid}: {why}"
        for tid, f in fin.items():
            completion[tid] = max(completion.get(tid, 0.0), f)
    if unknown:
        return Check(Verdict.UNKNOWN, unknown)
    return Check(Verdict.FEASIBLE, "ok", completion)
# --------------------------------------------------------------------------- allocators
def _nodes_by_cost(nodes: Sequence[Node], w: CostWeights) -> list[Node]:
    return sorted(nodes, key=lambda n: (unit_cost(n, w), n.node_id))
def static_greedy(tasks: Sequence[Task], nodes: Sequence[Node], w: CostWeights,
                  ops: Optional[OpCounter] = None) -> tuple[tuple[Part, ...], dict]:
    """Baseline: tasks in the GIVEN order, cheapest node first, capacity respected, time ignored."""
    ops = ops or OpCounter()
    left = {n.node_id: n.capacity for n in nodes}
    order = _nodes_by_cost(nodes, w)
    parts, unplaced = [], {}
    for t in tasks:
        need = t.work
        for n in order:
            ops.add("allocator")
            take = min(need, left[n.node_id])
            if take > 0:
                parts.append(Part(t.task_id, n.node_id, take))
                left[n.node_id] -= take
                need -= take
            if need == 0:
                break
        if need:
            unplaced[t.task_id] = need
    return merge_parts(parts), unplaced
def deadline_aware(tasks: Sequence[Task], nodes: Sequence[Node], w: CostWeights,
                   ops: Optional[OpCounter] = None, decks: Optional[Mapping[str, Deck]] = None,
                   node_budget: int = 2_000) -> tuple[tuple[Part, ...], dict]:
    """Greedy that accepts a unit only if the node's schedule stays FEASIBLE; sheds a task it cannot complete.
    Order: deck rank (if given), then deadline (EDF), then id. A task that cannot be placed completely is
    removed (its units are released) and reported in `unplaced`. Shedding is NOT a proof of infeasibility.
    """
    ops = ops or OpCounter()
    decks = decks or {}
    left = {n.node_id: n.capacity for n in nodes}
    cheap = _nodes_by_cost(nodes, w)
    nm = {n.node_id: n for n in nodes}
    placed: dict[str, dict[str, int]] = {}                 # task -> node -> units
    unplaced: dict[str, int] = {}
    tm = {t.task_id: t for t in tasks}
    def node_jobs(nid: str, extra: Optional[tuple[str, int]] = None) -> list[Job]:
        units: dict[str, int] = {tid: m[nid] for tid, m in placed.items() if nid in m}
        if extra:
            units[extra[0]] = units.get(extra[0], 0) + extra[1]
        return [(tid, u * nm[nid].ms_per_unit, tm[tid].deadline_ms) for tid, u in units.items()]
    for t in sorted(tasks, key=lambda t: (DECK_RANK.get(decks.get(t.task_id, Deck.D02), 9), t.deadline_ms, t.task_id)):
        mine: dict[str, int] = {}
        placed[t.task_id] = mine
        ok = True
        for _ in range(t.work):
            done = False
            for n in cheap:
                ops.add("allocator")
                if left[n.node_id] <= 0:
                    continue
                mine[n.node_id] = mine.get(n.node_id, 0) + 1
                v, _, _ = node_schedule(node_jobs(n.node_id), n.lanes, ops, node_budget)
                if v is Verdict.FEASIBLE:
                    left[n.node_id] -= 1
                    done = True
                    break
                mine[n.node_id] -= 1
                if not mine[n.node_id]:
                    del mine[n.node_id]
            if not done:
                ok = False
                break
        if not ok:
            for nid, u in mine.items():
                left[nid] += u
            del placed[t.task_id]
            unplaced[t.task_id] = t.work
    parts = [Part(tid, nid, u) for tid, m in placed.items() for nid, u in m.items() if u > 0]
    return merge_parts(parts), unplaced
@dataclass(frozen=True)
class SolveResult:
    status: SolverStatus
    parts: Optional[tuple]
    cost: Optional[float]
    visited: int
    reason: str
def relaxed_lower_bound(tasks: Sequence[Task], nodes: Sequence[Node], w: CostWeights) -> Optional[float]:
    """Cost lower bound ignoring time: fill the cheapest nodes. None if total work exceeds total capacity."""
    total = sum(t.work for t in tasks)
    if total > sum(n.capacity for n in nodes):
        return None
    left, terms = total, []
    for n in _nodes_by_cost(nodes, w):
        take = min(left, n.capacity)
        terms.append(take * unit_cost(n, w))
        left -= take
    return math.fsum(terms)
def exact_solve(tasks: Sequence[Task], nodes: Sequence[Node], w: CostWeights, ops: Optional[OpCounter] = None,
                max_visits: int = 50_000, node_budget: int = 2_000) -> SolveResult:
    """Exhaustive search over unit splits with proof-only pruning. Budget exhaustion => never INFEASIBLE."""
    ops = ops or OpCounter()
    _int("max_visits", max_visits)
    _int("node_budget", node_budget)
    validate_instance(tasks, nodes)
    if not tasks:
        return SolveResult(SolverStatus.OPTIMAL, (), 0.0, 0, "no tasks")
    if sum(t.work for t in tasks) > sum(n.capacity for n in nodes):
        return SolveResult(SolverStatus.INFEASIBLE, None, None, 0, "total work exceeds total capacity (proof)")
    order = sorted(tasks, key=lambda t: (t.deadline_ms, t.task_id))
    nodes = list(nodes)
    nm = {n.node_id: n for n in nodes}
    tm = {t.task_id: t for t in order}
    best = {"cost": math.inf, "parts": None}
    st = {"visits": 0, "budget": False, "unknown": False}
    left = {n.node_id: n.capacity for n in nodes}
    chosen: dict[str, dict[str, int]] = {}
    def compositions(work: int, i: int):
        if i == len(nodes) - 1:
            if work <= left[nodes[i].node_id]:
                yield [work]
            return
        for u in range(min(work, left[nodes[i].node_id]) + 1):
            for rest in compositions(work - u, i + 1):
                yield [u] + rest
    def node_ok(nid: str) -> Verdict:
        jobs = [(tid, m[nid] * nm[nid].ms_per_unit, tm[tid].deadline_ms) for tid, m in chosen.items() if m.get(nid)]
        if not jobs:
            return Verdict.FEASIBLE
        return node_schedule(jobs, nm[nid].lanes, ops, node_budget)[0]
    def dfs(k: int, cost: float) -> None:
        if st["budget"] or cost >= best["cost"]:
            return
        if k == len(order):
            ps = merge_parts(Part(tid, nid, u) for tid, m in chosen.items() for nid, u in m.items() if u)
            chk = check_allocation(ps, order, nodes, ops, node_budget)
            if chk.verdict is Verdict.FEASIBLE:
                best["cost"], best["parts"] = cost, ps
            elif chk.verdict is Verdict.UNKNOWN:
                st["unknown"] = True
            return
        t = order[k]
        for comp in compositions(t.work, 0):
            if st["visits"] >= max_visits:
                st["budget"] = True
                return
            st["visits"] += 1
            ops.add("solver")
            m = {n.node_id: u for n, u in zip(nodes, comp) if u}
            chosen[t.task_id] = m
            for nid, u in m.items():
                left[nid] -= u
            inc = math.fsum(u * unit_cost(nm[nid], w) for nid, u in m.items())
            verdicts = [node_ok(nid) for nid in m]
            if Verdict.UNKNOWN in verdicts:
                st["unknown"] = True
            if Verdict.INFEASIBLE not in verdicts:
                dfs(k + 1, cost + inc)
            for nid, u in m.items():
                left[nid] += u
            del chosen[t.task_id]
            if st["budget"]:
                return
    dfs(0, 0.0)
    found = best["parts"] is not None
    if found:
        bound = relaxed_lower_bound(order, nodes, w)
        if bound is not None and best["cost"] <= bound + EPS:
            return SolveResult(SolverStatus.OPTIMAL, best["parts"], best["cost"], st["visits"],
                               "cost matches the time-relaxed lower bound (optimality certificate)")
    if st["budget"]:
        if found:
            return SolveResult(SolverStatus.FEASIBLE, best["parts"], best["cost"], st["visits"], "search budget exhausted; best found so far, optimality unproven")
        return SolveResult(SolverStatus.UNKNOWN, None, None, st["visits"], "search budget exhausted; infeasibility NOT proven")
    if found:
        if st["unknown"]:
            return SolveResult(SolverStatus.FEASIBLE, best["parts"], best["cost"], st["visits"], "some branches were UNKNOWN; optimality unproven")
        return SolveResult(SolverStatus.OPTIMAL, best["parts"], best["cost"], st["visits"], "search exhausted")
    if st["unknown"]:
        return SolveResult(SolverStatus.UNKNOWN, None, None, st["visits"], "no feasible allocation found but some branches were UNKNOWN")
    return SolveResult(SolverStatus.INFEASIBLE, None, None, st["visits"], "search exhausted; every allocation proven infeasible")
# --------------------------------------------------------------------------- knowledge, Navigator (WHAT)
ELIMINATE, ADD_WORK, REDUCE_WORK = "eliminate_task", "add_work", "reduce_work"
@dataclass(frozen=True)
class Fact:
    fact_id: str
    effect: str              # eliminate_task | add_work | reduce_work
    target: str              # task_id
    amount: int = 0
    source: str = "given"
    def __post_init__(self):
        _id("fact_id", self.fact_id); _id("target", self.target)
        if self.effect not in (ELIMINATE, ADD_WORK, REDUCE_WORK):
            raise ValidationError(f"unknown effect {self.effect!r}")
        if self.effect != ELIMINATE:
            _int("amount", self.amount)
class KnowledgeBase:
    def __init__(self, facts: Iterable[Fact] = ()):
        self._facts: dict[str, Fact] = {}
        for f in facts:
            self.add(f)
    def add(self, fact: Fact) -> bool:
        """Returns False if this fact id is already known (facts are never applied twice)."""
        if fact.fact_id in self._facts:
            return False
        self._facts[fact.fact_id] = fact
        return True
    def __len__(self) -> int:
        return len(self._facts)
    def facts(self) -> tuple:
        return tuple(self._facts.values())
@dataclass(frozen=True)
class NavResult:
    tasks: tuple             # surviving tasks with updated work
    eliminated: tuple        # (task_id, reason)
    notes: tuple             # informational (unknown targets, protected play tasks)
class Navigator:
    """WHAT: applies knowledge. A fact may eliminate a task (Intelligent Laziness) or change its work."""
    def apply(self, tasks: Sequence[Task], kb: KnowledgeBase, ops: Optional[OpCounter] = None) -> NavResult:
        ops = ops or OpCounter()
        ids = {t.task_id for t in tasks}
        notes = [f"fact {f.fact_id}: unknown target {f.target}" for f in kb.facts() if f.target not in ids]
        out, gone = [], []
        for t in tasks:
            ops.add("navigator")
            fs = [f for f in kb.facts() if f.target == t.task_id]
            if t.play and any(f.effect in (ELIMINATE, REDUCE_WORK) for f in fs):
                notes.append(f"play task {t.task_id} is protected: eliminate/reduce facts ignored")
                fs = [f for f in fs if f.effect == ADD_WORK]
            if any(f.effect == ELIMINATE for f in fs):
                gone.append((t.task_id, "eliminated by knowledge"))
                continue
            work = t.work + sum(f.amount for f in fs if f.effect == ADD_WORK) - sum(f.amount for f in fs if f.effect == REDUCE_WORK)
            if work <= 0:
                gone.append((t.task_id, "work reduced to zero by knowledge"))
                continue
            out.append(Task(t.task_id, work, t.deadline_ms, t.important, t.play))
        return NavResult(tuple(out), tuple(gone), tuple(notes))
# --------------------------------------------------------------------------- Mathematical DJ (WHEN & WITH WHAT)
@dataclass(frozen=True)
class Hysteresis:
    """Schmitt trigger on slack: become urgent at slack <= enter_ms, stop being urgent only at slack >= exit_ms,
    and never change more often than every `min_dwell` updates. enter == exit and min_dwell == 0 is the naive DJ."""
    enter_ms: float = 2.0
    exit_ms: float = 4.0
    min_dwell: int = 1
    def __post_init__(self):
        _num("enter_ms", self.enter_ms)
        if _num("exit_ms", self.exit_ms) < self.enter_ms:
            raise ValidationError("exit_ms must be >= enter_ms")
        _int("min_dwell", self.min_dwell, lo=0)
@dataclass(frozen=True)
class DJResult:
    decks: dict
    changes: tuple           # (task_id, old_deck, new_deck)
class MathematicalDJ:
    """Event-driven reclassification with persistent state. It remembers decks itself (no caller bookkeeping)."""
    def __init__(self, hysteresis: Optional[Hysteresis] = None):
        self.h = hysteresis or Hysteresis()
        self._urgent: dict[str, bool] = {}
        self._age: dict[str, int] = {}
        self._deck: dict[str, Deck] = {}
        self.reclassifications = 0
    @staticmethod
    def slack(task: Task, nodes: Sequence[Node], now_ms: float) -> float:
        """Reference slack, not a feasibility proof: assumes the whole task runs on the fastest lane.

        It deliberately does not pretend to predict cross-node parallel splitting. The scheduler
        remains authoritative; this value is only a smooth urgency signal for the DJ.
        """
        _num("now_ms", now_ms)
        if not nodes:
            raise ValidationError("at least one node required to estimate slack")
        best = min(n.ms_per_unit for n in nodes)
        return task.deadline_ms - now_ms - task.work * best
    def update(self, tasks: Sequence[Task], nodes: Sequence[Node], now_ms: float,
               ops: Optional[OpCounter] = None) -> DJResult:
        ops = ops or OpCounter()
        validate_instance(tasks, nodes)
        _num("now_ms", now_ms)
        decks, changes = {}, []
        live = {t.task_id for t in tasks}
        for gone in [k for k in self._deck if k not in live]:
            for d in (self._urgent, self._age, self._deck):
                d.pop(gone, None)
        for t in tasks:
            ops.add("dj")
            if t.play:
                deck = Deck.D04
            else:
                s = self.slack(t, nodes, now_ms)
                prev = self._urgent.get(t.task_id)
                age = self._age.get(t.task_id, self.h.min_dwell) + 1
                if prev is None:
                    urgent = s <= self.h.enter_ms
                    age = self.h.min_dwell
                elif age > self.h.min_dwell or self.h.min_dwell == 0:
                    urgent = (s <= self.h.enter_ms) if not prev else not (s >= self.h.exit_ms)
                else:
                    urgent = prev
                if prev is not None and urgent != prev:
                    age = 0
                self._urgent[t.task_id], self._age[t.task_id] = urgent, age
                deck = (Deck.D01 if urgent else Deck.D02) if t.important else (Deck.D03 if urgent else Deck.D04)
            old = self._deck.get(t.task_id)
            if old is not None and old != deck:
                changes.append((t.task_id, old, deck))
                self.reclassifications += 1
            self._deck[t.task_id] = deck
            decks[t.task_id] = deck
        return DJResult(decks, tuple(changes))
# --------------------------------------------------------------------------- Explorer (Marble Machine, minimal)
@dataclass(frozen=True)
class Discovery:
    probability: float
    fact: Fact
    def __post_init__(self):
        if _num("probability", self.probability) > 1.0:
            raise ValidationError("probability must be in [0, 1]")
@dataclass(frozen=True)
class PlayResult:
    task_id: str
    facts: tuple
    outcome: str             # "discovery" | "no_discovery"  (neither is a failure)
class Explorer:
    """Seeded, deterministic play. A task may or may not turn up a Fact; coming back empty-handed is not failure."""
    def __init__(self, table: Optional[Mapping[str, Sequence[Discovery]]] = None, seed: int = 0):
        self.table = dict(table or {})
        self._rng = random.Random(seed)
        self._found: set[str] = set()
    def play(self, task: Task, ops: Optional[OpCounter] = None) -> PlayResult:
        (ops or OpCounter()).add("explorer", task.work)
        facts = []
        for d in self.table.get(task.task_id, ()):
            if d.fact.fact_id not in self._found and self._rng.random() < d.probability:
                self._found.add(d.fact.fact_id)
                facts.append(d.fact)
        return PlayResult(task.task_id, tuple(facts), "discovery" if facts else "no_discovery")
@dataclass
class PlayBudget:
    """Optional cap on play work as a fraction of non-play work.

    Deferred work is not failed. The rotating start position prevents a stable input order
    (or task IDs) from permanently starving the same exploratory tasks.
    """
    max_fraction: Optional[float] = None
    _cursor: int = field(default=0, init=False, repr=False)
    def __post_init__(self):
        if self.max_fraction is not None and not (0.0 <= _num("max_fraction", self.max_fraction) <= 1.0):
            raise ValidationError("max_fraction must be in [0, 1] or None")
    def split(self, plays: Sequence[Task], regular: Sequence[Task]) -> tuple[list, list]:
        if self.max_fraction is None or not regular:
            return list(plays), []
        allowed = math.floor(self.max_fraction * sum(t.work for t in regular) + EPS)
        take, defer, used = [], [], 0
        ordered = list(plays)
        if ordered:
            start = self._cursor % len(ordered)
            ordered = ordered[start:] + ordered[:start]
            self._cursor = (start + 1) % len(ordered)
        for t in ordered:
            if used + t.work <= allowed:
                take.append(t)
                used += t.work
            else:
                defer.append(t)
        return take, defer
# --------------------------------------------------------------------------- orchestrator
@dataclass(frozen=True)
class StepResult:
    now_ms: float
    decks: dict
    changes: tuple
    eliminated: tuple
    parts: tuple
    verdict: Verdict
    reason: str
    cost: Optional[float]
    lower_bound: Optional[float]
    completion: dict
    unplaced: dict
    deferred_plays: tuple
    play_outcomes: tuple
    solver: Optional[SolveResult]
    recomputed: bool
    hit_rate: Optional[float]      # on-time regular tasks / ALL regular tasks; unplaced tasks count as misses
    ops: dict                      # elementary operations spent in THIS step, by component
    placed_fraction: Optional[float] = None
    cost_scope: str = "allocated_subset"  # allocated_subset | all_scheduled | none
    notes: tuple = ()
class Orchestrator:
    """Navigator -> DJ -> (play budget) -> Allocator -> Explorer. Recomputes the allocation only when its inputs changed."""
    def __init__(self, nodes: Sequence[Node], weights: Optional[CostWeights] = None,
                 hysteresis: Optional[Hysteresis] = None, play_budget: Optional[PlayBudget] = None,
                 explorer: Optional[Explorer] = None, knowledge: Optional[KnowledgeBase] = None,
                 exact_max_visits: Optional[int] = None, node_budget: int = 2_000):
        validate_instance((), nodes)
        _int("node_budget", node_budget)
        if exact_max_visits is not None:
            _int("exact_max_visits", exact_max_visits)
        self.nodes = tuple(nodes)
        self.w = weights or CostWeights()
        self.kb = knowledge if knowledge is not None else KnowledgeBase()
        self.navigator = Navigator()
        self.dj = MathematicalDJ(hysteresis)
        self.budget = play_budget or PlayBudget()
        self.explorer = explorer
        self.exact_max_visits = exact_max_visits
        self.node_budget = node_budget
        self.ops = OpCounter()
        self._sig = None
        self._cache = None
    def step(self, tasks: Sequence[Task], now_ms: float, force: bool = False) -> StepResult:
        validate_instance(tasks, self.nodes)
        _num("now_ms", now_ms)
        before = self.ops.snapshot()
        nav = self.navigator.apply(tasks, self.kb, self.ops)
        dj = self.dj.update(nav.tasks, self.nodes, now_ms, self.ops)
        plays = [t for t in nav.tasks if t.play]
        regular = [t for t in nav.tasks if not t.play]
        play_ok, play_deferred = self.budget.split(plays, regular)
        scheduled = regular + play_ok

        # One clock everywhere: scheduler deadlines are remaining time from this step's now.
        # DJ still sees absolute deadlines and subtracts now exactly once in its slack signal.
        remaining = tuple(
            Task(t.task_id, t.work, max(0.0, t.deadline_ms - now_ms), t.important, t.play)
            if math.isfinite(t.deadline_ms) else t
            for t in scheduled
        )
        sig = tuple(sorted((t.task_id, dj.decks[t.task_id].value, t.work, t.deadline_ms) for t in remaining))
        recomputed = force or sig != self._sig or self._cache is None
        if recomputed:
            self._cache = self._allocate(remaining, dj.decks)
            self._sig = sig
        parts, unplaced, chk, solver = self._cache
        lb = relaxed_lower_bound(remaining, self.nodes, self.w) if remaining else 0.0
        cost = allocation_cost(parts, self.nodes, self.w) if parts else (0.0 if not remaining else None)
        if not remaining:
            cost_scope = "none"
        elif unplaced:
            cost_scope = "allocated_subset"
        else:
            cost_scope = "all_scheduled"

        outcomes = []
        if self.explorer is not None:
            placed_ids = {p.task_id for p in parts}
            for t in sorted((t for t in play_ok if t.task_id in placed_ids), key=lambda t: t.task_id):
                res = self.explorer.play(t, self.ops)
                outcomes.append(res)
                for f in res.facts:
                    self.kb.add(f)

        # Completion values exposed to callers are absolute timestamps again.
        completion = {tid: now_ms + finish for tid, finish in chk.completion.items()}
        regular_remaining = {t.task_id: max(0.0, t.deadline_ms - now_ms) for t in regular}
        on_time = sum(
            1 for t in regular
            if t.task_id in chk.completion
            and chk.completion[t.task_id] <= regular_remaining[t.task_id] + EPS
        )
        hit = on_time / len(regular) if regular else None
        placed_regular = sum(1 for t in regular if t.task_id in chk.completion)
        placed_fraction = placed_regular / len(regular) if regular else None
        return StepResult(
            now_ms, dj.decks, dj.changes, nav.eliminated, parts, chk.verdict, chk.reason,
            cost, lb, completion, dict(unplaced), tuple(t.task_id for t in play_deferred),
            tuple(outcomes), solver, recomputed, hit, _delta(self.ops.snapshot(), before),
            placed_fraction, cost_scope, nav.notes,
        )
    def _allocate(self, scheduled: Sequence[Task], decks: Mapping[str, Deck]):
        if not scheduled:
            return (), {}, Check(Verdict.FEASIBLE, "nothing to schedule"), None
        total_work = sum(t.work for t in scheduled)
        total_capacity = sum(n.capacity for n in self.nodes)
        if total_work > total_capacity:
            reason = f"total work {total_work} exceeds total capacity {total_capacity} (proof)"
            return (), {t.task_id: t.work for t in scheduled}, Check(Verdict.INFEASIBLE, reason), None

        parts, unplaced = deadline_aware(scheduled, self.nodes, self.w, self.ops, decks, self.node_budget)
        placed = [t for t in scheduled if t.task_id not in unplaced]
        chk = check_allocation(parts, placed, self.nodes, self.ops, self.node_budget)
        solver = None
        if unplaced:
            chk = Check(Verdict.UNKNOWN,
                        f"greedy could not place {sorted(unplaced)}; this is not proof of infeasibility",
                        chk.completion)
            if self.exact_max_visits is not None:
                solver = exact_solve(scheduled, self.nodes, self.w, self.ops,
                                     self.exact_max_visits, self.node_budget)
                if solver.status is SolverStatus.INFEASIBLE:
                    chk = Check(Verdict.INFEASIBLE, solver.reason, {})
                elif solver.parts is not None:
                    parts, unplaced = solver.parts, {}
                    chk = check_allocation(parts, scheduled, self.nodes, self.ops, self.node_budget)
        return parts, unplaced, chk, solver
# --------------------------------------------------------------------------- comparison & overhead helpers
def compare_strategies(tasks: Sequence[Task], nodes: Sequence[Node], w: Optional[CostWeights] = None,
                       max_visits: int = 50_000) -> dict:
    """Compare heuristics and exact search without mislabeling a greedy miss as a proof."""
    w = w or CostWeights()
    validate_instance(tasks, nodes)
    out = {}
    sp, su = static_greedy(tasks, nodes, w)
    sc = check_allocation(sp, tasks, nodes) if not su else Check(Verdict.UNKNOWN, f"static greedy left unplaced: {sorted(su)}")
    out["static_greedy"] = {
        "verdict": sc.verdict,
        "cost": allocation_cost(sp, nodes, w) if sp else (0.0 if not tasks else None),
        "cost_scope": "all_scheduled" if not su else "allocated_subset",
        "unplaced": dict(su),
        "reason": sc.reason,
    }
    dp, du = deadline_aware(tasks, nodes, w)
    dc = check_allocation(dp, tasks, nodes) if not du else Check(Verdict.UNKNOWN, f"deadline-aware greedy left unplaced: {sorted(du)}")
    out["deadline_aware"] = {
        "verdict": dc.verdict,
        "cost": allocation_cost(dp, nodes, w) if dp else (0.0 if not tasks else None),
        "cost_scope": "all_scheduled" if not du else "allocated_subset",
        "unplaced": dict(du),
        "reason": dc.reason,
    }
    ex = exact_solve(tasks, nodes, w, max_visits=max_visits)
    out["exact"] = {"status": ex.status, "cost": ex.cost, "reason": ex.reason, "visited": ex.visited}
    out["lower_bound_ignoring_time"] = relaxed_lower_bound(tasks, nodes, w)
    return out



__all__ = [
    "Deck", "Verdict", "SolverStatus", "ValidationError", "OpCounter", "Node", "Task",
    "CostWeights", "Part", "Check", "SolveResult", "Fact", "KnowledgeBase", "Navigator",
    "Hysteresis", "MathematicalDJ", "Discovery", "PlayResult", "Explorer", "PlayBudget",
    "StepResult", "Orchestrator", "unit_cost", "merge_parts", "validate_instance",
    "allocation_cost", "node_schedule", "check_allocation", "static_greedy", "deadline_aware",
    "relaxed_lower_bound", "exact_solve", "compare_strategies",
]
