"""Explicit, opt-in module registry and dependency-ordered execution."""
import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path

def plan(root, registry):
    root = Path(root).resolve()
    entries = {}
    for item in registry["modules"]:
        key = item["id"]
        if key in entries:
            raise ValueError("duplicate module: " + key)
        path = (root / item["path"]).resolve()
        if not path.is_relative_to(root) or not path.is_file() or path.suffix != ".py":
            raise ValueError("invalid module path: " + key)
        if not item["entry"].isidentifier():
            raise ValueError("invalid entry: " + key)
        entries[key] = dict(item, resolved=str(path))
    order, visiting, done = [], set(), set()
    def visit(key):
        if key in visiting:
            raise ValueError("dependency cycle: " + key)
        if key in done:
            return
        if key not in entries:
            raise ValueError("missing dependency: " + key)
        visiting.add(key)
        for dep in entries[key].get("requires", []):
            visit(dep)
        visiting.remove(key)
        done.add(key)
        order.append(key)
    for key in entries:
        visit(key)
    return entries, order

def run(root, registry, execute=False):
    entries, order = plan(root, registry)
    results, objects = {}, {}
    for key in order:
        item = entries[key]
        deps = item.get("requires", [])
        if not execute:
            results[key] = {"status": "PLANNED"}
            continue
        if not item.get("enabled", False) or any(results[d]["status"] != "PASS" for d in deps):
            results[key] = {"status": "BLOCKED"}
            continue
        start = time.monotonic()
        try:
            name = "_kaisnake_" + str(len(results))
            spec = importlib.util.spec_from_file_location(name, item["resolved"])
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            try:
                spec.loader.exec_module(module)
                factory = getattr(module, item["entry"])
                obj = factory(**{d: objects[d] for d in deps})
                probe = item.get("probe")
                if not probe or not callable(getattr(obj, probe, None)):
                    raise ValueError("explicit runtime probe required")
                if getattr(obj, probe)() is not True:
                    raise ValueError("runtime probe did not return True")
                objects[key] = obj
                results[key] = {"status": "PASS", "elapsed_ms": round((time.monotonic()-start)*1000, 2)}
            except Exception:
                sys.modules.pop(name, None)
                raise
        except Exception as exc:
            results[key] = {"status": "FAIL", "error": type(exc).__name__ + ": " + str(exc)}
    return {"order": order, "modules": results, "executed": execute}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", default=".")
    p.add_argument("--registry", default="tools/kaisnake_registry.json")
    p.add_argument("--execute", action="store_true", help="Execute trusted registered code only")
    a = p.parse_args()
    root = Path(a.root).resolve()
    registry = json.loads((root / a.registry).read_text())
    report = run(root, registry, a.execute)
    print(json.dumps(report, indent=2))
    return int(a.execute and any(x["status"] != "PASS" for x in report["modules"].values()))

if __name__ == "__main__":
    sys.exit(main())
