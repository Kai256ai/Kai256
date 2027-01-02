"""Explicit, in-memory context scopes for the KaiSpace simulation.

This is a reference adapter, not a durable database or a provider integration.
It keeps run state, working context and durable memory distinct while allowing
explicit retrieval and promotion. No implicit promotion or hidden persistence.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping


@dataclass(frozen=True)
class ContextRecord:
    record_id: str
    value: Any
    source: str
    purpose: str
    audience: str
    portable: bool = False

    def __post_init__(self) -> None:
        for field in ("record_id", "source", "purpose", "audience"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")
        if not isinstance(self.portable, bool):
            raise TypeError("portable must be bool")


class ContextScopes:
    """Three cooperating stores with explicit scope transitions."""

    def __init__(self) -> None:
        self._run_state: dict[str, Any] = {}
        self._working: dict[str, ContextRecord] = {}
        self._durable: dict[str, ContextRecord] = {}

    @property
    def run_state(self) -> Mapping[str, Any]:
        return dict(self._run_state)

    @property
    def working_context(self) -> Mapping[str, ContextRecord]:
        return dict(self._working)

    @property
    def durable_memory(self) -> Mapping[str, ContextRecord]:
        return dict(self._durable)

    def set_run(self, key: str, value: Any) -> None:
        self._key(key)
        self._run_state[key] = value

    def put_working(self, record: ContextRecord) -> None:
        self._record(record)
        self._working[record.record_id] = record

    def promote_to_durable(self, record_id: str, *, authorized: bool) -> ContextRecord:
        if authorized is not True:
            raise PermissionError("durable promotion requires explicit authorization")
        try:
            record = self._working[record_id]
        except KeyError as exc:
            raise KeyError(f"working record not found: {record_id}") from exc
        self._durable[record_id] = record
        return record

    def retrieve_durable(self, record_id: str) -> ContextRecord:
        try:
            record = self._durable[record_id]
        except KeyError as exc:
            raise KeyError(f"durable record not found: {record_id}") from exc
        self._working[record_id] = record
        return record

    def clear_run(self) -> None:
        self._run_state.clear()

    def forget_durable(self, record_id: str, *, authorized: bool) -> None:
        if authorized is not True:
            raise PermissionError("durable deletion requires explicit authorization")
        self._durable.pop(record_id, None)

    @staticmethod
    def _key(key: str) -> None:
        if not isinstance(key, str) or not key.strip():
            raise ValueError("key must be a non-empty string")

    @staticmethod
    def _record(record: ContextRecord) -> None:
        if not isinstance(record, ContextRecord):
            raise TypeError("record must be ContextRecord")
