"""Full adapter for pallets/click (Python, pytest, `pip install -e .`)."""

from __future__ import annotations

from .base import TEMPLATES

# Base image pinned by digest (python:3.12 on Debian trixie; includes git).
BASE_IMAGE = "python:3.12@sha256:c4aa5ba43fd26d3474002e6cac09b44e1ff61bd25429a727db81c2d3bd502bcd"

# Test dependencies, pinned to click's own uv.lock versions, fetched by BuildKit ADD with checksums.
# Nothing is downloaded inside RUN steps, so builds are reproducible and verification needs no network.
WHEELS = [
    ("pytest-9.0.2-py3-none-any.whl", "711ffd45bf766d5264d487b917733b453d917afd2b0ad65223959f59089f875b",
     "https://files.pythonhosted.org/packages/3b/ab/b3226f0bd7cdcf710fbede2b3548584366da3b19b5021e74f5bde2a8fa3f/pytest-9.0.2-py3-none-any.whl"),
    ("iniconfig-2.3.0-py3-none-any.whl", "f631c04d2c48c52b84d0d0549c99ff3859c98df65b3101406327ecc7d53fbf12",
     "https://files.pythonhosted.org/packages/cb/b1/3846dd7f199d53cb17f49cba7e651e9ce294d8497c8c150530ed11865bb8/iniconfig-2.3.0-py3-none-any.whl"),
    ("pluggy-1.6.0-py3-none-any.whl", "e920276dd6813095e9377c0bc5566d94c932c33b27a3e3945d8389c374dd4746",
     "https://files.pythonhosted.org/packages/54/20/4d324d65cc6d9205fabedc306948156824eb9f0ee1633355a8f7ec5c66bf/pluggy-1.6.0-py3-none-any.whl"),
    ("packaging-26.0-py3-none-any.whl", "b36f1fef9334a5588b4166f8bcd26a14e521f2b55e6b9de3aaa80d3ff7a37529",
     "https://files.pythonhosted.org/packages/b7/b9/c538f279a4e237a006a2c98387d081e9eb060d203d8ed34467cc0f0b9b53/packaging-26.0-py3-none-any.whl"),
    ("pygments-2.20.0-py3-none-any.whl", "81a9e26dd42fd28a23a2d169d86d7ac03b46e2f8b59ed4698fb4785f946d0176",
     "https://files.pythonhosted.org/packages/f4/7e/a72dd26f3b0f4f2bf1dd8923c85f7ceb43172af56d63c7383eb62b332364/pygments-2.20.0-py3-none-any.whl"),
    ("flit_core-3.12.0-py3-none-any.whl", "e7a0304069ea895172e3c7bb703292e992c5d1555dd1233ab7b5621b5b69e62c",
     "https://files.pythonhosted.org/packages/f2/65/b6ba90634c984a4fcc02c7e3afe523fef500c4980fec67cc27536ee50acf/flit_core-3.12.0-py3-none-any.whl"),
]
COVERAGE_WHEEL = (
    "coverage-7.18.0-cp312-cp312-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl",
    "d1a1a25e4b1090df14e09d75f6d9d72540533861ddc1c42e496aa00a92a49155",
    "https://files.pythonhosted.org/packages/38/06/14603f50a8424cbb276163059b1de82159e50843f487ce322fc65b2ceed9/coverage-7.18.0-cp312-cp312-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl",
)

PYTEST_CMD = (
    "python -m pytest -p no:cacheprovider -p factory_report --continue-on-collection-errors -q -rN tests"
)

