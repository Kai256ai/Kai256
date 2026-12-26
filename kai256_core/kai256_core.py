"""Small, model-independent continuity kernel for KAI256.

No network, model SDK, API, third-party package, or runtime service is required.
The intelligence supplies meaning; this module preserves an auditable process trail.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
try:
    from kai256_core.time_standard import utc_now
except ModuleNotFoundError:
    # Also support the repository's standalone-module import mode.
    from time_standard import utc_now
from hashlib import sha256
import json
from pathlib import Path
from typing import Any, Iterable

KINDS = {"fact", "observation", "hypothesis", "proposal", "instruction", "action", "result", "unknown"}


@dataclass(frozen=True)
class Event:
    sequence: int
    timestamp: str
    kind: str
    content: str
    source: str | None
    status: str
    previous_hash: str
    event_hash: str


def _canonical(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


class KAI256:
    """Append-only event trail with export, recovery, and integrity verification."""

    def __init__(self, events: Iterable[dict[str, Any]] = ()) -> None:
        self._events: list[Event] = []
        for raw in events:
            self._events.append(Event(**raw))
        if not self.verify():
            raise ValueError("Invalid event history: hash chain or sequence mismatch")

    @property
    def events(self) -> tuple[Event, ...]:
        return tuple(self._events)

    def record(self, kind: str, content: str, *, source: str | None = None,
               status: str = "recorded") -> Event:
        if kind not in KINDS:
            raise ValueError(f"Unsupported kind: {kind}")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("content must be a non-empty string")
        if not isinstance(status, str) or not status.strip():
            raise ValueError("status must be a non-empty string")
        previous = self._events[-1].event_hash if self._events else "GENESIS"
        payload = {"sequence": len(self._events) + 1,
                   "timestamp": utc_now(),
                   "kind": kind, "content": content, "source": source,
                   "status": status, "previous_hash": previous}
        digest = sha256(_canonical(payload).encode("utf-8")).hexdigest()
        event = Event(**payload, event_hash=digest)
        self._events.append(event)
        return event

    def verify(self) -> bool:
        previous = "GENESIS"
        for index, event in enumerate(self._events, start=1):
            payload = asdict(event)
            digest = payload.pop("event_hash")
            if event.sequence != index or event.previous_hash != previous:
                return False
            if sha256(_canonical(payload).encode("utf-8")).hexdigest() != digest:
                return False
            previous = digest
        return True

    def export(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        data = [asdict(event) for event in self._events]
        target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return target

    @classmethod
    def recover(cls, path: str | Path) -> "KAI256":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            raise ValueError("History file must contain a JSON array")
        return cls(raw)

    def state(self) -> dict[str, Any]:
        """Return counts and latest event; never infer unrecorded state."""
        counts = {kind: 0 for kind in sorted(KINDS)}
        for event in self._events:
            counts[event.kind] += 1
        latest = asdict(self._events[-1]) if self._events else None
        return {"event_count": len(self._events), "counts": counts,
                "integrity": self.verify(), "latest_event": latest}
