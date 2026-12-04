from pathlib import Path

from factory import filters
from factory.implement import apply_edits
from factory.models import Candidate, Edit, EditSet


def cand(**kw):
    base = dict(title="t", slug="t", subsystem="parameter_types", change_kind="new_capability", user_story="u",
                behaviour_delta="adds a new choice alias mapping", rules=["aliases map to canonical values"],
                interactions=[], api_surface=["Choice(aliases: dict)"], new_identifiers=["Choice.aliases"],
                touched_modules=["types.py"], why_realistic="", difficulty="medium")
    base.update(kw)
    return Candidate(**base)


def test_similarity_distinguishes():
    a = cand()
    b = cand(behaviour_delta="groups pass a shared object to subcommands", rules=["subcommands receive it"],
             api_surface=["Group(share_obj: bool)"], new_identifiers=["share_obj"], touched_modules=["core.py"],
             subsystem="commands_groups_context")
    assert filters.similarity(a, a) > 0.8
    assert filters.similarity(a, b) < 0.3


def test_identifier_hits(tmp_path: Path):
    (tmp_path / "types.py").write_text("class Choice:\n    def __init__(self, choices, case_sensitive=True):\n        self.choices = choices\n")
    assert filters.identifier_hits(cand(new_identifiers=["Choice.case_sensitive"]), tmp_path) == ["case_sensitive"]
    assert filters.identifier_hits(cand(new_identifiers=["Choice.aliases"]), tmp_path) == []
    assert filters.identifier_hits(cand(new_identifiers=["Choice"]), tmp_path) == ["Choice"]


def test_apply_edits_exact_fuzzy_and_guard(tmp_path: Path):
    (tmp_path / "src/click").mkdir(parents=True)
    f = tmp_path / "src/click/a.py"
    f.write_text("def f():\n    x = 1   \n    return x\n")
    es = EditSet(summary="", edits=[
        Edit(path="src/click/a.py", search="    x = 1\n    return x", replace="    x = 2\n    return x"),
        Edit(path="src/click/new.py", search="", replace="VALUE = 1\n"),
    ])
    assert apply_edits(tmp_path, es, "src/click") == []
    assert "x = 2" in f.read_text()
    assert (tmp_path / "src/click/new.py").read_text() == "VALUE = 1\n"
    problems = apply_edits(tmp_path, EditSet(summary="", edits=[Edit(path="tests/test_x.py", search="", replace="bad")]), "src/click")
    assert len(problems) == 1 and "only allowed" in problems[0]
    assert not (tmp_path / "tests/test_x.py").exists()


def test_symbol_edits_and_atomicity(tmp_path: Path):
    (tmp_path / "src/click").mkdir(parents=True)
    f = tmp_path / "src/click/m.py"
    f.write_text("class A:\n    def f(self):\n        return 1\n\n    def g(self):\n        return 2\n\n\ndef top():\n    return 3\n")
    es = EditSet(summary="", edits=[
        Edit(path="src/click/m.py", symbol="A.f", replace="def f(self):\n    return 10\n"),
        Edit(path="src/click/m.py", insert_after="A.g", replace="def h(self):\n    return 4\n"),
        Edit(path="src/click/m.py", symbol="top", replace="def top():\n    return 30\n"),
    ])
    assert apply_edits(tmp_path, es, "src/click") == []
    ns = {}
    exec(f.read_text(), ns)
    a = ns["A"]()
    assert (a.f(), a.g(), a.h(), ns["top"]()) == (10, 2, 4, 30)
    before = f.read_text()
    bad = EditSet(summary="", edits=[
        Edit(path="src/click/m.py", symbol="top", replace="def top():\n    return 99\n"),
        Edit(path="src/click/m.py", symbol="missing", replace="x"),
    ])
    assert apply_edits(tmp_path, bad, "src/click")
    assert f.read_text() == before
