"""RepoAdapter: everything the factory needs to know about one target repository.

The pipeline is repository-agnostic; it talks to the repo only through this protocol. `ClickAdapter`
is the full implementation. `zod_stub` and `jsoncpp_stub` document what the other two hackathon
repositories need and raise NotImplementedError.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol


class RepoAdapter(Protocol):
    name: str
    language: str
    repo_url: str
    license: str
    workdir: str  # repository path inside the task image
    source_dir: str  # relative path the agent may change; also the Harbor artifact path
    tests_dir: str  # relative path of the repo's own tests

    # --- environment -------------------------------------------------------
    def env_dockerfile(self, base_commit: str) -> str: ...
    def verifier_dockerfile(self, base_commit: str) -> str: ...
    def tools_dockerfile(self, base_image: str) -> str: ...

    # --- tests ---------------------------------------------------------------
    def verifier_files(self) -> dict[str, str]:
        """Files copied into every task's tests/ (runner, report plugin, grader)."""
        ...

    def feature_test_relpath(self, slug: str) -> str:
        """Where the hidden feature test file lands inside the repo at verify time."""
        ...

    def test_id(self, relpath: str, func: str) -> str: ...

    def baseline_command(self, coverage: bool) -> str:
        """Shell command run in the container that writes /logs/results.json (node id -> outcome)."""
        ...

    # --- code knowledge --------------------------------------------------------
    def subsystems(self) -> dict[str, dict]:
        """Subsystem name -> {modules: [...], tests: [...], description: str}."""
        ...

    def changelog_path(self) -> str: ...

    def mutation_operators(self) -> list[str]: ...


def get_adapter(name: str) -> RepoAdapter:
    if name == "click":
        from .click import ClickAdapter

        return ClickAdapter()
    if name == "zod":
        from .zod_stub import ZodAdapter

        return ZodAdapter()
    if name == "jsoncpp":
        from .jsoncpp_stub import JsoncppAdapter

        return JsoncppAdapter()
    raise ValueError(f"unknown adapter {name}")


TEMPLATES = Path(__file__).resolve().parent.parent / "templates"