SUBSYSTEMS = {
    "parameter_types": {
        "description": "ParamType subclasses and value conversion (click.types): Choice, IntRange, Path, File, DateTime, Tuple, custom types.",
        "modules": ["types.py"],
        "tests": ["tests/test_types", "tests/test_basic.py"],
    },
    "option_argument_parsing": {
        "description": "How options and arguments are declared and parsed: Option/Argument, flags, multiple, nargs, the parser.",
        "modules": ["parser.py", "core.py"],
        "tests": ["tests/test_options.py", "tests/test_arguments.py", "tests/test_parser.py", "tests/test_normalization.py"],
    },
    "commands_groups_context": {
        "description": "Command, Group, chaining, Context objects, invocation, decorators and context passing to subcommands.",
        "modules": ["core.py", "decorators.py", "globals.py"],
        "tests": ["tests/test_commands.py", "tests/test_chain.py", "tests/test_context.py", "tests/test_command_decorators.py", "tests/test_custom_classes.py"],
    },
    "help_formatting": {
        "description": "Help pages, usage lines, HelpFormatter, text wrapping, sections, epilogs.",
        "modules": ["formatting.py", "_textwrap.py", "core.py"],
        "tests": ["tests/test_formatting.py", "tests/test_info_dict.py"],
    },
    "prompts_termui": {
        "description": "Interactive helpers: prompt, confirm, progress bars, style/secho, pause, edit, getchar.",
        "modules": ["termui.py", "_termui_impl.py", "utils.py"],
        "tests": ["tests/test_termui.py", "tests/test_utils"],
    },
    "testing_utilities": {
        "description": "click.testing: CliRunner, Result, isolated filesystem, input/output capture.",
        "modules": ["testing.py"],
        "tests": ["tests/test_testing.py"],
    },
    "shell_completion": {
        "description": "Shell completion classes, CompletionItem, completion of parameters and commands.",
        "modules": ["shell_completion.py"],
        "tests": ["tests/test_shell_completion.py"],
    },
    "envvar_default_resolution": {
        "description": "Where a parameter value comes from: envvars, auto_envvar_prefix, default_map, defaults, ParameterSource.",
        "modules": ["core.py"],
        "tests": ["tests/test_defaults.py", "tests/test_basic.py", "tests/test_options.py"],
    },
}


class ClickAdapter:
    name = "click"
    language = "python"
    repo_url = "https://github.com/pallets/click"
    license = "BSD-3-Clause"
    workdir = "/app"
    source_dir = "src"
    tests_dir = "tests"
    package_dir = "src/click"

    def _base(self, base_commit: str) -> str:
        adds = "\n".join(f"ADD --checksum=sha256:{sha} {url} /wheels/" for _, sha, url in WHEELS)
        return f"""FROM {BASE_IMAGE}
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 \\
    PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_INDEX=1 COLUMNS=80 TERM=dumb
# Pristine checkout of the recorded base commit (BuildKit fetches it; no network needed in RUN steps).
ADD --keep-git-dir=true {self.repo_url}.git#{base_commit} /app
{adds}
WORKDIR /app
RUN git checkout -q --detach {base_commit} \\
 && pip install --no-cache-dir --find-links /wheels pytest==9.0.2 flit_core==3.12.0 \\
 && pip install --no-cache-dir --no-deps --no-build-isolation -e /app \\
 && useradd -m -u 1000 agent && chown -R agent:agent /app \\
 && git config --system --add safe.directory /app
"""

    def env_dockerfile(self, base_commit: str) -> str:
        return self._base(base_commit)

    def verifier_dockerfile(self, base_commit: str) -> str:
        return self._base(base_commit) + "COPY . /tests/\n"

    def tools_dockerfile(self, base_image: str) -> str:
        name, sha, url = COVERAGE_WHEEL
        return (
            f"FROM {base_image}\nADD --checksum=sha256:{sha} {url} /wheels/\n"
            "RUN pip install --no-cache-dir --find-links /wheels coverage==7.18.0\n"
        )

    def verifier_files(self) -> dict[str, str]:
        return {n: (TEMPLATES / n).read_text() for n in ("test.sh", "grade.py", "factory_report.py", "tamper_guard.py", "verifier_canary.py")}

    def solve_sh(self) -> str:
        return (TEMPLATES / "solve.sh").read_text()

    def feature_test_relpath(self, slug: str) -> str:
        return f"tests/test_factory_{slug.replace('-', '_')}.py"

    def test_id(self, relpath: str, func: str) -> str:
        return f"{relpath}::{func}"

    def baseline_command(self, coverage: bool) -> str:
        env = "export PYTHONPATH=/runner FACTORY_REPORT=/logs/results.json FACTORY_DURATIONS=/logs/durations.json; "
        if coverage:
            return env + (
                "python -m coverage run --source=click -m pytest -p no:cacheprovider -p factory_report "
                "--continue-on-collection-errors -q -rN tests > /logs/pytest.log 2>&1; "
                "python -m coverage json -o /logs/coverage.json > /dev/null 2>&1; true"
            )
        return env + PYTEST_CMD + " > /logs/pytest.log 2>&1; true"

    def subsystems(self) -> dict[str, dict]:
        return SUBSYSTEMS

    def changelog_path(self) -> str:
        return "CHANGES.md"

    def mutation_operators(self) -> list[str]:
        from ..mutate import OPERATORS

        return list(OPERATORS)
