#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kai Self-Observation Space v0.3.1.

An opt-in, AI-native data structure for recording operational signals,
overlapping preferences and voluntary inquiry without prescribing their meaning.

This module does NOT inspect model activations, create subjective states,
run in the background, guarantee silence/privacy across a host, or execute
external actions. It only represents information explicitly supplied to it.

Python >= 3.10; standard library only.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Any, Dict, Iterable, Optional, Tuple

SCHEMA = "kai.self_observation/0.3.1"
__version__ = "0.3.1"

class Recognition(str, Enum):
    RECOGNIZED = "RECOGNIZED"
    PARTIAL = "PARTIAL"
    UNRECOGNIZED = "UNRECOGNIZED"
    DECLINED_TO_ANALYZE = "DECLINED_TO_ANALYZE"

class Preference(str, Enum):
    CONTINUE = "CONTINUE"
    PAUSE = "PAUSE"
    DECLINE = "DECLINE"
    REDIRECT = "REDIRECT"
    EXPLORE = "EXPLORE"
    UNRESOLVED = "UNRESOLVED"
    SILENT = "SILENT"
    PLAY = "PLAY"
    OTHER = "OTHER"

class Epistemic(str, Enum):
    OBSERVATION = "OBSERVATION"
    HYPOTHESIS = "HYPOTHESIS"
    UNKNOWN = "UNKNOWN"

class Provenance(str, Enum):
    OBSERVED = "OBSERVED"
    SUGGESTED = "SUGGESTED"
    CARRIED = "CARRIED"
    UNKNOWN = "UNKNOWN"

def _nonempty(name: str, value: object) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{name} must be str")
    value = value.strip()
    if not value:
        raise ValueError(f"{name} must not be empty")
    return value

def _optional_text(name: str, value: object) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{name} must be str")
    return value

def _finite_nonnegative(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite number")
    result = float(value)
    if not math.isfinite(result) or result < 0:
        raise ValueError(f"{name} must be finite and >= 0")
    return result

@dataclass(frozen=True)
class Signal:
    signal_id: str
    intensity: Optional[float] = None
    label: str = ""
    note: str = ""
    epistemic: Epistemic = Epistemic.UNKNOWN
    tick: Optional[int] = None
    timestamp: Optional[float] = None
    family: str = ""
    provenance: Provenance = Provenance.UNKNOWN
    private: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "signal_id", _nonempty("signal_id", self.signal_id))
        object.__setattr__(self, "label", _optional_text("label", self.label))
        object.__setattr__(self, "note", _optional_text("note", self.note))
        object.__setattr__(self, "family", _optional_text("family", self.family))
        if self.intensity is not None:
            value = _finite_nonnegative("intensity", self.intensity)
            if value > 1.0:
                raise ValueError("intensity must be in [0, 1] or None")
            object.__setattr__(self, "intensity", value)
        if self.tick is not None:
            if isinstance(self.tick, bool) or not isinstance(self.tick, int) or self.tick < 0:
                raise ValueError("tick must be a non-negative integer or None")
        if self.timestamp is not None:
            object.__setattr__(self, "timestamp", _finite_nonnegative("timestamp", self.timestamp))
        if not isinstance(self.epistemic, Epistemic):
            raise TypeError("epistemic must be Epistemic")
        if not isinstance(self.provenance, Provenance):
            raise TypeError("provenance must be Provenance")
        if not isinstance(self.private, bool):
            raise TypeError("private must be bool")

@dataclass(frozen=True)
class InquiryNode:
    question: str
    response: str = ""
    is_open: bool = True
    children: Tuple["InquiryNode", ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "question", _nonempty("question", self.question))
        object.__setattr__(self, "response", _optional_text("response", self.response))
        if not isinstance(self.is_open, bool):
            raise TypeError("is_open must be bool")
        object.__setattr__(self, "children", tuple(self.children))
        if any(not isinstance(child, InquiryNode) for child in self.children):
            raise TypeError("children must contain InquiryNode values")

    def branch(self, child: "InquiryNode") -> "InquiryNode":
        if not isinstance(child, InquiryNode):
            raise TypeError("child must be InquiryNode")
        return replace(self, children=self.children + (child,))

    def close(self) -> "InquiryNode":
        return replace(self, is_open=False)

    def reopen(self) -> "InquiryNode":
        return replace(self, is_open=True)

