"""G4, mutation testing: AST mutants of the reference patch's added or changed lines. Each mutant is
applied instead of the reference solution and graded by the task's own test.sh; it must score below
1.0 (killed). Mutants never enter the shipped task folders."""

from __future__ import annotations

import ast
import copy
import random
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

OPERATORS = [
    "swap_comparison",
    "swap_boolean",
    "negate_condition",
    "shift_boundary",
    "change_constant",
    "return_none",
    "delete_statement",
]

_CMP_SWAP = {
    ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.GtE, ast.GtE: ast.Lt, ast.Gt: ast.LtE,
    ast.LtE: ast.Gt, ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is,
}
_BOUND = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt}


@dataclass
class Mutant:
    file: str
    line: int
    operator: str
    description: str
    source: str


def changed_lines(patch: str) -> dict[str, set[int]]:
    """Map file path -> line numbers (in the new file) added by a unified diff."""
    out: dict[str, set[int]] = {}
    cur, ln = None, 0
    for line in patch.splitlines():
        if line.startswith("+++ "):
            path = line[4:].strip()
            cur = path[2:] if path.startswith("b/") else None
            if cur:
                out.setdefault(cur, set())
        elif line.startswith("@@"):
            m = re.search(r"\+(\d+)(?:,(\d+))?", line)
            ln = int(m.group(1)) if m else 0
        elif cur is not None:
            if line.startswith("+") and not line.startswith("+++"):
                out[cur].add(ln)
                ln += 1
            elif line.startswith("-"):
                continue
            else:
                ln += 1
    return {k: v for k, v in out.items() if v}


class _Collector(ast.NodeVisitor):
    def __init__(self, lines: set[int]):
        self.lines = lines
        self.sites: list[tuple[str, ast.AST, str]] = []

    def _on(self, node) -> bool:
        return getattr(node, "lineno", -1) in self.lines

    def visit_Compare(self, node):
        if self._on(node):
            for i, op in enumerate(node.ops):
                if type(op) in _CMP_SWAP:
                    self.sites.append(("swap_comparison", node, f"{i}"))
                if type(op) in _BOUND:
                    self.sites.append(("shift_boundary", node, f"{i}"))
        self.generic_visit(node)

    def visit_BoolOp(self, node):
        if self._on(node):
            self.sites.append(("swap_boolean", node, ""))
        self.generic_visit(node)

    def visit_If(self, node):
        if self._on(node):
            self.sites.append(("negate_condition", node, ""))
        self.generic_visit(node)

    def visit_While(self, node):
        if self._on(node):
            self.sites.append(("negate_condition", node, ""))
        self.generic_visit(node)

    def visit_IfExp(self, node):
        if self._on(node):
            self.sites.append(("negate_condition", node, ""))
        self.generic_visit(node)

    def visit_Constant(self, node):
        if self._on(node) and not isinstance(node.value, bool) and node.value is not None and node.value is not Ellipsis:
            if isinstance(node.value, (int, float, str)):
                self.sites.append(("change_constant", node, ""))
        self.generic_visit(node)

    def visit_Return(self, node):
        if self._on(node) and node.value is not None and not (isinstance(node.value, ast.Constant) and node.value.value is None):
            self.sites.append(("return_none", node, ""))
        self.generic_visit(node)

    def generic_visit(self, node):
        for field, value in ast.iter_fields(node):
            if isinstance(value, list):
                for i, item in enumerate(value):
                    # docstrings and other bare string statements: changing them cannot change behaviour, so a
                    # mutant there is equivalent (it can never be killed) and is not generated
                    if isinstance(item, ast.Expr) and isinstance(getattr(item, "value", None), ast.Constant):
                        continue
                    if isinstance(item, (ast.Expr, ast.Assign, ast.AugAssign, ast.Raise, ast.AnnAssign)) and self._on(item):
                        self.sites.append(("delete_statement", item, ""))
                    if isinstance(item, ast.AST):
                        self.visit(item)
            elif isinstance(value, ast.AST):
                self.visit(value)


