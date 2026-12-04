"""Stage 7, reference implementation: a generic edit loop that works with any model backend.

The model returns search/replace edits as JSON. They are applied to a scratch worktree; the code is
then compiled and click's full existing suite is run inside the base image (network off). Failures are
fed back, up to N iterations. The source diff becomes solution/solution.patch."""

from __future__ import annotations

import ast
import re
import textwrap
from pathlib import Path

from .models import EditSet


class EditError(Exception):
    pass


def _find_symbol(tree: ast.Module, symbol: str):
    parts = symbol.replace("()", "").strip().split(".")
    body = tree.body
    node = None
    for i, part in enumerate(parts):
        node = next((n for n in body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == part), None)
        if node is None:
            return None
        body = getattr(node, "body", [])
    return node


def _span(node) -> tuple[int, int]:
    start = min([d.lineno for d in getattr(node, "decorator_list", [])] + [node.lineno])
    return start - 1, node.end_lineno


def _reindent(code: str, indent: int) -> list[str]:
    lines = textwrap.dedent(code.strip("\n")).splitlines()
    return [(" " * indent + ln if ln.strip() else "") + "\n" for ln in lines]


def apply_symbol_edit(text: str, e) -> tuple[str | None, str]:
    try:
        tree = ast.parse(text)
    except SyntaxError as err:
        return None, f"file does not parse before the edit: {err}"
    lines = text.splitlines(keepends=True)
    target = e.symbol or e.insert_after
    node = _find_symbol(tree, target)
    if node is None:
        return None, f"symbol {target!r} not found (use 'name' or 'Class.method' of an existing definition)"
    start, end = _span(node)
    indent = len(lines[node.lineno - 1]) - len(lines[node.lineno - 1].lstrip())
    new = _reindent(e.replace, indent)
    if e.symbol:
        return "".join(lines[:start] + new + lines[end:]), ""
    return "".join(lines[:end] + ["\n"] + new + lines[end:]), ""


def apply_edits(wt: Path, edits: EditSet, source_dir: str) -> list[str]:
    """Apply edits to files under source_dir atomically: if any edit fails, every file is restored
    and the problems are returned (so the workspace never holds half an edit set)."""
    backup: dict[Path, str | None] = {}
    problems = []
    for e in edits.edits:
        rel = e.path.lstrip("./")
        f = wt / rel
        if f not in backup:
            backup[f] = f.read_text() if f.exists() else None
        if (e.symbol or e.insert_after) and rel.startswith(source_dir + "/") and ".." not in rel:
            if not f.exists():
                problems.append(f"{e.path}: file does not exist")
                continue
            new, err = apply_symbol_edit(f.read_text(), e)
            if new is None:
                problems.append(f"{e.path}: {err}")
            else:
                f.write_text(new)
            continue
        problems += _apply_text_edit(wt, e, source_dir)
    for f in backup:
        if f.exists() and f.suffix == ".py" and not problems:
            try:
                ast.parse(f.read_text())
            except SyntaxError as err:
                problems.append(f"{f.relative_to(wt)}: syntax error after edits: {err}")
    if problems:
        for f, old in backup.items():
            if old is None:
                if f.exists():
                    f.unlink()
            else:
                f.write_text(old)
    return problems


def _apply_text_edit(wt: Path, e, source_dir: str) -> list[str]:
    rel = e.path.lstrip("./")
    if not rel.startswith(source_dir + "/") or ".." in rel:
        return [f"{e.path}: edits are only allowed under {source_dir}/"]
    f = wt / rel
    if not e.search.strip():
        if f.exists():
            f.write_text(f.read_text().rstrip("\n") + "\n\n" + e.replace.strip("\n") + "\n")
        else:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(e.replace.rstrip("\n") + "\n")
        return []
    if not f.exists():
        return [f"{e.path}: file does not exist"]
    text = f.read_text()
    n = text.count(e.search)
    if n == 1:
        f.write_text(text.replace(e.search, e.replace, 1))
        return []
    if n > 1:
        return [f"{e.path}: search text occurs {n} times; include more surrounding lines or use symbol"]
    fixed = _fuzzy_replace(text, e.search, e.replace)  # tolerate whitespace differences
    if fixed is None:
        return [f"{e.path}: search text not found verbatim (prefer symbol edits):\n{e.search[:300]}"]
    f.write_text(fixed)
    return []


