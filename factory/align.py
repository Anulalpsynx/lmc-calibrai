"""G5, instruction-test alignment.

1. Static: every name a test imports from click, or reads as `click.<name>`, is either existing
   public API at the base commit or named in instruction.md.
2. Model judge: maps acceptance criteria to tests and flags tests that check behaviour the
   instruction does not specify (unfair tests), which are then dropped."""

from __future__ import annotations

import ast
import re

from .models import Alignment


def used_click_names(code: str) -> set[str]:
    names = set()
    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.split(".")[0] == "click":
            names.update(a.name for a in node.names)
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "click":
            names.add(node.attr)
    return names


def static_check(code: str, base_api: set[str], instruction: str, module_names: set[str]) -> list[str]:
    problems = []
    for n in sorted(used_click_names(code)):
        if n in base_api or n in module_names or n == "testing":
            continue
        if not re.search(rf"\b{re.escape(n)}\b", instruction):
            problems.append(n)
    return problems


def criteria_ids(instruction: str) -> list[str]:
    sec = instruction.split("## Acceptance criteria", 1)[-1].split("\n## ", 1)[0]
    return re.findall(r"^- (AC\d+)", sec, flags=re.M)


def judge(llm, instruction: str, code: str, slug: str, round_: int = 0) -> Alignment:
    prompt = f"""You review hidden tests for a coding task. The agent sees only the specification; the tests decide pass/fail.

SPECIFICATION:
{instruction}

TESTS:
```python
{code}
```

1. criteria_coverage: for every acceptance criterion id (AC1, AC2, ...) list the test functions that check it.
2. unfair_tests: list test functions that would fail a reasonable implementation which follows the specification
   exactly, because they check behaviour, wording or formatting the specification does not state (or contradicts).
   Tests of click's pre-existing behaviour are fair. Be strict but do not flag tests that follow the spec."""
    return llm.complete([{"role": "user", "content": prompt}], Alignment, "fast", f"align_{slug}_{round_}")
