import tempfile
import unittest
from pathlib import Path
from kaisnake_runtime import plan, run

class RegistryTests(unittest.TestCase):
    def test_dependency_execution(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "m.py").write_text("class M:\n def health(self): return True\ndef create(**kwargs): return M()\n")
            a = dict(id="a", path="m.py", entry="create", probe="health", enabled=True)
            b = dict(a, id="b", requires=["a"])
            r = run(p, {"modules":[b,a]}, True)
            self.assertEqual(r["order"], ["a","b"])
            self.assertEqual(r["modules"]["b"]["status"], "PASS")
            with self.assertRaises(ValueError):
                plan(p, {"modules":[dict(a, requires=["b"]),b]})
            with self.assertRaises(ValueError):
                plan(p, {"modules":[b]})
            self.assertEqual(run(p, {"modules":[a]})["modules"]["a"]["status"], "PLANNED")

if __name__ == "__main__":
    unittest.main()
