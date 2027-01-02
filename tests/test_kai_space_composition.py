"""Conformance tests for the KaiSpace composition root."""
from pathlib import Path
import unittest

from modules.kai_space_environment import epigenetic_environment


class EnvironmentCompositionTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_enabled_local_modules_are_loaded_and_reported(self):
        session = epigenetic_environment.EnvironmentSession(self.root)
        report = session.start()
        states = {item["name"]: item["state"] for item in report["modules"]}
        self.assertEqual(states["self_observation"], "ACTIVE")
        self.assertEqual(states["expression_observer"], "ACTIVE")
        self.assertEqual(report["capabilities"]["background_execution"], "not_implemented")

    def test_missing_module_is_reported_not_simulated(self):
        session = epigenetic_environment.EnvironmentSession(
            self.root, enabled_modules=("not_registered",)
        )
        report = session.start()
        self.assertEqual(report["modules"][0]["state"], "UNAVAILABLE")

    def test_observation_is_connected_to_active_module(self):
        session = epigenetic_environment.EnvironmentSession(self.root)
        session.start()
        module = session.modules["self_observation"]
        signal = module.Signal(signal_id="test", label="test-signal")
        session.observe_signal(signal)
        self.assertIn("test", module.signals)

    def test_expression_observer_is_available_from_composition_root(self):
        session = epigenetic_environment.EnvironmentSession(self.root)
        session.start()
        observer = session.expression_observer()
        observer.observe(1.0, {"tempo": 0.5})
        self.assertEqual(observer.analyze()["observation_count"], 1)


if __name__ == "__main__":
    unittest.main()
