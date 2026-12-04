"""Stage 3, repo map: an AST index of the package (public API, classes, functions, signatures and
docstrings), a test-to-module mapping, and compact text summaries used in prompts."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path


def _sig(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    try:
        args = ast.unparse(fn.args)
    except Exception:
        args = "..."
    ret = f" -> {ast.unparse(fn.returns)}" if fn.returns is not None else ""
    return f"{fn.name}({args}){ret}"


def _doc1(node) -> str:
    d = ast.get_docstring(node) or ""
    return d.strip().split("\n\n")[0].replace("\n", " ")[:200]


def index_module(path: Path) -> dict:
    tree = ast.parse(path.read_text())
    out = {"module": path.name, "lines": len(path.read_text().splitlines()), "classes": [], "functions": [], "imports": []}
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            methods = [
                {"sig": _sig(m), "doc": _doc1(m), "line": m.lineno}
                for m in node.body
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and (not m.name.startswith("_") or m.name == "__init__")
            ]
            out["classes"].append(
                {
                    "name": node.name,
                    "bases": [ast.unparse(b) for b in node.bases],
                    "doc": _doc1(node),
                    "methods": methods,
                    "line": node.lineno,
                }
            )
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out["functions"].append({"sig": _sig(node), "doc": _doc1(node), "line": node.lineno, "name": node.name})
        elif isinstance(node, ast.ImportFrom) and node.module is not None and node.level >= 1:
            out["imports"].append(node.module)
        elif isinstance(node, ast.ImportFrom) and node.level >= 1 and node.module is None:
            out["imports"].extend(a.name for a in node.names)
    return out


def public_api(pkg: Path) -> dict[str, str]:
    """Names exported by the package's __init__ -> defining module."""
    init = ast.parse((pkg / "__init__.py").read_text())
    names = {}
    for node in init.body:
        if isinstance(node, ast.ImportFrom) and node.level >= 1:
            for a in node.names:
                n = a.asname or a.name
                if not n.startswith("_"):
                    names[n] = (node.module or "") + ".py"
    return dict(sorted(names.items()))


def build(repo: Path, package_dir: str, tests_dir: str) -> dict:
    pkg = repo / package_dir
    modules = {p.name: index_module(p) for p in sorted(pkg.glob("*.py"))}
    api = public_api(pkg)
    # test -> modules mapping: a test file maps to the modules whose public names it uses.
    name_to_mod = dict(api)
    test_map = {}
    for tf in sorted((repo / tests_dir).rglob("test_*.py")):
        src = tf.read_text()
        used = set()
        for n, mod in name_to_mod.items():
            if re.search(rf"\b(click\.)?{re.escape(n)}\b", src):
                used.add(mod)
        for m in re.findall(r"click\.(\w+)", src):
            if m + ".py" in modules or "_" + m + ".py" in modules:
                used.add(m + ".py" if m + ".py" in modules else "_" + m + ".py")
        test_map[str(tf.relative_to(repo))] = {"modules": sorted(used), "tests": src.count("def test_")}
    return {"package": package_dir, "modules": modules, "public_api": api, "test_map": test_map}


def module_summary(repomap: dict, module: str, max_chars: int = 6000) -> str:
    m = repomap["modules"].get(module)
    if not m:
        return ""
    lines = [f"# module {module} ({m['lines']} lines)"]
    for f in m["functions"]:
        if not f["name"].startswith("_"):
            lines.append(f"def {f['sig']}  # {f['doc'][:100]}")
    for c in m["classes"]:
        lines.append(f"class {c['name']}({', '.join(c['bases'])}):  # {c['doc'][:100]}")
        for meth in c["methods"]:
            lines.append(f"    def {meth['sig']}")
    text = "\n".join(lines)
    return text[:max_chars]


def api_summary(repomap: dict, modules: list[str] | None = None, max_chars: int = 14000) -> str:
    """Compact public API listing (names + signatures) for prompts."""
    out = ["click public API (name -> defining module):", ", ".join(f"{n}" for n in repomap["public_api"])]
    for mod in modules or sorted({m for m in repomap["public_api"].values()}):
        out.append(module_summary(repomap, mod, max_chars=4000))
    return "\n".join(out)[:max_chars]


def save(repomap: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(repomap, indent=1))
