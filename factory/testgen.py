"""Stage 8, test writer. Hidden feature tests are derived from the instruction's acceptance criteria
in a separate model context that never sees the reference implementation."""

from __future__ import annotations

import ast

from .models import TestFile

STYLE = '''Example of click's own test style (tests/conftest.py provides a `runner` fixture = click.testing.CliRunner()):

import click
import pytest


def test_option_default(runner):
    @click.command()
    @click.option("--name", default="x")
    def cli(name):
        click.echo(name)

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == "x\\n"


def test_bad_value(runner):
    @click.command()
    @click.option("--n", type=int)
    def cli(n):
        pass

    result = runner.invoke(cli, ["--n", "abc"])
    assert result.exit_code == 2
    assert "is not a valid integer" in result.output
'''


def prompt(instruction: str, api_context: str, min_tests: int, extra: str = "") -> str:
    return f"""Write the hidden acceptance tests for this click feature. An AI agent will implement the feature from the
specification below; your tests decide whether it is correct. You have NOT seen any implementation.

{instruction}

Requirements for the test module:
- pytest, using only the API named in the specification above plus click's existing public API. Import only `click`,
  `click.testing`, `pytest` and the Python standard library. Put imports of NEW names inside the test functions
  (e.g. `from click import NewThing` inside the test), so one missing name does not hide the other tests.
- Between {min_tests} and 14 test functions, all named test_*. Cover every acceptance criterion (AC ids), including
  error cases with the exact messages the specification gives.
- Test only what the specification states. Do not depend on wording, formatting or behaviour it does not specify;
  for error messages the spec does not fix exactly, assert on stable substrings only.
- Deterministic and offline: no network, no sleeping, no real terminal; use CliRunner (the `runner` fixture) or direct calls.
- Each test must FAIL on click without the feature (e.g. because the new name or parameter is missing or the new
  behaviour is absent) and PASS on a correct implementation.
- Return criteria_map: AC id -> list of test function names.

{STYLE}

Existing click API (signatures at the base commit):
{api_context}
{extra}"""


def generate(llm, instruction: str, api_context: str, min_tests: int, slug: str, extra: str = "", round_: int = 0) -> TestFile:
    """Ask for a test module; if it is not valid Python, ask once more with the syntax error."""
    msgs = [{"role": "user", "content": prompt(instruction, api_context, min_tests, extra)}]
    tf = llm.complete(msgs, TestFile, "strong", f"testgen_{slug}_{round_}")
    try:
        ast.parse(tf.code)
        return tf
    except SyntaxError as e:
        msgs = msgs + [
            {"role": "assistant", "content": tf.model_dump_json()},
            {"role": "user", "content": f"The test module is not valid Python: {e}. Return the corrected module."},
        ]
        tf = llm.complete(msgs, TestFile, "strong", f"testgen_{slug}_{round_}_fix")
        try:
            ast.parse(tf.code)
        except SyntaxError:
            tf.code = ""
        return tf


def test_functions(code: str) -> list[str]:
    tree = ast.parse(code)
    return [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test_")]


def drop_functions(code: str, names: set[str]) -> str:
    """Remove top-level test functions (with their decorators) by name, keeping the rest verbatim."""
    tree = ast.parse(code)
    lines = code.splitlines(keepends=True)
    cut = []
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in names:
            start = min([d.lineno for d in n.decorator_list] + [n.lineno]) - 1
            cut.append((start, n.end_lineno))
    for start, end in sorted(cut, reverse=True):
        del lines[start:end]
    return "".join(lines)


def merge_tests(code: str, extra_code: str) -> str:
    """Append new test functions from extra_code (skipping names that already exist)."""
    have = set(test_functions(code))
    try:
        tree = ast.parse(extra_code)
    except SyntaxError:
        return code
    lines = extra_code.splitlines(keepends=True)
    add_imports, add_funcs = [], []
    for n in tree.body:
        seg = "".join(lines[min([d.lineno for d in getattr(n, "decorator_list", [])] + [n.lineno]) - 1 : n.end_lineno])
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            if seg.strip() not in code:
                add_imports.append(seg)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test_") and n.name not in have:
            add_funcs.append(seg)
    return "".join(add_imports) + code.rstrip("\n") + "\n\n\n" + "\n\n".join(f.rstrip("\n") + "\n" for f in add_funcs)


def backcompat_prompt(instruction: str, api_context: str, new_names: list[str], existing: str) -> str:
    return f"""A click feature is specified below. An AI agent will implement it. Your job is NOT to test the new feature:
write BACKWARD-COMPATIBILITY tests that pin down how click behaves today when the new feature is NOT used.

{instruction}

New names this feature introduces (do NOT use any of them): {", ".join(new_names) or "(see the Public API section)"}

Requirements for the test module:
- 3 to 6 test functions, all named test_backcompat_*. Import only `click`, `click.testing`, `pytest` and the standard library.
- Every test must PASS on click as it is today (before the feature) AND on a correct implementation: use only the
  existing click API listed below, never a new parameter, method or name.
- Exercise the same functions and classes the feature changes (see "Public API" and the modules named in the
  specification) with their DEFAULT arguments, and assert the exact current behaviour: return values, output,
  error messages and exit codes. A wrong implementation that changes the default behaviour must fail these tests.
- Deterministic and offline: use CliRunner (the `runner` fixture) or direct calls; no real terminal.
- Return criteria_map: {{"backward_compatibility": [test names]}}.

{STYLE}

Existing click API (signatures at the base commit):
{api_context}

Current feature tests (do not repeat them):
{existing[:8000]}"""


def generate_backcompat(llm, instruction: str, api_context: str, new_names: list[str], existing: str, slug: str) -> TestFile:
    msgs = [{"role": "user", "content": backcompat_prompt(instruction, api_context, new_names, existing)}]
    tf = llm.complete(msgs, TestFile, "strong", f"backcompat_{slug}")
    try:
        ast.parse(tf.code)
    except SyntaxError:
        tf.code = ""
    return tf
