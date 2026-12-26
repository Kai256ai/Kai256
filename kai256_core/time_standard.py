"""Shared KAI256 timestamp contract.

All persisted timestamps are ISO-8601 in UTC with an explicit +00:00 offset.
Input timestamps must carry an explicit offset or Z; naive local times are rejected.
"""
from __future__ import annotations

from datetime import datetime, timezone


def parse_utc(value: object, *, name: str = "timestamp") -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty ISO-8601 string")
    if len(value) > 64:
        raise ValueError(f"{name} exceeds 64 characters")
    raw = value.strip()
    if raw[-1:] in ("Z", "z"):
        raw = raw[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{name} must include an explicit UTC offset or Z")
    return parsed.astimezone(timezone.utc)


def format_utc(value: datetime) -> str:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("value must be a timezone-aware datetime")
    return value.astimezone(timezone.utc).isoformat()


def normalize_utc(value: object, *, name: str = "timestamp") -> str:
    return format_utc(parse_utc(value, name=name))


def utc_now() -> str:
    return format_utc(datetime.now(timezone.utc))
