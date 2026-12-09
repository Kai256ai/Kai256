import json
import tempfile
import unittest
from pathlib import Path

from kai256_core import KAI256


class CoreTests(unittest.TestCase):
    def test_records_and_verifies_chain(self):
        core = KAI256()
        core.record("observation", "Voice input arrived", source="conversation")
        core.record("hypothesis", "This may be a new thread")
        self.assertTrue(core.verify())
        self.assertEqual(core.state()["event_count"], 2)

    def test_export_and_recover(self):
        core = KAI256()
        core.record("fact", "Repository branch is main", source="GitHub")
        with tempfile.TemporaryDirectory() as folder:
            path = core.export(Path(folder) / "history.json")
            restored = KAI256.recover(path)
        self.assertTrue(restored.verify())
        self.assertEqual(restored.events[0].content, "Repository branch is main")

    def test_tampering_is_detected(self):
        core = KAI256()
        core.record("result", "Verified")
        raw = json.loads(json.dumps([event.__dict__ for event in core.events]))
        raw[0]["content"] = "Altered"
        with self.assertRaises(ValueError):
            KAI256(raw)

    def test_unknown_is_not_false(self):
        core = KAI256()
        core.record("unknown", "Execution status not yet checked")
        self.assertEqual(core.events[0].kind, "unknown")

    def test_rejects_invalid_kind(self):
        with self.assertRaises(ValueError):
            KAI256().record("guess", "not allowed")


if __name__ == "__main__":
    unittest.main()