def _apply(tree: ast.Module, target: ast.AST, op: str, arg: str) -> str | None:
    """Mutate a deep copy of tree at the node equal (by position) to target; return the description."""
    for node in ast.walk(tree):
        if type(node) is type(target) and getattr(node, "lineno", None) == target.lineno and getattr(node, "col_offset", None) == target.col_offset:
            if op == "swap_comparison":
                i = int(arg)
                old = type(node.ops[i])
                node.ops[i] = _CMP_SWAP[old]()
                return f"{old.__name__} -> {type(node.ops[i]).__name__}"
            if op == "shift_boundary":
                i = int(arg)
                old = type(node.ops[i])
                node.ops[i] = _BOUND[old]()
                return f"boundary {old.__name__} -> {type(node.ops[i]).__name__}"
            if op == "swap_boolean":
                old = type(node.op)
                node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
                return f"{old.__name__} -> {type(node.op).__name__}"
            if op == "negate_condition":
                node.test = ast.UnaryOp(op=ast.Not(), operand=node.test)
                return "negated condition"
            if op == "change_constant":
                v = node.value
                if isinstance(v, int):
                    node.value = v + 1
                elif isinstance(v, float):
                    node.value = v + 1.0
                elif isinstance(v, str):
                    node.value = "" if v else "X"
                return f"constant {v!r} -> {node.value!r}"
            if op == "return_none":
                node.value = ast.Constant(value=None)
                return "return value -> None"
    return None


def _delete(tree: ast.Module, target: ast.AST) -> str | None:
    for parent in ast.walk(tree):
        for field, value in ast.iter_fields(parent):
            if isinstance(value, list):
                for i, item in enumerate(value):
                    if type(item) is type(target) and getattr(item, "lineno", None) == target.lineno and item.col_offset == target.col_offset:
                        value[i] = ast.Pass(lineno=item.lineno, col_offset=item.col_offset)
                        return "deleted statement"
    return None


def generate(wt: Path, patch: str, max_mutants: int, seed: int) -> list[Mutant]:
    mutants: list[Mutant] = []
    for rel, lines in sorted(changed_lines(patch).items()):
        f = wt / rel
        if not f.exists() or not rel.endswith(".py"):
            continue
        src = f.read_text()
        tree = ast.parse(src)
        col = _Collector(lines)
        col.visit(tree)
        for op, node, arg in col.sites:
            t2 = copy.deepcopy(tree)
            desc = _delete(t2, node) if op == "delete_statement" else _apply(t2, node, op, arg)
            if not desc:
                continue
            try:
                new_src = ast.unparse(t2)
            except Exception:
                continue
            mutants.append(Mutant(rel, node.lineno, op, desc, new_src))
    # de-duplicate identical sources, then take a seeded, operator-balanced sample
    seen, uniq = set(), []
    for m in mutants:
        if m.source not in seen:
            seen.add(m.source)
            uniq.append(m)
    rng = random.Random(seed)
    rng.shuffle(uniq)
    by_op: dict[str, list[Mutant]] = {}
    for m in uniq:
        by_op.setdefault(m.operator, []).append(m)
    picked = []
    while len(picked) < max_mutants and any(by_op.values()):
        for op in OPERATORS:
            if by_op.get(op) and len(picked) < max_mutants:
                picked.append(by_op[op].pop())
    return sorted(picked, key=lambda m: (m.file, m.line, m.operator, m.description))


def run_mutants(adapter, image: str, wt: Path, mutants: list[Mutant], feature_files: dict[str, str],
                f2p: list[str], p2p: list[str], work: Path) -> list[dict]:
    from .sandbox import run_verifier

    results = []
    for i, m in enumerate(mutants):
        mdir = work / f"mutant_{i}"
        if mdir.exists():
            shutil.rmtree(mdir)
        shutil.copytree(wt / adapter.source_dir, mdir / adapter.source_dir)
        (mdir / m.file).write_text(m.source)
        r = run_verifier(adapter, image, mdir / adapter.source_dir, feature_files, f2p, p2p, timeout=900)
        reward = r["reward"]
        results.append({
            "id": i, "file": m.file, "line": m.line, "operator": m.operator, "description": m.description,
            "reward": reward, "killed": reward is None or reward < 1.0,
            "f2p_failed": r["details"].get("f2p_not_passed", [])[:10],
            "p2p_failed": r["details"].get("p2p_not_passed_count"),
        })
        shutil.rmtree(mdir, ignore_errors=True)
    return results


def mutant_context(wt: Path, m: dict) -> str:
    """Original line +-2 for a surviving mutant, for the test writer."""
    lines = (wt / m["file"]).read_text().splitlines()
    lo, hi = max(0, m["line"] - 3), min(len(lines), m["line"] + 2)
    snippet = "\n".join(lines[lo:hi])
    return f"- {m['operator']} ({m['description']}) at {m['file']}:{m['line']}:\n{snippet}"
