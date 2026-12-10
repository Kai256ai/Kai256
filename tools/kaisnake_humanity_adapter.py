"""Runtime adapter for the existing Humanity Lens; no changes to its source."""
import importlib.util
import sys
from pathlib import Path

class Adapter:
    def __init__(self):
        path = Path(__file__).resolve().parents[1] / "modules/humanity-lens/humanity_timeline.py"
        spec = importlib.util.spec_from_file_location("_kaisnake_humanity_core", path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        self.timeline = module.HumanityTimeline()
    def health(self):
        report = self.timeline.analyze("runtime-probe", [])
        return report["subject"] == "runtime-probe" and report["claims"] == []

def create():
    return Adapter()
