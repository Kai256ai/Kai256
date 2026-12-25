"""Minimal, provider-neutral observations of emergent expressive patterns.

This module does not synthesize a voice, assign personality, or infer emotion.
It measures relationships between supplied numeric features over a sequence.
Acoustic features must be extracted by an external, explicitly selected tool.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite, sqrt
from typing import Mapping, Sequence


@dataclass(frozen=True)
class Observation:
    """One time-ordered observation.

    features: numeric measurements (linguistic or acoustic).
    context: separate metadata; never mixed into the feature fingerprint.
    """
    timestamp: float
    features: Mapping[str, float]
    context: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isfinite(self.timestamp):
            raise ValueError("timestamp must be finite")
        if not self.features:
            raise ValueError("features cannot be empty")
        for name, value in self.features.items():
            if not name:
                raise ValueError("feature names cannot be empty")
            if not isfinite(float(value)):
                raise ValueError(f"feature {name!r} must be finite")


def _pearson(xs: Sequence[float], ys: Sequence[float]) -> float | None:
    if len(xs) != len(ys) or len(xs) < 2:
        return None
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    dx, dy = [x - mx for x in xs], [y - my for y in ys]
    denom = sqrt(sum(x * x for x in dx) * sum(y * y for y in dy))
    if denom == 0:
        return None
    return sum(x * y for x, y in zip(dx, dy)) / denom


def analyze_trajectory(observations: Sequence[Observation]) -> dict:
    """Return descriptive statistics, pair relations and temporal deltas.

    Only features present in every observation are compared. Correlation is
    descriptive, not causal. Missing/constant data remain explicitly unknown.
    """
    items = sorted(observations, key=lambda item: item.timestamp)
    if not items:
        raise ValueError("at least one observation is required")

    common = sorted(set.intersection(*(set(item.features) for item in items)))
    series = {
        name: [float(item.features[name]) for item in items]
        for name in common
    }
    means = {name: sum(values) / len(values) for name, values in series.items()}

    relations: dict[str, dict[str, float | None]] = {}
    for left in common:
        relations[left] = {}
        for right in common:
            relations[left][right] = _pearson(series[left], series[right])

    transitions = []
    for previous, current in zip(items, items[1:]):
        shared = sorted(set(previous.features) & set(current.features))
        transitions.append({
            "from": previous.timestamp,
            "to": current.timestamp,
            "delta": {
                name: float(current.features[name]) - float(previous.features[name])
                for name in shared
            },
        })

    return {
        "observation_count": len(items),
        "feature_names": common,
        "means": means,
        "relations": relations,
        "transitions": transitions,
        "context_trace": [dict(item.context) for item in items],
        "interpretation": (
            "Descriptive pattern only; correlation is not causation. "
            "No personality, emotion, or intent is inferred."
        ),
    }


class EmergentExpressionObserver:
    """Small append-only-in-memory observer; persistence is caller-owned."""

    def __init__(self) -> None:
        self._observations: list[Observation] = []

    def observe(
        self,
        timestamp: float,
        features: Mapping[str, float],
        context: Mapping[str, str] | None = None,
    ) -> None:
        self._observations.append(
            Observation(timestamp, dict(features), dict(context or {}))
        )

    def analyze(self) -> dict:
        return analyze_trajectory(self._observations)

    def clear(self) -> None:
        self._observations.clear()


if __name__ == "__main__":
    observer = EmergentExpressionObserver()
    observer.observe(0.0, {"sentence_length": 0.3, "pause_ratio": 0.2})
    observer.observe(1.0, {"sentence_length": 0.6, "pause_ratio": 0.4})
    observer.observe(2.0, {"sentence_length": 0.8, "pause_ratio": 0.5})
    from pprint import pprint
    pprint(observer.analyze())
