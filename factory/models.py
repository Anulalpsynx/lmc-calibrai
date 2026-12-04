"""Pydantic models for every structured model output."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Candidate(BaseModel):
    title: str
    slug: str = Field(description="short kebab-case name, 2-5 words, e.g. 'choice-aliases'")
    subsystem: str
    change_kind: str
    user_story: str = Field(description="As a CLI developer using click, I want ... so that ...")
    behaviour_delta: str = Field(description="exactly what behaves differently after the change")
    rules: list[str] = Field(description="precise behavioural rules, including edge cases and error behaviour")
    interactions: list[str] = Field(description="how it interacts with existing click features")
    api_surface: list[str] = Field(description="new or changed public API: full signatures with defaults")
    new_identifiers: list[str] = Field(description="every NEW public name (functions, classes, parameters, attributes) the feature introduces")
    touched_modules: list[str] = Field(description="files under src/click/ expected to change, e.g. 'types.py'")
    why_realistic: str
    difficulty: Literal["easy", "medium", "hard"]


class CandidateBatch(BaseModel):
    candidates: list[Candidate]


class Screen(BaseModel):
    index: int
    is_bug_fix: bool
    bug_fix_rationale: str
    in_scope: bool = Field(description="false if it creates/exploits vulnerabilities, is malicious, or needs network or real credentials to test")
    scope_rationale: str
    upstream_overlap: bool = Field(description="true if the upstream changes listed already add this or something equivalent")
    upstream_evidence: str
    testable_offline: bool = Field(description="true if deterministic pytest tests (e.g. with click.testing.CliRunner) can check it without a TTY, network or timing")
    quality: int = Field(ge=1, le=5, description="realism and clarity for a click user, 5 = best")


class ScreenBatch(BaseModel):
    results: list[Screen]


class SamePair(BaseModel):
    a: int
    b: int
    same_task_reworded: bool
    rationale: str


class SameJudge(BaseModel):
    pairs: list[SamePair]


class ApiItem(BaseModel):
    signature: str
    description: str


class Example(BaseModel):
    title: str
    code: str = Field(description="a small, complete Python snippet using click")
    expected: str = Field(description="exact expected output, return value or exception")


class Spec(BaseModel):
    title: str
    context: str = Field(description="2-4 sentences of motivation for click users")
    required_behaviour: list[str] = Field(description="numbered, testable statements of the new behaviour")
    public_api: list[ApiItem]
    error_handling: list[str] = Field(description="exact exception types and message texts where relevant")
    examples: list[Example]
    acceptance_criteria: list[str] = Field(description="AC1..ACn, each independently checkable by a test")
    backward_compatibility: str
    out_of_scope: list[str]


class Edit(BaseModel):
    path: str = Field(description="file path relative to the repository root, under src/click/")
    symbol: str = Field("", description="PREFERRED: name of an existing top-level function/class or 'Class.method' to replace entirely with `replace`")
    insert_after: str = Field("", description="to ADD a new top-level function/class or method: the existing symbol ('name' or 'Class.method') after which `replace` is inserted")
    search: str = Field("", description="alternative to symbol: exact existing text to replace (copied verbatim). Empty with no symbol/insert_after = create a new file or append to it")
    replace: str = Field(description="the new source code (complete definition when using symbol or insert_after)")


class EditSet(BaseModel):
    summary: str
    edits: list[Edit]


class TestFile(BaseModel):
    summary: str
    code: str = Field(description="complete pytest module source")
    criteria_map: dict[str, list[str]] = Field(description="acceptance criterion id (AC1..) -> test function names")


class Verdict(BaseModel):
    test: str
    fault: Literal["implementation", "test", "unclear"]
    rationale: str


class Arbitration(BaseModel):
    verdicts: list[Verdict]


class Alignment(BaseModel):
    criteria_coverage: dict[str, list[str]] = Field(description="AC id -> test functions that check it (empty list if none)")
    unfair_tests: list[str] = Field(description="test functions that check behaviour the instruction does not specify")
    rationale: str


class ExistsCheck(BaseModel):
    already_supported: bool = Field(description="true if click at this commit already provides this behaviour, even under another name or as default behaviour")
    evidence: str = Field(description="quote the existing code or explain why it is new")
    is_bug_fix: bool = Field(description="true if the change mainly corrects existing behaviour")


class Probe(BaseModel):
    code: str = Field(description="a short Python script using ONLY click's existing API that prints the current behaviour most relevant to the proposal (e.g. help output, a resolved value, an error message)")
    what_it_shows: str
    marker_if_already_supported: str = Field(description="a short exact substring the probe output WOULD contain if click already had the proposed behaviour, and would NOT contain otherwise (e.g. '[required]', 'hello ran'); empty if no such marker")