def _fuzzy_replace(text: str, search: str, replace: str) -> str | None:
    lines = text.splitlines(keepends=True)
    s_lines = [ln.rstrip() for ln in search.strip("\n").splitlines()]
    def norm(ln: str) -> str:
        return re.sub(r"\s+", " ", ln.strip())

    target = [norm(ln) for ln in s_lines]
    hits = []
    for i in range(len(lines) - len(target) + 1):
        if all(norm(lines[i + j]) == target[j] for j in range(len(target))):
            hits.append(i)
    if len(hits) != 1:
        return None
    i = hits[0]
    # re-indent replacement relative to the first matched line
    orig_indent = len(lines[i]) - len(lines[i].lstrip())
    s_indent = len(s_lines[0]) - len(s_lines[0].lstrip())
    delta = orig_indent - s_indent
    rep = []
    for ln in replace.strip("\n").splitlines():
        rep.append((" " * delta + ln if delta > 0 and ln.strip() else ln[-delta:] if delta < 0 and ln[: -delta].strip() == "" else ln) + "\n")
    return "".join(lines[:i] + rep + lines[i + len(target):])


def prompt(instruction: str, sources: dict[str, str], feedback: str | None, source_dir: str) -> str:
    files = "\n\n".join(f"===== {p} =====\n{t}" for p, t in sources.items())
    fb = f"\n\nYour previous attempt had these problems. Fix them:\n{feedback}" if feedback else ""
    return f"""Implement the following feature in the click repository. You are writing the reference solution.

{instruction}

Return edits. Rules:
- Only edit files under {source_dir}/. Paths are relative to the repository root, e.g. "{source_dir}/types.py".
- PREFERRED: replace a whole existing function, class or method by naming it in "symbol" ("name" or
  "Class.method") and giving its complete new definition in "replace" (keep its decorators and docstring).
- To add a new function, class or method, name the existing definition it should follow in "insert_after".
- Only for small changes outside any definition (e.g. imports, __all__ lists) use "search" with text copied
  verbatim from the current file. A new file: empty search, whole file in replace.
- All edits of one answer are applied together; if one fails, none is applied.
- Keep all existing behaviour unchanged unless the specification says otherwise. Follow click's code style and type hints.
- Make the implementation complete: every rule, default and error message in the specification.

Current source files:
{files}{fb}
"""


def implement(llm, instruction: str, wt: Path, sources_fn, check_fn, source_dir: str, slug: str,
              iterations: int, feedback: str | None = None, stage_prefix: str = "implement") -> dict:
    """Run the edit loop. `sources_fn()` returns current relevant source files; `check_fn()` returns
    (ok, feedback). Edits accumulate on the worktree across iterations."""
    history = []
    for it in range(iterations):
        edits = llm.complete(
            [{"role": "user", "content": prompt(instruction, sources_fn(), feedback, source_dir)}],
            EditSet,
            "strong",
            f"{stage_prefix}_{slug}_{it}",
        )
        problems = apply_edits(wt, edits, source_dir)
        if problems:
            feedback = "Some edits could not be applied:\n" + "\n".join(problems)
            history.append({"iteration": it, "status": "edit_apply_failed", "problems": problems})
            continue
        ok, fb = check_fn()
        history.append({"iteration": it, "status": "ok" if ok else "check_failed", "feedback": (fb or "")[:3000]})
        if ok:
            return {"ok": True, "iterations": it + 1, "history": history}
        feedback = fb
    return {"ok": False, "iterations": iterations, "history": history, "last_feedback": feedback}
