"""Pydantic models for the factory configuration and model profiles."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, field_validator

SUBSYSTEMS = [
    "parameter_types",
    "option_argument_parsing",
    "commands_groups_context",
    "help_formatting",
    "prompts_termui",
    "testing_utilities",
    "shell_completion",
    "envvar_default_resolution",
]

CHANGE_KINDS = [
    "new_capability",
    "opt_in_behaviour_change",
    "new_rule_or_constraint",
    "new_interaction",
]


class ModelSpec(BaseModel):
    """One model endpoint in a tier's fallback chain."""

    backend: Literal["claude_code", "openai_compatible", "anthropic_api"]
    model: str
    base_url: str | None = None
    api_key_env: str | None = None
    max_tokens: int = 32000
    temperature: float = 0.2
    requests_per_minute: int = 8
    json_mode: bool = True  # send response_format={"type": "json_object"} (OpenAI-compatible backends)


class Profile(BaseModel):
    name: str
    description: str = ""
    tiers: dict[Literal["fast", "strong"], list[ModelSpec]]

    @classmethod
    def load(cls, path: str | Path) -> "Profile":
        return cls.model_validate(yaml.safe_load(Path(path).read_text()))


class FactoryConfig(BaseModel):
    """Everything that controls a factory run. Every field has a CLI override."""

    name: str = "click"
    adapter: Literal["click", "zod", "jsoncpp"] = "click"
    repo_url: str = "https://github.com/pallets/click"
    base_tag: str = "8.5.1"
    num_tasks: int = Field(6, ge=5, description="tasks to ship")
    num_candidates: int = Field(12, ge=5, description="ideas to sample before filtering")
    build_budget: int = Field(8, ge=5, description="max candidates to build (spares included)")
    difficulty_mix: dict[str, float] = {"medium": 0.5, "hard": 0.5}
    focus_areas: list[str] = Field(default_factory=lambda: list(SUBSYSTEMS))
    change_kinds: list[str] = Field(default_factory=lambda: list(CHANGE_KINDS))
    profile: str = "profiles/free.yaml"
    seed: int = 7
    usage_cap_calls: int = 300
    min_f2p: int = 4
    impl_iterations: int = 4
    repair_rounds: int = 2
    mutation_threshold: float = 0.8
    max_uncovered_ratio: float = Field(0.25, description="G5: max share of acceptance criteria without a passing test")
    max_mutants: int = 24
    mutation_rounds: int = 2
    mutation_blocking: bool = Field(True, description="G4 blocks shipping: a task below mutation_threshold is discarded")
    backcompat_tests: bool = Field(True, description="generate backward-compatibility tests (must pass on base and reference)")
    gate_repeats: int = 3
    similarity_threshold: float = 0.45
    interactive: bool = False
    parallel: int = Field(3, ge=1, le=8, description="tasks built concurrently")
    work_dir: str = ".work"
    tasks_dir: str = "tasks"
    evidence_dir: str = "evidence"
    team: str = "LMC Team"
    authors: list[str] = Field(default_factory=lambda: ["Muhsin Villan", "Anulal M G", "Dhanya Soman"])

    @field_validator("focus_areas")
    @classmethod
    def _check_focus(cls, v: list[str]) -> list[str]:
        bad = [s for s in v if s not in SUBSYSTEMS]
        if bad:
            raise ValueError(f"unknown focus areas {bad}; choose from {SUBSYSTEMS}")
        return v

    @field_validator("change_kinds")
    @classmethod
    def _check_kinds(cls, v: list[str]) -> list[str]:
        bad = [s for s in v if s not in CHANGE_KINDS]
        if bad:
            raise ValueError(f"unknown change kinds {bad}; choose from {CHANGE_KINDS}")
        return v

    @classmethod
    def load(cls, path: str | Path, **overrides) -> "FactoryConfig":
        data = yaml.safe_load(Path(path).read_text()) or {}
        data.update({k: v for k, v in overrides.items() if v is not None})
        return cls.model_validate(data)

    def dump(self, path: str | Path) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(yaml.safe_dump(self.model_dump(), sort_keys=False))
