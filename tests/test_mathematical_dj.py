import unittest
from mathematical_dj import (
    Deck, Verdict, SolverStatus, ValidationError, Node, Task, Part, CostWeights,
    Hysteresis, MathematicalDJ, PlayBudget, Orchestrator, node_schedule,
    check_allocation, exact_solve, relaxed_lower_bound, merge_parts, compare_strategies,
    KnowledgeBase, Fact, Navigator, ELIMINATE, REDUCE_WORK, Explorer, Discovery,
)

class ValidationTests(unittest.TestCase):
    def test_bool_is_not_work_integer(self):
        with self.assertRaises(ValidationError): Task("t", True)
    def test_now_must_be_finite(self):
        with self.assertRaises(ValidationError):
            MathematicalDJ().update([Task("t", 1)], [Node("n", 2, 1, 1, 1)], float("nan"))
    def test_scheduler_rejects_zero_budget(self):
        with self.assertRaises(ValidationError): node_schedule([], 1, budget=0)
    def test_scheduler_rejects_invalid_job_numbers(self):
        with self.assertRaises(ValidationError): node_schedule([("t", -1, 3)], 1)
    def test_orchestrator_rejects_zero_node_budget(self):
        with self.assertRaises(ValidationError):
            Orchestrator([Node("n", 1, 1, 1, 1)], node_budget=0)

class SchedulingTests(unittest.TestCase):
    def test_single_lane_edf(self):
        verdict, _, finish = node_schedule([("a", 2, 3), ("b", 1, 5)], 1)
        self.assertIs(verdict, Verdict.FEASIBLE)
        self.assertEqual(finish["b"], 3)
    def test_single_lane_proof(self):
        self.assertIs(node_schedule([("a", 2, 1)], 1)[0], Verdict.INFEASIBLE)
    def test_two_lane_constructive_schedule(self):
        verdict, _, finish = node_schedule([("a", 3, 3), ("b", 3, 3)], 2)
        self.assertIs(verdict, Verdict.FEASIBLE)
        self.assertEqual(max(finish.values()), 3)
    def test_budget_exhaustion_is_unknown_not_false_proof(self):
        jobs = [("a", 1, 2), ("b", 1, 2), ("c", 2, 2)]
        self.assertIs(node_schedule(jobs, 2, budget=1)[0], Verdict.UNKNOWN)
        self.assertIs(node_schedule(jobs, 2, budget=100)[0], Verdict.FEASIBLE)
    def test_allocation_capacity(self):
        result = check_allocation([Part("a", "n", 2)], [Task("a", 2)], [Node("n", 1, 1, 1, 1)])
        self.assertIs(result.verdict, Verdict.INFEASIBLE)
    def test_merge_parts_canonical_form(self):
        self.assertEqual(merge_parts([Part("t", "n", 1), Part("t", "n", 2)]), (Part("t", "n", 3),))
    def test_exact_visit_limit_is_inclusive(self):
        result = exact_solve([Task("a", 1)], [Node("n", 1, 1, 1, 1)], CostWeights(), max_visits=1)
        self.assertIs(result.status, SolverStatus.OPTIMAL)
        self.assertEqual(result.visited, 1)
    def test_capacity_lower_bound_proves_infeasible(self):
        tasks, nodes = [Task("a", 2)], [Node("n", 1, 1, 1, 1)]
        self.assertIsNone(relaxed_lower_bound(tasks, nodes, CostWeights()))
        self.assertIs(exact_solve(tasks, nodes, CostWeights()).status, SolverStatus.INFEASIBLE)
    def test_lower_bound_can_certify_optimality(self):
        tasks = [Task("a", 1)]
        nodes = [Node("cheap", 1, 1, 1, 1), Node("dear", 1, 1, 2, 5)]
        result = exact_solve(tasks, nodes, CostWeights())
        self.assertIs(result.status, SolverStatus.OPTIMAL)
        self.assertIn("lower bound", result.reason)

class DJAndOrchestratorTests(unittest.TestCase):
    def test_hysteresis(self):
        nodes = [Node("n", 10, 1, 1, 1)]
        dj = MathematicalDJ(Hysteresis(2, 4, 1))
        self.assertIs(dj.update([Task("t", 1, 3, True)], nodes, 0).decks["t"], Deck.D01)
        self.assertIs(dj.update([Task("t", 1, 4.5, True)], nodes, 0).decks["t"], Deck.D01)
        self.assertIs(dj.update([Task("t", 1, 6, True)], nodes, 0).decks["t"], Deck.D02)
    def test_absolute_deadline_clock_and_cache(self):
        orch = Orchestrator([Node("n", 4, 1, 10, 1)])
        task = Task("t", 1, deadline_ms=100)
        first = orch.step([task], 0)
        second = orch.step([task], 95)
        self.assertIs(first.verdict, Verdict.FEASIBLE)
        self.assertTrue(second.recomputed)
        self.assertIn(second.verdict, (Verdict.UNKNOWN, Verdict.INFEASIBLE))
    def test_zero_remaining_deadline_is_valid(self):
        result = Orchestrator([Node("n", 2, 1, 1, 1)]).step([Task("t", 1, 5)], 5)
        self.assertIn(result.verdict, (Verdict.UNKNOWN, Verdict.INFEASIBLE))
    def test_completion_is_absolute(self):
        result = Orchestrator([Node("n", 2, 1, 2, 1)]).step([Task("t", 1, 20)], 5)
        self.assertEqual(result.completion["t"], 7)
    def test_capacity_proof_without_exact_search(self):
        result = Orchestrator([Node("n", 1, 1, 1, 1)]).step([Task("a", 1), Task("b", 1)], 0)
        self.assertIs(result.verdict, Verdict.INFEASIBLE)
        self.assertIn("exceeds total capacity", result.reason)
    def test_hit_rate_counts_unplaced_as_misses(self):
        tasks = [Task("urgent", 1, .5, True), Task("normal", 1, 10)]
        result = Orchestrator([Node("n", 2, 1, 1, 1)]).step(tasks, 0)
        self.assertEqual(result.hit_rate, .5)
        self.assertEqual(result.placed_fraction, .5)
        self.assertEqual(result.cost_scope, "allocated_subset")
    def test_partial_cost_is_labeled_in_comparison(self):
        tasks, nodes = [Task("a", 2), Task("b", 2)], [Node("n", 3, 1, 1, 1)]
        result = compare_strategies(tasks, nodes)
        self.assertEqual(result["deadline_aware"]["cost_scope"], "allocated_subset")
    def test_play_budget_rotates(self):
        budget = PlayBudget(.5)
        regular = [Task("regular", 2)]
        plays = [Task("play-a", 1, play=True), Task("play-b", 1, play=True)]
        self.assertEqual(budget.split(plays, regular)[0][0].task_id, "play-a")
        self.assertEqual(budget.split(plays, regular)[0][0].task_id, "play-b")
    def test_play_task_protected(self):
        result = Navigator().apply([Task("play", 2, play=True)], KnowledgeBase([Fact("f", ELIMINATE, "play")]))
        self.assertEqual(len(result.tasks), 1)
        self.assertTrue(result.tasks[0].play)
        self.assertTrue(result.notes)
    def test_empty_exploration_is_not_failure(self):
        explorer = Explorer({"play": [Discovery(0.0, Fact("f", REDUCE_WORK, "task", 1))]}, seed=1)
        result = explorer.play(Task("play", 1, play=True))
        self.assertEqual(result.outcome, "no_discovery")
        self.assertEqual(result.facts, ())

if __name__ == "__main__":
    unittest.main(verbosity=2)
