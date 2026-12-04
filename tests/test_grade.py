import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("grade", Path(__file__).parents[1] / "factory/templates/grade.py")
grade = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grade)


def test_all_pass_gives_one():
    r, d = grade.grade({"a": "passed", "b": "passed", "x": "passed"}, ["a", "b"], ["x"])
    assert r == 1.0


def test_regression_gives_zero_even_if_features_pass():
    r, d = grade.grade({"a": "passed", "b": "passed", "x": "failed"}, ["a", "b"], ["x"])
    assert r == 0.0
    assert d["p2p_not_passed"] == ["x"]


def test_partial_feature_credit():
    r, _ = grade.grade({"a": "passed", "b": "failed", "c": "passed", "d": "failed", "x": "passed"}, ["a", "b", "c", "d"], ["x"])
    assert r == 0.5


def test_missing_results_count_as_failures():
    r, d = grade.grade({}, ["a"], ["x"])
    assert r == 0.0
    r, d = grade.grade({"x": "passed"}, ["a", "b"], ["x"])
    assert r == 0.0 and d["f2p_passed"] == 0


def test_skipped_p2p_is_not_passed():
    r, _ = grade.grade({"a": "passed", "x": "skipped"}, ["a"], ["x"])
    assert r == 0.0


def test_main_always_writes_reward(tmp_path):
    (tmp_path / "f.json").write_text('["a"]')
    (tmp_path / "p.json").write_text('["x"]')
    out = tmp_path / "reward.txt"
    grade.main(["grade.py", str(tmp_path / "missing.json"), str(tmp_path / "f.json"), str(tmp_path / "p.json"), str(out), str(tmp_path / "d.json")])
    assert out.read_text() == "0.0"
