"""KaiSnake 3.0 — non-destructive repository inventory and integration planner."""
import ast
import hashlib
import json
import sys
from pathlib import Path
from collections import defaultdict

def scan(root):
    root = Path(root).resolve()
    files = {}
    hashes = defaultdict(list)
    errors = []
    for p in sorted(root.rglob("*.py")):
        if p.is_symlink() or any(x.startswith(".") or x in {"venv", "__pycache__", "node_modules"} for x in p.relative_to(root).parts):
            continue
        name = p.relative_to(root).as_posix()
        try:
            raw = p.read_bytes()
            tree = ast.parse(raw, filename=name)
        except (OSError, SyntaxError, ValueError) as e:
            errors.append({"file": name, "error": str(e)})
            continue
        imports = sorted({n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and not n.level} | {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names})
        relative = sorted({("." * n.level) + (n.module or "") for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.level})
        files[name] = {"exports": sorted(n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not n.name.startswith('_')), "sha256": hashlib.sha256(raw).hexdigest(),"imports": imports, "relative_imports": relative, "test": p.name.startswith("test_")}
        hashes[hashlib.sha256(raw).hexdigest()].append(name)
    index = defaultdict(list)
    for name in files:
        path = Path(name)
        parts = list(path.with_suffix("").parts)
        if parts[-1] == "__init__":
            parts.pop()
        if parts and all(x.isidentifier() for x in parts):
            index[".".join(parts)].append(name)
    edges = []
    for name, info in files.items():
        for imp in info["imports"]:
            for target in index.get(imp, []):
                if target != name:
                    edges.append({"source": name, "target": target})
    # Resolve relative imports against the containing package.
    for name, info in files.items():
        package = list(Path(name).parent.parts)
        for imp in info["relative_imports"]:
            level = len(imp) - len(imp.lstrip("."))
            if level > len(package) + 1:
                continue
            base = package[:len(package)-level+1]
            suffix = imp[level:]
            key = ".".join(base + ([suffix] if suffix else []))
            for target in index.get(key, []):
                if target != name:
                    edges.append({"source": name, "target": target})
    edges = [dict(source=s, target=t) for s,t in sorted({(e["source"],e["target"]) for e in edges})]
    referenced = {e["target"] for e in edges}
    registry = {}
    for name, info in files.items():
        incoming = [e["source"] for e in edges if e["target"] == name]
        outgoing = [e["target"] for e in edges if e["source"] == name]
        registry[name] = {
            "id": name, "fingerprint": info["sha256"],
            "exports": info["exports"], "dependencies": outgoing,
            "dependents": incoming,
            "test_references": [n for n in incoming if files[n]["test"]],
            "status": "STATICALLY_REFERENCED" if incoming else "NO_STATIC_INBOUND",
            "runtime_status": "UNKNOWN", "test_status": "NOT_RUN",
            "review": "inspect entry point and dynamic wiring" if not incoming and not info["test"] else "inspect runtime evidence"
        }
    unresolved = []
    for name, info in files.items():
        for imp in info["imports"]:
            if imp not in index and imp.split(".")[0] not in sys.stdlib_module_names:
                unresolved.append({"source": name, "import": imp, "status": "EXTERNAL_OR_UNRESOLVED"})

    return {"schema": "kaisnake/3.1", "registry": registry, "unresolved_imports": unresolved, "files": files, "syntax_errors": errors,
            "exact_duplicate_candidates": [v for v in hashes.values() if len(v)>1],
            "static_edges": edges,
            "unreferenced_candidates": [n for n,v in files.items() if n not in referenced and not v["test"]],
            "limitations": ["Static import resolution is partial; dynamic imports, from-package symbols and custom search paths may hide connections.", "Unreferenced does not mean unused.", "Identical bytes do not authorize deletion.", "No files modified; runtime activation not established."]}

def explore360(report):
    """Group error neighborhoods; weights describe exposure, not causality."""
    graph = defaultdict(set)
    for edge in report["static_edges"]:
        a, b = edge["source"], edge["target"]
        graph[a].add(b)
        graph[b].add(a)
    # Broken files are absent from the normal import index.
    broken = {e["file"] for e in report["syntax_errors"]}
    for name in broken:
        key = ".".join(Path(name).with_suffix("").parts)
        for source, info in report["files"].items():
            if key in info["imports"]:
                graph[name].add(source)
                graph[source].add(name)
    remaining = set(broken)
    groups = []
    while remaining:
        seed = min(remaining)
        distances = {seed: 0}
        queue = [seed]
        for node in queue:
            for neighbor in sorted(graph[node]):
                if neighbor not in distances:
                    distances[neighbor] = distances[node] + 1
                    queue.append(neighbor)
        faults = sorted(broken.intersection(distances))
        remaining.difference_update(faults)
        groups.append({
            "faults": faults,
            "neighborhood": distances,
            "exposure_weight": len(distances) - len(faults),
            "cause_status": "UNKNOWN",
            "next": "inspect shared dependencies, repair on branch, rerun scan and tests"
        })
    return {"groups": sorted(groups, key=lambda g: -g["exposure_weight"]),
            "mode": "STOP_EXPLORE_RESOLVE_VERIFY",
            "limitations": "Partial static graph; no automatic repair or causal proof."}

def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=".")
    args = parser.parse_args()
    report = scan(args.root)
    report["exploration360"] = explore360(report)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return int(bool(report["syntax_errors"]))

if __name__ == "__main__":
    sys.exit(main())
