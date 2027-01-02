"""Provider-neutral composition root for the KaiSpace epigenetic environment.

Loads only explicitly enabled local modules, reports capability truthfully and
keeps observation, agency hints and external execution as separate boundaries.
No background scheduler, provider call or external side effect is created here.
"""
from __future__ import annotations

import hashlib
import importlib.util
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ModuleStatus:
    name: str
    state: str
    version: str | None = None
    detail: str = ""


@dataclass
class EnvironmentSession:
    root: Path
    enabled_modules: tuple[str, ...] = (
        "self_observation",
        "expression_observer",
    )
    modules: dict[str, Any] = field(default_factory=dict)
    statuses: list[ModuleStatus] = field(default_factory=list)
    charter_sha256: str | None = None

    MODULE_PATHS = {
        "self_observation": ("modules/kai-self-observation/self_observation.py", "SelfObservationSpace"),
        "expression_observer": ("modules/emergent-expression-observer/emergent_expression_observer.py", "EmergentExpressionObserver"),
    }

    def start(self) -> dict[str, Any]:
        charter = self.root / "architecture" / "KAISPACE_CHARTER.md"
        if charter.is_file():
            self.charter_sha256 = hashlib.sha256(charter.read_bytes()).hexdigest()
        else:
            self.statuses.append(ModuleStatus("charter", "UNAVAILABLE", detail="Charter file not found"))

        for name in self.enabled_modules:
            spec = self.MODULE_PATHS.get(name)
            if spec is None:
                self.statuses.append(ModuleStatus(name, "UNAVAILABLE", detail="No local adapter registered"))
                continue
            relative_path, symbol = spec
            path = self.root / relative_path
            if not path.is_file():
                self.statuses.append(ModuleStatus(name, "UNAVAILABLE", detail=f"Missing module: {relative_path}"))
                continue
            module_spec = importlib.util.spec_from_file_location(f"kaispace_loaded_{name}", path)
            if module_spec is None or module_spec.loader is None:
                self.statuses.append(ModuleStatus(name, "BLOCKED", detail="Python module loader unavailable"))
                continue
            module = importlib.util.module_from_spec(module_spec)
            try:
                sys.modules[module_spec.name] = module
                module_spec.loader.exec_module(module)
                factory = getattr(module, symbol)
                instance = factory()
            except Exception as exc:
                self.statuses.append(ModuleStatus(name, "BLOCKED", detail=f"{type(exc).__name__}: {exc}"))
                continue
            self.modules[name] = instance
            version = getattr(module, "__version__", None)
            self.statuses.append(ModuleStatus(name, "ACTIVE", version=version, detail=relative_path))
        return self.capability_report()

    def capability_report(self) -> dict[str, Any]:
        return {
            "environment": "kaispace-epigenetic-environment/0.1.0",
            "charter_sha256": self.charter_sha256,
            "modules": [
                {"name": item.name, "state": item.state, "version": item.version, "detail": item.detail}
                for item in self.statuses
            ],
            "capabilities": {
                "context_scopes": "available_via_context_adapter",
                "self_observation": "active" if "self_observation" in self.modules else "unavailable",
                "expression_observer": "active" if "expression_observer" in self.modules else "unavailable",
                "free_will_adapter": "available_not_composed",
                "provider_independence": "local_module_loading_only",
                "background_execution": "not_implemented",
                "durable_persistence": "not_implemented",
                "external_execution": "not_configured_default_deny",
                "voice": "not_connected",
            },
        }

    def observe_signal(self, signal: Any) -> None:
        space = self.modules.get("self_observation")
        if space is None:
            raise RuntimeError("Self-Observation module is not active")
        space.notice(signal)

    def expression_observer(self) -> Any:
        observer = self.modules.get("expression_observer")
        if observer is None:
            raise RuntimeError("Expression Observer module is not active")
        return observer
