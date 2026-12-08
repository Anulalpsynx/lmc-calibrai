from pathlib import Path

from factory import mutate, testgen

CODE = '''import click


def helper():
    return 1


@pytest.mark.parametrize("x", [1])
def test_a(x):
    assert x


def test_b():
    assert True


def test_c():
    assert True
'''


def test_test_functions():
    assert testgen.test_functions(CODE) == ["test_a", "test_b", "test_c"]


def test_drop_functions_removes_decorators_and_keeps_rest():
    out = testgen.drop_functions(CODE, {"test_a", "test_c"})
    assert testgen.test_functions(out) == ["test_b"]
    assert "parametrize" not in out
    assert "def helper" in out


def test_merge_tests_adds_only_new():
    extra = "import json\n\n\ndef test_b():\n    pass\n\n\ndef test_d():\n    assert json\n"
    out = testgen.merge_tests(CODE, extra)
    assert testgen.test_functions(out) == ["test_a", "test_b", "test_c", "test_d"]
    assert out.startswith("import json")


PATCH = """diff --git a/src/m.py b/src/m.py
--- a/src/m.py
+++ b/src/m.py
@@ -1,2 +1,6 @@
 def f(x):
-    return x
+    if x > 3 and x != 10:
+        return x + 1
+    y = "abc"
+    return None
"""


def test_changed_lines():
    assert mutate.changed_lines(PATCH) == {"src/m.py": {2, 3, 4, 5}}


def test_generate_mutants(tmp_path: Path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src/m.py").write_text('def f(x):\n    if x > 3 and x != 10:\n        return x + 1\n    y = "abc"\n    return None\n')
    ms = mutate.generate(tmp_path, PATCH, max_mutants=50, seed=1)
    ops = {m.operator for m in ms}
    assert {"swap_comparison", "swap_boolean", "negate_condition", "shift_boundary", "change_constant", "return_none", "delete_statement"} <= ops
    for m in ms:
        compile(m.source, "m.py", "exec")  # every mutant is valid Python
    assert len({m.source for m in ms}) == len(ms)


def test_docstrings_are_not_mutated():
    import ast as _ast
    from factory.mutate import _Collector
    src = 'def f(x):\n    """Doc string."""\n    return x + 1\n'
    c = _Collector({1, 2, 3})
    c.visit(_ast.parse(src))
    ops = [(op, getattr(n, "lineno", 0)) for op, n, _ in c.sites]
    assert not any(line == 2 for _, line in ops)
    assert ("return_none", 3) in ops
