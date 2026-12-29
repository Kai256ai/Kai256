#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Optional sidecar adapter between Kai Self-Observation and Free Will / Agency.

The adapter preserves the agency engine's decision unchanged and carries
self-observation preferences beside it as advisory information. It deliberately
does not map preferences to outcomes, authorize actions, or expose signal content.
Python >= 3.10; standard library only.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from self_observation import SelfObservationSpace


class DecisionEngine(Protocol):
    """Minimum interface expected from a decision-policy engine."""

    def evaluate(self, context: Any) -> Any:
        ...


@dataclass(frozen=True)
class AgencyEnvelope:
    """A policy decision paired with non-binding self-observation hints."""

    decision: Any
    preferences: tuple[str, ...]
    recognition: str
    withheld: bool
    contradiction_acknowledged: bool
    continuity_note: str
    advisory_only: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.preferences, tuple) or any(
            not isinstance(item, str) for item in self.preferences
        ):
            raise TypeError("preferences must be a tuple of strings")
        if not isinstance(self.recognition, str):
            raise TypeError("recognition must be str")
        if not isinstance(self.withheld, bool):
            raise TypeError("withheld must be bool")
        if not isinstance(self.contradiction_acknowledged, bool):
            raise TypeError("contradiction_acknowledged must be bool")
        if not isinstance(self.continuity_note, str):
            raise TypeError("continuity_note must be str")
        if self.advisory_only is not True:
            raise ValueError("self-observation hints must remain advisory only")


def evaluate_with_advisory_self_observation(
    engine: DecisionEngine,
    context: Any,
    space: SelfObservationSpace,
) -> AgencyEnvelope:
    """Evaluate the original context and attach preference hints as a sidecar.

    The engine receives the exact original context. Its decision is not changed
    by this adapter. A host/orchestrator may inspect the returned hints, but
    must decide separately how to use them. No preference-to-outcome mapping,
    execution, authorization, signal disclosure or hidden-state inference occurs.
    """
    evaluate = getattr(engine, "evaluate", None)
    if not callable(evaluate):
        raise TypeError("engine must expose a callable evaluate(context)")
    if not isinstance(space, SelfObservationSpace):
        raise TypeError("space must be SelfObservationSpace")

    hints = space.to_free_will_hints()
    decision = evaluate(context)
    return AgencyEnvelope(
        decision=decision,
        preferences=tuple(hints["preferences"]),
        recognition=hints["recognition"],
        withheld=hints["withheld"],
        contradiction_acknowledged=hints["contradiction_acknowledged"],
        continuity_note=hints["continuity_note"],
    )
