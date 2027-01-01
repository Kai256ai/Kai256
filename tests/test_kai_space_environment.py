"""Boundary tests: authorization must precede every external execution."""
import unittest

from modules.kai_space_environment.runtime import (
    ActionProposal,
    AuthorizationDecision,
    DenyByDefaultGateway,
    ExecutionOutcome,
    KaiSpaceOrchestrator,
)


class MockDenyGateway:
    def authorize(self, proposal):
        return AuthorizationDecision(False, None, "Test denial")


class MockAllowGateway:
    def authorize(self, proposal):
        return AuthorizationDecision(True, "test-authority", "Explicit test grant")


class CountingExecutor:
    def __init__(self):
        self.calls = 0

    def execute(self, proposal):
        self.calls += 1
        return ExecutionOutcome(True, "Executed in test adapter", "test-ref")


def proposal():
    return ActionProposal(
        proposal_id="proposal-1",
        action="publish",
        target="external-service",
        payload={"content": "test"},
        source="agency-proposal",
    )


class AuthorizationBoundaryTests(unittest.TestCase):
    def test_deny_means_zero_execution_calls(self):
        executor = CountingExecutor()
        receipt = KaiSpaceOrchestrator(MockDenyGateway(), executor).submit(proposal())
        self.assertEqual(receipt.status, "DENIED")
        self.assertEqual(executor.calls, 0)
        self.assertIsNone(receipt.outcome)

    def test_default_gateway_denies_when_unconfigured(self):
        executor = CountingExecutor()
        receipt = KaiSpaceOrchestrator(DenyByDefaultGateway(), executor).submit(proposal())
        self.assertEqual(receipt.status, "DENIED")
        self.assertEqual(executor.calls, 0)

    def test_explicit_allow_is_required_before_execution(self):
        executor = CountingExecutor()
        receipt = KaiSpaceOrchestrator(MockAllowGateway(), executor).submit(proposal())
        self.assertEqual(receipt.status, "SUCCEEDED")
        self.assertEqual(executor.calls, 1)
        self.assertEqual(receipt.outcome.external_ref, "test-ref")

    def test_allow_without_executor_does_not_claim_success(self):
        receipt = KaiSpaceOrchestrator(MockAllowGateway(), None).submit(proposal())
        self.assertEqual(receipt.status, "BLOCKED")
        self.assertIsNone(receipt.outcome)


if __name__ == "__main__":
    unittest.main()
