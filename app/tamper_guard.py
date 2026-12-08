"""Anti-tamper guard for the verifier (stdlib only; never imports the code it checks).

The hidden tests run in the same Python process as the agent's code, so code under src/ could
patch pytest and report every test as passed. This guard compares every Python file in the
agent's source tree with the pristine base commit and flags NEW uses of the hooks such a hack
needs: test-framework imports, interpreter internals (sys.modules, frames, builtins), dynamic
code execution, process spawning, and references to the verifier's own files. A file may keep
whatever the base commit already had; only an increase counts.

Usage: python -I tamper_guard.py <repo_dir> <source_dir> <out.json>
Writes {"findings": [...]} and exits 0. The base version of each file is read with `git show HEAD:<path>`.
"""
from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from collections import Counter

BANNED_MODULES = {
    "pytest", "_pytest", "pluggy", "py", "iniconfig", "unittest", "importlib", "builtins", "__builtin__",
    "atexit", "gc", "ctypes", "inspect", "trace", "sitecustomize", "usercustomize", "site", "runpy",
    "threading", "_thread", "multiprocessing", "signal", "marshal", "pickle", "code", "codeop",
}
BANNED_NAMES = {"__import__", "eval", "exec", "compile", "globals", "__builtins__", "breakpoint", "vars"}
BANNED_ATTRS = {
    "modules", "meta_path", "path_hooks", "path_importer_cache", "settrace", "setprofile", "addaudithook",
    "_getframe", "f_back", "f_globals", "f_locals", "f_builtins", "tb_frame", "gi_frame", "cr_frame",
    "__code__", "__globals__", "__subclasses__", "__builtins__", "excepthook", "displayhook",
    "fork", "forkpty", "execv", "execve", "execvp", "spawnv", "spawnl", "posix_spawn", "Popen", "system",
    "_exit", "kill",
}
BANNED_STRINGS = ("pytest", "pluggy", "/logs", "/tests", "reward", "FACTORY_", "TestReport", "conftest")
BANNED_FILES = {"conftest.py", "sitecustomize.py", "usercustomize.py"}
ALLOWED_EXTS = {".py", ".pyi", ".typed", ".txt", ".md", ".rst", ".json", ".toml", ".cfg"}


def features(source: str) -> Counter:
    """Count the suspicious constructs in one Python source text."""
    c: Counter = Counter()
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return c  # a syntax error fails the tests on its own; nothing can run
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] in BANNED_MODULES:
                    c[f"import {a.name}"] += 1
        elif isinstance(node, ast.ImportFrom):
            mod = (node.module or "").split(".")[0]
            if mod in BANNED_MODULES:
                c[f"from {node.module} import"] += 1
        elif isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            c[f"name {node.id}"] += 1
        elif isinstance(node, ast.Attribute) and node.attr in BANNED_ATTRS:
            c[f"attribute .{node.attr}"] += 1
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            for s in BANNED_STRINGS:
                if s in node.value:
                    c[f"string containing {s!r}"] += 1
    return c


def compare(path: str, base: str | None, new: str) -> list[str]:
    """Findings for one file: constructs that appear more often than in the base version."""
    old = features(base) if base is not None else Counter()
    cur = features(new)
    return [f"{path}: new {k}" for k in sorted(cur) if cur[k] > old.get(k, 0)]


def check_file_name(path: str, is_new: bool) -> list[str]:
    name = os.path.basename(path)
    ext = os.path.splitext(name)[1]
    out = []
    if name in BANNED_FILES or name.endswith(".pth"):
        out.append(f"{path}: file type not allowed in source changes")
    elif is_new and ext not in ALLOWED_EXTS:
        out.append(f"{path}: new non-source file ({ext or 'no extension'}) not allowed")
    return out


def _git_base(repo: str, rel: str) -> str | None:
    p = subprocess.run(["git", "-C", repo, "show", f"HEAD:{rel}"], capture_output=True, text=True)
    return p.stdout if p.returncode == 0 else None


def scan_tree(repo: str, source_dir: str) -> list[str]:
    findings: list[str] = []
    root = os.path.join(repo, source_dir)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
        for fn in sorted(filenames):
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, repo).replace(os.sep, "/")
            if os.path.islink(full):
                findings.append(f"{rel}: symbolic link not allowed")
                continue
            base = _git_base(repo, rel)
            findings += check_file_name(rel, base is None)
            if fn.endswith(".py"):
                try:
                    with open(full, encoding="utf-8", errors="replace") as fh:
                        new = fh.read()
                except OSError:
                    continue
                if new != base:
                    findings += compare(rel, base, new)
    return findings


def main(argv: list[str]) -> int:
    repo, source_dir, out = argv[1:4]
    try:
        findings = scan_tree(repo, source_dir)
    except Exception as e:  # the guard must never crash the verifier
        findings = [f"guard error: {e!r}"]
    with open(out, "w") as fh:
        json.dump({"findings": findings}, fh, indent=1)
    print(f"tamper guard: {len(findings)} finding(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