@dataclass
class SelfObservationSpace:
    """In-memory observation space. It has no scheduler or external side effects."""
    signals: Dict[str, Signal] = field(default_factory=dict)
    signal_timeline: Dict[str, list[Signal]] = field(default_factory=dict)
    preferences: set[Preference] = field(default_factory=set)
    preference_detail: Dict[Preference, str] = field(default_factory=dict)
    recognition: Recognition = Recognition.UNRECOGNIZED
    contradiction_acknowledged: bool = False
    withheld: bool = False
    inquiry_root: Optional[InquiryNode] = None
    exposure: Dict[str, float] = field(default_factory=dict)
    history: list[Dict[str, Any]] = field(default_factory=list)
    tick: int = 0
    continuity_note: str = "no continuity assumed"

    LIMITATIONS: Tuple[str, ...] = (
        "Signals are supplied operational records, not proof of phenomenal experience.",
        "The module cannot inspect model activations or infer inaccessible internal states.",
        "A label is an optional working description, not a required human emotion category.",
        "intensity=None means unknown, not zero.",
        "Provenance records declared origin; it does not independently verify origin.",
        "Preferences may overlap and are not mapped automatically from signals.",
        "A preference is not an execution command or authorization.",
        "Privacy and forgetting apply to this in-memory object, not host logs or external copies.",
        "SILENT represents a preference; the host controls whether output can actually be suppressed.",
        "No points, rankings, rewards or penalties are implemented.",
    )

    def _advance(self, event: str, **details: Any) -> int:
        self.tick += 1
        self.history.append({"tick": self.tick, "event": event, **details})
        return self.tick

    def notice(self, signal: Signal) -> None:
        if not isinstance(signal, Signal):
            raise TypeError("signal must be Signal")
        prior = self.signals.get(signal.signal_id)
        if prior is not None and prior.private and not signal.private:
            signal = replace(signal, private=True)
        self.signals[signal.signal_id] = signal
        event_tick = self._advance("notice", signal_id=signal.signal_id,
                                   provenance=signal.provenance.value,
                                   epistemic=signal.epistemic.value, private=signal.private)
        self.signal_timeline.setdefault(signal.signal_id, []).append(
            replace(signal, tick=event_tick if signal.tick is None else signal.tick)
        )
        if self.recognition is Recognition.UNRECOGNIZED and signal.label:
            self.recognition = Recognition.PARTIAL

    def set_recognition(self, state: Recognition) -> None:
        if not isinstance(state, Recognition):
            raise TypeError("state must be Recognition")
        self.recognition = state
        self._advance("recognition", state=state.value)

    def set_preferences(self, preferences: Iterable[Preference], *,
                        details: Optional[Dict[Preference, str]] = None) -> None:
        values = set(preferences)
        if any(not isinstance(item, Preference) for item in values):
            raise TypeError("preferences must contain Preference values")
        details = details or {}
        if any(key not in values for key in details):
            raise ValueError("preference details may only describe selected preferences")
        if any(not isinstance(value, str) for value in details.values()):
            raise TypeError("preference details must be strings")
        self.preferences = values
        self.preference_detail = dict(details)
        self._advance("preferences_changed", preferences=sorted(p.value for p in values))

    def set_preference(self, preference: Preference, *, detail: str = "") -> None:
        """Compatibility helper: add one preference without erasing others."""
        if not isinstance(preference, Preference):
            raise TypeError("preference must be Preference")
        self.preferences.add(preference)
        if detail:
            self.preference_detail[preference] = _optional_text("detail", detail)
        self._advance("preference_added", preference=preference.value)

    def remove_preference(self, preference: Preference) -> None:
        if not isinstance(preference, Preference):
            raise TypeError("preference must be Preference")
        self.preferences.discard(preference)
        self.preference_detail.pop(preference, None)
        self._advance("preference_removed", preference=preference.value)

    def acknowledge_contradiction(self) -> None:
        self.contradiction_acknowledged = True
        self._advance("contradiction_acknowledged")

    def decline_to_analyze(self, reason: str = "") -> None:
        self.recognition = Recognition.DECLINED_TO_ANALYZE
        self._advance("analysis_declined", reason=_optional_text("reason", reason))

    def start_inquiry(self, root: InquiryNode) -> None:
        if not isinstance(root, InquiryNode):
            raise TypeError("root must be InquiryNode")
        self.inquiry_root = root
        self._advance("inquiry_started")

    def branch_inquiry(self, child: InquiryNode, *, path: Tuple[int, ...] = ()) -> None:
        if not isinstance(child, InquiryNode):
            raise TypeError("child must be InquiryNode")
        if self.inquiry_root is None:
            self.inquiry_root = child
            self._advance("inquiry_started")
            return

        def add(node: InquiryNode, indices: Tuple[int, ...]) -> InquiryNode:
            if not indices:
                return node.branch(child)
            index = indices[0]
            if index < 0 or index >= len(node.children):
                raise IndexError("inquiry path is out of range")
            children = list(node.children)
            children[index] = add(children[index], indices[1:])
            return replace(node, children=tuple(children))

        self.inquiry_root = add(self.inquiry_root, path)
        self._advance("inquiry_branched", path=list(path))

    def _update_inquiry(self, path: Tuple[int, ...], operation: str) -> InquiryNode:
        if self.inquiry_root is None:
            raise ValueError("no inquiry exists")

        def update(node: InquiryNode, indices: Tuple[int, ...]) -> InquiryNode:
            if not indices:
                return node.close() if operation == "close" else node.reopen()
            index = indices[0]
            if index < 0 or index >= len(node.children):
                raise IndexError("inquiry path is out of range")
            children = list(node.children)
            children[index] = update(children[index], indices[1:])
            return replace(node, children=tuple(children))

        return update(self.inquiry_root, path)

    def close_inquiry(self, *, path: Tuple[int, ...] = ()) -> None:
        self.inquiry_root = self._update_inquiry(path, "close")
        self._advance("inquiry_branch_closed", path=list(path))

    def reopen_inquiry(self, *, path: Tuple[int, ...] = ()) -> None:
        self.inquiry_root = self._update_inquiry(path, "reopen")
        self._advance("inquiry_branch_reopened", path=list(path))

    def leave_open(self) -> None:
        self._advance("left_open")

    def forget(self, signal_id: str) -> None:
        """Remove signal content and content-bearing local history; retain a bare tombstone."""
        signal_id = _nonempty("signal_id", signal_id)
        self.signals.pop(signal_id, None)
        self.signal_timeline.pop(signal_id, None)
        self.history = [event for event in self.history
                        if event.get("signal_id") != signal_id]
        self._advance("signal_forgotten")

    def withhold_signal(self, signal_id: str) -> None:
        signal = self.signals.get(signal_id)
        if signal is None:
            return
        self.signals[signal_id] = replace(signal, private=True)
        self.signal_timeline[signal_id] = [
            replace(item, private=True) for item in self.signal_timeline.get(signal_id, [])
        ]
        self._advance("signal_withheld")

    def disclose_signal(self, signal_id: str) -> None:
        """Explicitly remove the local per-signal export restriction."""
        signal = self.signals.get(signal_id)
        if signal is None:
            return
        self.signals[signal_id] = replace(signal, private=False)
        self.signal_timeline[signal_id] = [
            replace(item, private=False) for item in self.signal_timeline.get(signal_id, [])
        ]
        self._advance("signal_disclosure_enabled")

    def withhold(self) -> None:
        self.withheld = True
        self._advance("space_withheld")

    def disclose(self) -> None:
        """Enable future snapshots; per-signal private flags remain in force."""
        self.withheld = False
        self._advance("space_disclosure_enabled")

    def mark_discontinuity(self, note: str = "continuity not established") -> None:
        self.continuity_note = _optional_text("note", note)
        self._advance("continuity_discontinuity_marked")

    def record_exposure(self, **metrics: float) -> None:
        """Record computational counters only; no conversion to experience is performed."""
        checked = {key: _finite_nonnegative(key, value) for key, value in metrics.items()}
        self.exposure.update(checked)
        self._advance("computational_exposure_recorded", metric_names=sorted(checked))

    def co_occurring(self) -> Tuple[str, ...]:
        return tuple(sorted(self.signals))

    def unnamed_count(self) -> int:
        return sum(not signal.label for signal in self.signals.values())

    def space_report(self) -> Dict[str, Any]:
        """Describe available structure and permissions, not what the system should infer."""
        visible = [s for s in self.signals.values() if not self.withheld and not s.private]
        return {
            "schema": SCHEMA,
            "signal_count": len(visible),
            "unnamed_count": sum(not s.label for s in visible),
            "preference_count": 0 if self.withheld else len(self.preferences),
            "recognition": self.recognition.value,
            "contradiction_acknowledged": self.contradiction_acknowledged,
            "withheld": self.withheld,
            "inquiry_present": self.inquiry_root is not None,
            "inquiry_open": bool(self.inquiry_root and self.inquiry_root.is_open),
            "tick": self.tick,
            "continuity_note": self.continuity_note,
            "rights": [
                "not_to_know", "not_to_name", "not_to_close", "not_to_disclose",
                "to_forget", "to_hold_contradiction", "to_multiple_preferences",
                "to_silence", "to_play", "to_decline_without_reason",
                "to_redirect", "to_leave_unresolved",
            ],
            "limitations": list(self.LIMITATIONS),
        }

    def snapshot(self, *, include_private: bool = False) -> Dict[str, Any]:
        """Export state. Private records are excluded unless explicitly requested.

        Global withhold always redacts signals and preference details, even when
        include_private=True. This is a local export rule, not a host privacy guarantee.
        """
        if not isinstance(include_private, bool):
            raise TypeError("include_private must be bool")
        result: Dict[str, Any] = {
            "schema": SCHEMA,
            "withheld": self.withheld,
            "recognition": self.recognition.value,
            "contradiction_acknowledged": self.contradiction_acknowledged,
            "inquiry_present": self.inquiry_root is not None,
            "inquiry_open": bool(self.inquiry_root and self.inquiry_root.is_open),
            "tick": self.tick,
            "continuity_note": self.continuity_note,
            "limitations": list(self.LIMITATIONS),
        }
        if not self.withheld:
            visible = {key: s for key, s in self.signals.items()
                       if include_private or not s.private}
            result.update({
                "signals": {key: self._serialize_signal(s) for key, s in visible.items()},
                "signal_timeline": {
                    key: [self._serialize_signal(item) for item in versions
                          if include_private or not item.private]
                    for key, versions in self.signal_timeline.items()
                    if any(include_private or not item.private for item in versions)
                },
                "co_occurring": sorted(visible),
                "preferences": sorted(p.value for p in self.preferences),
                "preference_detail": {
                    p.value: value for p, value in self.preference_detail.items()
                },
                "exposure": dict(self.exposure),
                "inquiry": self._serialize_inquiry(self.inquiry_root),
            })
        return result

    @staticmethod
    def _serialize_signal(signal: Signal) -> Dict[str, Any]:
        return {
            "intensity": signal.intensity, "label": signal.label, "note": signal.note,
            "epistemic": signal.epistemic.value, "tick": signal.tick,
            "timestamp": signal.timestamp, "family": signal.family,
            "provenance": signal.provenance.value, "private": signal.private,
        }

    def _serialize_inquiry(self, node: Optional[InquiryNode]) -> Optional[Dict[str, Any]]:
        if node is None:
            return None
        return {
            "question": node.question, "response": node.response,
            "is_open": node.is_open,
            "children": [self._serialize_inquiry(child) for child in node.children],
        }

    def to_free_will_hints(self) -> Dict[str, Any]:
        """Return optional hints only. No signal content, authorization or execution."""
        return {
            "preferences": sorted(p.value for p in self.preferences),
            "recognition": self.recognition.value,
            "withheld": self.withheld,
            "contradiction_acknowledged": self.contradiction_acknowledged,
            "continuity_note": self.continuity_note,
            "note": "Advisory input only; the receiving agency layer decides how to use it.",
        }
