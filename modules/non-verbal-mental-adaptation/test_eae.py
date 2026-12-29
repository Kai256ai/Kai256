import math
import unittest

from eae import (
    AdaptationStatus, AgentState, EAEEngine, EnvironmentSnapshot,
    EpistemicStatus, GoalFunctionVersion, Hypothesis, SignalObservation,
    TransferStatus,
)


def env(observer=False, observer_intensity=0.0, version="v1"):
    return EnvironmentSnapshot.create(
        "lab", version, {"light": 0.4, "noise": 0.2},
        observer_present=observer, observation_intensity=observer_intensity,
        reward_pressure=0.1, resource_pressure=0.2, captured_at=1.0,
    )


class EAEV03Tests(unittest.TestCase):
    def setUp(self):
        self.engine = EAEEngine()
        self.source = env(False)
        self.target = env(False, version="v2")
        self.engine.record_environment(self.source)
        self.engine.record_environment(self.target)
        self.engine.record_agent_state(AgentState.create("agent-A", "baseline-1", {"focus": 1.0}, 1.0))

    def test_numeric_inputs_reject_nan_and_infinity(self):
        with self.assertRaises(ValueError):
            EnvironmentSnapshot.create("x", "v1", {"x": math.nan})
        with self.assertRaises(ValueError):
            AgentState.create("a", "v1", {"x": math.inf}, 1.0)

    def test_input_mapping_is_snapshotted(self):
        traits = {"focus": 1.0}
        state = AgentState.create("agent-B", "v1", traits, 1.0)
        traits["focus"] = 99.0
        self.assertEqual(dict(state.traits)["focus"], 1.0)

    def test_duplicate_environment_is_rejected(self):
        with self.assertRaises(ValueError):
            self.engine.record_environment(self.source)

    def test_environment_fingerprint_is_stable(self):
        clone = env(False)
        self.assertEqual(self.source.fingerprint, clone.fingerprint)

    def test_observation_requires_known_environment(self):
        obs = SignalObservation.create("o1", "agent-A", "missing", "motion",
                                       {"velocity": 0.2}, EpistemicStatus.OBSERVATION, (), 2.0)
        with self.assertRaises(KeyError):
            self.engine.record_observation(obs)

    def test_tested_observation_requires_evidence(self):
        with self.assertRaises(ValueError):
            SignalObservation.create("o1", "agent-A", self.source.fingerprint, "motion",
                                     {"velocity": 0.2}, EpistemicStatus.TESTED, (), 2.0)

    def test_duplicate_action_id_is_rejected(self):
        self.engine.record_action("a1", "agent-A", self.source.fingerprint, "move", 2.0, 0.4)
        with self.assertRaises(ValueError):
            self.engine.record_action("a1", "agent-A", self.source.fingerprint, "move", 3.0, 0.5)

    def test_action_keeps_historical_environment_snapshot(self):
        action = self.engine.record_action("a1", "agent-A", self.source.fingerprint, "move", 2.0, 0.4)
        self.assertEqual(action.environment.fingerprint, self.source.fingerprint)
        self.assertNotEqual(action.environment.fingerprint, self.target.fingerprint)

    def test_adaptation_starts_pending_not_persistent(self):
        record = self.engine.propose_adaptation("ad1", "agent-A", self.source.fingerprint,
                                                {"focus": 0.0}, {"focus": 1.0}, 2.0, 10.0)
        self.assertEqual(record.status, AdaptationStatus.PENDING)

    def test_persistence_requires_elapsed_window_removed_stimulus_and_evidence(self):
        self.engine.propose_adaptation("ad1", "agent-A", self.source.fingerprint,
                                       {"focus": 0.0}, {"focus": 1.0}, 2.0, 10.0)
        result = self.engine.record_persistence_followup("ad1", {"focus": 0.9}, 5.0,
                                                         True, ["followup-1"], 7.0)
        self.assertEqual(result.status, AdaptationStatus.INSUFFICIENT_DATA)

    def test_persistence_can_be_confirmed(self):
        self.engine.propose_adaptation("ad1", "agent-A", self.source.fingerprint,
                                       {"focus": 0.0}, {"focus": 1.0}, 2.0, 10.0)
        result = self.engine.record_persistence_followup("ad1", {"focus": 0.9}, 12.0,
                                                         True, ["followup-1"], 14.0)
        self.assertEqual(result.status, AdaptationStatus.PERSISTENT)

    def test_persistence_can_be_classified_reversed(self):
        self.engine.propose_adaptation("ad1", "agent-A", self.source.fingerprint,
                                       {"focus": 1.0}, {"focus": 0.0}, 2.0, 1.0)
        result = self.engine.record_persistence_followup("ad1", {"focus": 1.0}, 2.0,
                                                         True, ["followup-1"], 4.0)
        self.assertEqual(result.status, AdaptationStatus.REVERSED)

    def test_persistence_missing_adaptation_feature_is_insufficient_data(self):
        self.engine.propose_adaptation("ad1", "agent-A", self.source.fingerprint,
                                       {"focus": 0.0, "tempo": 0.0},
                                       {"focus": 1.0, "tempo": 1.0}, 2.0, 1.0)
        result = self.engine.record_persistence_followup(
            "ad1", {"focus": 0.9}, 2.0, True, ["followup-1"], 4.0
        )
        self.assertEqual(result.status, AdaptationStatus.INSUFFICIENT_DATA)

    def test_persistence_elapsed_must_match_timestamps(self):
        self.engine.propose_adaptation("ad1", "agent-A", self.source.fingerprint,
                                       {"focus": 0.0}, {"focus": 1.0}, 2.0, 1.0)
        with self.assertRaises(ValueError):
            self.engine.record_persistence_followup(
                "ad1", {"focus": 0.9}, 10.0, True, ["followup-1"], 4.0
            )

    def test_persistence_followup_is_single_transition(self):
        self.engine.propose_adaptation("ad1", "agent-A", self.source.fingerprint,
                                       {"focus": 0.0}, {"focus": 1.0}, 2.0)
        self.engine.record_persistence_followup("ad1", {"focus": 0.9}, 1.0, True, ["e1"], 3.0)
        with self.assertRaises(ValueError):
            self.engine.record_persistence_followup("ad1", {"focus": 0.8}, 2.0, True, ["e2"], 4.0)

    def test_transfer_requires_a_different_environment_and_evidence(self):
        self.engine.propose_adaptation("ad1", "agent-A", self.source.fingerprint,
                                       {"focus": 0.0}, {"focus": 1.0}, 2.0)
        with self.assertRaises(ValueError):
            self.engine.record_transfer_test("ad1", self.source.fingerprint, {"focus": 1.0}, ["e1"])
        result = self.engine.record_transfer_test("ad1", self.target.fingerprint,
                                                  {"focus": 0.8}, ["transfer-1"])
        self.assertEqual(result.transfer_status, TransferStatus.TRANSFERRED)

    def test_transfer_missing_adaptation_feature_is_insufficient_data(self):
        self.engine.propose_adaptation("ad1", "agent-A", self.source.fingerprint,
                                       {"focus": 0.0, "tempo": 0.0},
                                       {"focus": 1.0, "tempo": 1.0}, 2.0)
        result = self.engine.record_transfer_test(
            "ad1", self.target.fingerprint, {"focus": 0.8}, ["transfer-1"]
        )
        self.assertEqual(result.transfer_status, TransferStatus.INSUFFICIENT_DATA)

    def test_observer_comparison_matches_same_conditions(self):
        observed = env(True, observer_intensity=0.5)
        self.engine.record_environment(observed)
        self.engine.record_action("a-no", "agent-A", self.source.fingerprint, "task", 2.0, 0.4)
        self.engine.record_action("a-yes", "agent-A", observed.fingerprint, "task", 3.0, 0.7)
        result = self.engine.compare_observer_effect(["a-no", "a-yes"])
        self.assertEqual(len(result["groups"]), 2)
        self.assertEqual(result["groups"][0]["conditions_fingerprint"],
                         result["groups"][1]["conditions_fingerprint"])
        self.assertEqual(result["causal_status"], "not_established")

    def test_observer_intensity_is_preserved_as_a_separate_exposure_level(self):
        low = env(True, observer_intensity=0.2)
        high = env(True, observer_intensity=0.8)
        self.engine.record_environment(low)
        self.engine.record_environment(high)
        self.engine.record_action("a-low", "agent-A", low.fingerprint, "task", 2.0, 0.4)
        self.engine.record_action("a-high", "agent-A", high.fingerprint, "task", 3.0, 0.7)
        result = self.engine.compare_observer_effect(["a-low", "a-high"])
        self.assertEqual(len(result["groups"]), 2)
        self.assertEqual(
            [g["observation_intensity"] for g in result["groups"]], [0.2, 0.8]
        )

    def test_goal_activation_uses_optimistic_version_check(self):
        self.engine.goals.register(GoalFunctionVersion("goal", "1", "first", "ref-1"))
        self.engine.goals.register(GoalFunctionVersion("goal", "2", "second", "ref-2"))
        self.engine.goals.activate("goal", "1", expected_active=None)
        with self.assertRaises(ValueError):
            self.engine.goals.activate("goal", "2", expected_active=None)
        self.engine.goals.activate("goal", "2", expected_active="1")
        self.assertEqual(self.engine.goals.active_version("goal"), "2")

    def test_unfrozen_goal_cannot_be_activated(self):
        self.engine.goals.register(GoalFunctionVersion("goal", "draft", "draft", "ref", frozen=False))
        with self.assertRaises(ValueError):
            self.engine.goals.activate("goal", "draft", expected_active=None)

    def test_hypothesis_registry_keeps_alternatives_separate(self):
        self.engine.add_hypothesis(Hypothesis("h1", "Adaptation is context-dependent"))
        self.engine.add_hypothesis(Hypothesis("h2", "Observed change is measurement artefact"))
        self.assertEqual(len(self.engine.hypotheses), 2)

    def test_event_log_is_ordered_exportable_and_read_only(self):
        payload = self.engine.export_json()
        self.assertIn('"schema": "nvmae/0.3"', payload)
        events = self.engine.events
        self.assertEqual([e["sequence"] for e in events], [1, 2, 3])
        events[0]["event_type"] = "tampered"
        self.assertEqual(self.engine.events[0]["event_type"], "environment_snapshot")

    def test_reproducibility_record_contains_protocol_and_environment_hashes(self):
        record = self.engine.reproducibility_record("run-1", seed=1448)
        self.assertEqual(record["run_id"], "run-1")
        self.assertEqual(len(record["environment_fingerprints"]), 2)


if __name__ == "__main__":
    unittest.main()
