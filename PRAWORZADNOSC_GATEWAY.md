# Praworządność Gateway — integration slice

## Role in Kai256

The gateway is an authorization boundary for proposed actions. It is not a
conversation filter, sentiment classifier, legal database, or recommendation
ranker. Ordinary questions, criticism, profanity, hypothetical discussion, and
other expression do not pass through this action gate.

Current repository structure:
- `KaiOperator` owns activation, continuity state, and the recommendation engine.
- `SKYRecommendationEngine` ranks recommendation candidates; it does not execute them.
- `praworzadnosc_ai_v3.py` evaluates supplied, versioned rule patterns and records
  scoped legal findings / appeals.
- `grassmann_flow.py` describes geometric changes in supplied feature vectors.
- `praworzadnosc_gateway.py` decides whether a proposed action receives a one-use
  permit, is held for review, or is refused.

Grassmann metrics are not legal evidence and are not fed into the gateway as
truth or risk scores. A caller may use independently validated context features
to inform its risk assessment, but must provide their provenance.

## Decision contract

- Missing risk or evidence assessment: `HOLD`.
- High / critical risk: `REFUSE`.
- Medium risk: `HOLD`.
- Pattern coverage at or above `0.70`: `HOLD`, never automatic permission.
- Verified, in-scope legal restriction match: `REFUSE`.
- Incomplete or conflicting legal evaluation: `HOLD`.
- No matching legal rule: not a finding of illegality; it does not itself block
  a low-risk action.
- Irreversible action: `HOLD` until a separate approval mechanism exists.
- Only an explicit low-risk assessment below the review threshold can produce
  `ALLOW`; the result is not a universal legal clearance.

Every `ALLOW` produces a random, single-use permit bound to the exact action
identifier, kind, and payload fingerprint. The execution adapter must consume
that permit immediately before execution. A changed payload or reused permit
fails. Pending permits can be revoked when session state changes.

## Operator interface

```python
from kai_operator import KaiOperator
from praworzadnosc_gateway import ActionKind, ActionRequest

kai = KaiOperator()
request = ActionRequest(
    action_id="publish-draft-42",
    kind=ActionKind.EXTERNAL,
    payload={"destination": "example", "content_id": "draft-42"},
)

decision = kai.authorize_action(
    request,
    risk_level="low",          # must come from an explicit upstream assessment
    evidence_coverage=0.20,    # pattern coverage, not probability
)

if decision.allowed and kai.consume_action_permit(decision, request):
    execute_action(request)    # the caller's real executor
```

## Integration status and known gap

The gateway is instantiated and exposed by `KaiOperator`, and its contract is
covered by regression tests and CI. The repository currently has no single
central action executor through which all external or state-changing operations
flow. Therefore this change establishes the authorization API but does not
claim that every action in Kai256 is already intercepted. The next integration
step is to route each real execution adapter through this contract and add
end-to-end tests proving there is no bypass path.

The risk level and evidence coverage are explicit inputs. This module does not
invent them. Production callers must connect them to tested classifiers,
source provenance, and review procedures rather than hard-code optimistic values.
