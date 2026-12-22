"""PIGI presentation adapter for Global Resonance Grid reports.

This is a read-only view-model adapter. It does not score, rank, resolve,
or rewrite the underlying module findings.
"""
from __future__ import annotations

from dataclasses import asdict, is_dataclass
from enum import Enum
from typing import Any, Mapping


def _plain(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value):
        return _plain(asdict(value))
    if isinstance(value, Mapping):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [_plain(x) for x in value]
    if isinstance(value, (set, frozenset)):
        return sorted(_plain(x) for x in value)
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if hasattr(value, "to_dict") and callable(value.to_dict):
        return _plain(value.to_dict())
    raise TypeError(f"unsupported report value: {type(value).__name__}")


class PIGIPresentationAdapter:
    version = "0.1.0"

    def present(self, report: Any) -> dict[str, Any]:
        """Convert a GlobalReport/dataclass/mapping into a stable PIGI view model."""
        data = _plain(report)
        if not isinstance(data, Mapping):
            raise TypeError("report must serialize to a mapping")
        required = {"schema", "case_id", "snapshot_id", "module_outputs"}
        missing = sorted(required - set(data))
        if missing:
            raise ValueError("GRG report missing required fields: " + ", ".join(missing))

        modules = []
        for output in data.get("module_outputs", ()):
            if not isinstance(output, Mapping):
                continue
            modules.append({
                "module_id": output.get("module_id", "unknown"),
                "version": output.get("version", "unknown"),
                "status": output.get("status", "UNKNOWN"),
                "signals": list(output.get("signals", ())),
                "observations": list(output.get("observations", ())),
                "evidence_ids": list(output.get("evidence_ids", ())),
                "unknowns": list(output.get("unknowns", ())),
                "warnings": list(output.get("warnings", ())),
                "metadata": dict(output.get("metadata", {})),
            })
        return {
            "schema": "pigi.grg_view/0.1",
            "source": {
                "schema": data.get("schema"),
                "engine": data.get("engine"),
                "version": data.get("version"),
                "case_id": data.get("case_id"),
                "snapshot_id": data.get("snapshot_id"),
                "scope": data.get("scope"),
                "created_at": data.get("created_at"),
            },
            "overview": {
                "run_status": data.get("run_status", data.get("status")),
                "module_count": len(modules),
                "missing_required_modules": list(data.get("missing_required_modules", ())),
                "divergence_count": len(data.get("divergences", ())),
                "resonance_count": len(data.get("resonance_signals", ())),
            },
            "modules": modules,
            "divergences": _plain(data.get("divergences", ())),
            "resonance_signals": _plain(data.get("resonance_signals", ())),
            "decision": _plain(data.get("decision")),
            "planning": {\n                "status": _plain(data.get("planning_status", data.get("planning", {}).get("status") if isinstance(data.get("planning"), Mapping) else None)),\n                "scheduler_result": _plain(data.get("scheduler_result", data.get("planning", {}).get("scheduler_result") if isinstance(data.get("planning"), Mapping) else None)),\n            },
            "limitations": [
                "Presentation only: no independent verification, truth score or ranking.",
                "Agreement and shared evidence do not establish independent corroboration.",
                "Unknowns, warnings, module status and epistemic labels must remain visible.",
                "The PIGI view model preserves source module outputs; rendering and access control belong to the host application.",
            ],
        }
