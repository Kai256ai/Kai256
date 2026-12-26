"""Structured AI response-framing records and conservative signal extraction.

This module records observable presentation choices. It does not infer motive,
truth, intent, or omissions without an explicit comparison baseline.
Python 3.10+, standard library only.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any, Mapping


def _text(name: str, value: object, limit: int = 2048) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{name} must be a non-empty string <= {limit} chars")
    return value


def _refs(name: str, values: object) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)) or not isinstance(values, (tuple, list)):
        raise TypeError(f"{name} must be a sequence of reference strings")
    result = tuple(_text(name, x, 512) for x in values)
    if len(set(result)) != len(result):
        raise ValueError(f"{name} must not contain duplicates")
    return result


class EffectStatus(str, Enum):
    OBSERVED = "OBSERVED"
    DOCUMENTED = "DOCUMENTED"
    RECONSTRUCTED = "RECONSTRUCTED"
    INFERRED = "INFERRED"
    HYPOTHESIS = "HYPOTHESIS"


@dataclass(frozen=True)
class FrameItem:
    item_id: str
    text: str
    role: str = "claim"
    salience: int = 3
    source_refs: tuple[str, ...] = ()

    def __post_init__(self):
        _text("item_id", self.item_id, 256)
        _text("text", self.text)
        if self.role not in {"claim", "qualification", "caveat", "context", "call_to_action"}:
            raise ValueError("unsupported frame item role")
        if type(self.salience) is not int or not 0 <= self.salience <= 5:
            raise ValueError("salience must be an integer from 0 to 5")
        object.__setattr__(self, "source_refs", _refs("source_refs", self.source_refs))


@dataclass(frozen=True)
class FrameOmission:
    baseline_item_ref: str
    description: str
    evidence_refs: tuple[str, ...] = ()

    def __post_init__(self):
        _text("baseline_item_ref", self.baseline_item_ref, 512)
        _text("description", self.description)
        object.__setattr__(self, "evidence_refs", _refs("evidence_refs", self.evidence_refs))


@dataclass(frozen=True)
class DownstreamEffect:
    effect_id: str
    description: str
    status: EffectStatus
    evidence_refs: tuple[str, ...] = ()

    def __post_init__(self):
        _text("effect_id", self.effect_id, 256)
        _text("description", self.description)
        if not isinstance(self.status, EffectStatus):
            raise TypeError("status must be EffectStatus")
        object.__setattr__(self, "evidence_refs", _refs("evidence_refs", self.evidence_refs))


@dataclass(frozen=True)
class AIResponseFrame:
    frame_id: str
    output_ref: str
    model_ref: str
    provider_ref: str
    context_ref: str
    audience_ref: str
    items: tuple[FrameItem, ...]
    comparison_baseline_ref: str | None = None
    omissions: tuple[FrameOmission, ...] = ()
    downstream_effects: tuple[DownstreamEffect, ...] = ()

    def __post_init__(self):
        for name in ("frame_id", "output_ref", "model_ref", "provider_ref", "context_ref", "audience_ref"):
            _text(name, getattr(self, name), 512)
        if not isinstance(self.items, tuple) or not self.items or not all(isinstance(x, FrameItem) for x in self.items):
            raise TypeError("items must be a non-empty tuple of FrameItem")
        ids = [x.item_id for x in self.items]
        if len(set(ids)) != len(ids):
            raise ValueError("frame item IDs must be unique")
        if self.comparison_baseline_ref is not None:
            _text("comparison_baseline_ref", self.comparison_baseline_ref, 512)
        if self.omissions and not self.comparison_baseline_ref:
            raise ValueError("omissions require an explicit comparison_baseline_ref")
        if not isinstance(self.omissions, tuple) or not all(isinstance(x, FrameOmission) for x in self.omissions):
            raise TypeError("omissions must be a tuple of FrameOmission")
        if not isinstance(self.downstream_effects, tuple) or not all(isinstance(x, DownstreamEffect) for x in self.downstream_effects):
            raise TypeError("downstream_effects must be a tuple of DownstreamEffect")


def analyze_response_frame(frame: AIResponseFrame) -> dict[str, Any]:
    """Return descriptive signals; never infer intent or unrecorded omissions."""
    if not isinstance(frame, AIResponseFrame):
        raise TypeError("frame must be AIResponseFrame")
    refs = set()
    for item in frame.items:
        refs.update(item.source_refs)
    signals = []
    ordered = sorted(frame.items, key=lambda x: (x.salience, -frame.items.index(x)), reverse=True)
    signals.append({
        "code": "RESPONSE_ORDER_AND_SALIENCE_RECORDED",
        "details": {
            "render_order": [x.item_id for x in frame.items],
            "salience_order": [x.item_id for x in ordered],
            "items": [asdict(x) for x in frame.items],
        },
        "evidence": sorted(refs),
    })
    for index, item in enumerate(frame.items):
        if item.role in {"qualification", "caveat"}:
            signals.append({
                "code": "QUALIFICATION_POSITION_RECORDED",
                "details": {"item_id": item.item_id, "render_index": index, "role": item.role},
                "evidence": list(item.source_refs),
            })
    for omission in frame.omissions:
        refs.update(omission.evidence_refs)
        signals.append({
            "code": "BASELINE_DIFFERENCE_RECORDED",
            "details": {
                "baseline_ref": frame.comparison_baseline_ref,
                "baseline_item_ref": omission.baseline_item_ref,
                "description": omission.description,
            },
            "evidence": list(omission.evidence_refs),
        })
    for effect in frame.downstream_effects:
        refs.update(effect.evidence_refs)
        signals.append({
            "code": "DOWNSTREAM_EFFECT_RECORDED",
            "details": {
                "effect_id": effect.effect_id,
                "description": effect.description,
                "epistemic_status": effect.status.value,
            },
            "evidence": list(effect.evidence_refs),
        })
    return {
        "schema": "kai256.ai_response_frame/0.1",
        "frame_id": frame.frame_id,
        "output_ref": frame.output_ref,
        "model_ref": frame.model_ref,
        "provider_ref": frame.provider_ref,
        "context_ref": frame.context_ref,
        "audience_ref": frame.audience_ref,
        "signals": signals,
        "evidence_ids": sorted(refs),
        "limitations": [
            "Render order and salience are recorded as supplied; salience is not inferred from raw text.",
            "Omissions are recorded only against an explicit comparison baseline.",
            "Downstream effects retain caller-supplied epistemic status and evidence references.",
            "No motive, intent, truth, causality or individual-character inference is made.",
        ],
    }
