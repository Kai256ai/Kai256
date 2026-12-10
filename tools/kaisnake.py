"""KaiSnake 3.0 — non-destructive repository inventory and integration planner."""
import ast
import hashlib
import json
import subprocess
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
        files[name] = {"imports": imports, "relative_imports": relative, "test": p.name.startswith("test_")}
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
    referenced = {e["target"] for e in edges}
    return {"schema": "kaisnake/3.0", "files": files, "syntax_errors": errors,
            "exact_duplicate_candidates": [v for v in hashes.values() if len(v)>1],
            "static_edges": edges,
            "unreferenced_candidates": [n for n,v in files.items() if n not in referenced and not v["test"]],
            "limitations": ["Static imports only; dynamic and relative imports may hide connections.", "Unreferenced does not mean unused.", "Identical bytes do not authorize deletion.", "No files modified; runtime activation not established."]}

def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=".")
    args = parser.parse_args()
    report = scan(args.root)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return int(bool(report["syntax_errors"]))

if __name__ == "__main__":
    sys.exit(main())
