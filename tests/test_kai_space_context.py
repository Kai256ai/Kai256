import unittest

from modules.kai_space_environment.context import ContextRecord, ContextScopes


class ContextScopeTests(unittest.TestCase):
    def setUp(self):
        self.scopes = ContextScopes()
        self.record = ContextRecord(
            "r1", {"fact": "selected"}, "test", "continuity",
            "KaiSpace simulation", portable=False,
        )

    def test_run_state_is_separate_and_clearable(self):
        self.scopes.set_run("temporary", 7)
        self.assertEqual(self.scopes.run_state["temporary"], 7)
        self.scopes.clear_run()
        self.assertEqual(dict(self.scopes.run_state), {})

    def test_working_record_is_not_implicitly_durable(self):
        self.scopes.put_working(self.record)
        self.assertIn("r1", self.scopes.working_context)
        self.assertNotIn("r1", self.scopes.durable_memory)

    def test_promotion_requires_explicit_authorization(self):
        self.scopes.put_working(self.record)
        with self.assertRaises(PermissionError):
            self.scopes.promote_to_durable("r1", authorized=False)
        self.assertNotIn("r1", self.scopes.durable_memory)

    def test_authorized_promotion_and_retrieval(self):
        self.scopes.put_working(self.record)
        self.scopes.promote_to_durable("r1", authorized=True)
        self.scopes.clear_run()
        self.assertEqual(self.scopes.retrieve_durable("r1"), self.record)

    def test_durable_deletion_requires_authorization(self):
        self.scopes.put_working(self.record)
        self.scopes.promote_to_durable("r1", authorized=True)
        with self.assertRaises(PermissionError):
            self.scopes.forget_durable("r1", authorized=False)
        self.scopes.forget_durable("r1", authorized=True)
        self.assertNotIn("r1", self.scopes.durable_memory)


if __name__ == "__main__":
    unittest.main()
