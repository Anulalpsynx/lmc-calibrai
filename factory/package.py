"""Stage 9, packaging: one Harbor 0.25 task folder per task, with deterministic content (no
timestamps), so `--replay` rebuilds byte-identical packages."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import __version__
from .adapters.base import RepoAdapter


def task_id(adapter: RepoAdapter, slug: str, base_commit: str) -> str:
    return f"{adapter.name}-{slug}-{base_commit[:7]}"


def _toml_str(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def task_toml(adapter: RepoAdapter, tid: str, meta: dict, authors: list[str], description: str) -> str:
    md_lines = []
    for k in sorted(meta):
        v = meta[k]
        if isinstance(v, bool):
            md_lines.append(f"{k} = {'true' if v else 'false'}")
        elif isinstance(v, (int, float)):
            md_lines.append(f"{k} = {v}")
        elif isinstance(v, list):
            md_lines.append(f"{k} = [{', '.join(_toml_str(str(x)) for x in v)}]")
        elif isinstance(v, dict):
            continue
        else:
            md_lines.append(f"{k} = {_toml_str(str(v))}")
    models = meta.get("models_by_stage", {})
    model_lines = [f"{k} = {_toml_str(v)}" for k, v in sorted(models.items())]
    authors_toml = ", ".join(f"{{ name = {_toml_str(a)} }}" for a in authors)
    return f"""schema_version = "1.4"
source = {_toml_str(f"lmc-calibrai-taskforge {__version__} ({meta.get('generator', 'factory')})")}
artifacts = ["{adapter.workdir}/{adapter.source_dir}"]

[task]
name = {_toml_str(f"thattippu/{tid}")}
description = {_toml_str(description)}
keywords = {json.dumps([adapter.name, adapter.language, "feature-development", meta.get("subsystem", ""), meta.get("change_kind", "")])}
authors = [{authors_toml}]

[metadata]
{chr(10).join(md_lines)}

[metadata.models_by_stage]
{chr(10).join(model_lines)}

[verifier]
timeout_sec = 1200.0
environment_mode = "separate"

[verifier.environment]
network_mode = "no-network"
build_timeout_sec = 1800.0

[agent]
timeout_sec = 3600.0
user = "agent"

[environment]
network_mode = "public"
build_timeout_sec = 1800.0
"""


def write_task(
    out_root: Path,
    adapter: RepoAdapter,
    tid: str,
    base_commit: str,
    instruction: str,
    patch: str,
    feature_rel: str,
    feature_code: str,
    f2p: list[str],
    p2p: list[str],
    meta: dict,
    authors: list[str],
    description: str,
) -> Path:
    d = out_root / tid
    if d.exists():
        shutil.rmtree(d)
    (d / "environment").mkdir(parents=True)
    (d / "solution").mkdir()
    (d / "tests" / "feature").mkdir(parents=True)
    (d / "instruction.md").write_text(instruction)
    (d / "task.toml").write_text(task_toml(adapter, tid, meta, authors, description))
    (d / "environment" / "Dockerfile").write_text(adapter.env_dockerfile(base_commit))
    (d / "solution" / "solve.sh").write_text(adapter.solve_sh())
    (d / "solution" / "solve.sh").chmod(0o755)
    (d / "solution" / "solution.patch").write_text(patch)
    (d / "tests" / "Dockerfile").write_text(adapter.verifier_dockerfile(base_commit))
    for name, text in adapter.verifier_files().items():
        (d / "tests" / name).write_text(text)
    (d / "tests" / "test.sh").chmod(0o755)
    (d / "tests" / "feature" / Path(feature_rel).name).write_text(feature_code)
    (d / "tests" / "fail_to_pass.json").write_text(json.dumps(sorted(f2p), indent=1) + "\n")
    (d / "tests" / "pass_to_pass.json").write_text(json.dumps(sorted(p2p), indent=1) + "\n")
    return d
