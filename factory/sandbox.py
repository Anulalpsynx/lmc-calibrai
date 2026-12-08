"""Scratch workspaces and containerised test runs.

A scratch workspace is a git worktree of the base commit on the host. Model edits are applied to it
as text; the code only ever runs inside the base image with the network disabled, with the scratch
`src/` mounted over the image's pristine `/app/src`."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from .adapters.base import RepoAdapter
from .docker import must, run_container, sh, tmpdir


def make_worktree(repo: Path, dest: Path, base_commit: str) -> Path:
    if dest.exists():
        sh(["git", "worktree", "remove", "--force", str(dest)], cwd=repo)
        shutil.rmtree(dest, ignore_errors=True)
    sh(["git", "worktree", "prune"], cwd=repo)
    must(["git", "worktree", "add", "-q", "--detach", str(dest), base_commit], cwd=repo)
    return dest


def reset_worktree(wt: Path, base_commit: str) -> None:
    must(["git", "checkout", "-q", "--", "."], cwd=wt)
    must(["git", "reset", "-q", "--hard", base_commit], cwd=wt)
    must(["git", "clean", "-qfdx"], cwd=wt)


def format_changed(wt: Path, source_dir: str) -> None:
    """Format the changed files with the repository's own formatter settings (ruff format, the
    formatter click uses). Formatting parses the code; it never executes it."""
    import sys

    changed = [ln.strip() for ln in sh(["git", "diff", "--name-only", "--", source_dir], cwd=wt).out.splitlines()]
    changed += [ln.strip() for ln in sh(["git", "ls-files", "--others", "--exclude-standard", "--", source_dir], cwd=wt).out.splitlines()]
    py = [c for c in changed if c.endswith(".py")]
    if py:
        ruff = Path(sys.executable).parent / "ruff"
        sh([str(ruff) if ruff.exists() else "ruff", "format", "--quiet", *py], cwd=wt)


def src_diff(wt: Path, source_dir: str) -> str:
    format_changed(wt, source_dir)
    sh(["git", "add", "-N", source_dir], cwd=wt)  # include new files in the diff
    return must(["git", "diff", "--no-color", "--binary", "--", source_dir], cwd=wt)


def apply_patch(wt: Path, patch: str) -> tuple[bool, str]:
    p = sh(["git", "apply", "--check", "-"], cwd=wt, input=patch)
    if p.rc != 0:
        return False, p.err
    p = sh(["git", "apply", "-"], cwd=wt, input=patch)
    return p.rc == 0, p.err


def run_verifier(
    adapter: RepoAdapter,
    image: str,
    src: Path | None,
    feature_files: dict[str, str],
    f2p: list[str],
    p2p: list[str],
    timeout: int = 1200,
) -> dict:
    """Run the task's own test.sh (identical to what Harbor runs) in the base image.

    Returns results (node id -> outcome), reward, details and the pytest log tail."""
    tests = tmpdir("factory-tests-")
    logs = tmpdir("factory-vlogs-")
    for name, text in adapter.verifier_files().items():
        (tests / name).write_text(text)
    (tests / "test.sh").chmod(0o755)
    (tests / "feature").mkdir()
    for rel, code in feature_files.items():
        (tests / "feature" / Path(rel).name).write_text(code)
    (tests / "fail_to_pass.json").write_text(json.dumps(f2p))
    (tests / "pass_to_pass.json").write_text(json.dumps(p2p))
    mounts = [(tests, "/tests", "ro"), (logs, "/logs", "rw")]
    if src is not None:
        mounts.append((src, f"{adapter.workdir}/{adapter.source_dir}", "ro"))
    # FACTORY_SANDBOX=1: the build gates run the same test.sh without the anti-tamper steps, so their logs
    # (which feed model prompts and the replay cache) are unchanged; Harbor runs always include them.
    p = run_container(image, "FACTORY_SANDBOX=1 bash /tests/test.sh", mounts=mounts, timeout=timeout, workdir=adapter.workdir)
    v = logs / "verifier"
    out = {"rc": p.rc, "results": {}, "reward": None, "details": {}, "log": ""}
    if (v / "results.json").exists():
        out["results"] = json.loads((v / "results.json").read_text())
    if (v / "reward.txt").exists():
        try:
            out["reward"] = float((v / "reward.txt").read_text().strip())
        except ValueError:
            pass
    if (v / "details.json").exists():
        out["details"] = json.loads((v / "details.json").read_text())
    if (v / "pytest.log").exists():
        out["log"] = sanitize((v / "pytest.log").read_text())
    shutil.rmtree(tests, ignore_errors=True)
    shutil.rmtree(logs, ignore_errors=True)
    return out


_TIMING = re.compile(r"\s+in \d+(\.\d+)?s( \(\d+:\d+:\d+\))?")


def sanitize(text: str) -> str:
    """Remove run-to-run noise (durations) from test output before it goes into a prompt, so the
    prompt, and therefore its cache key, is the same on every run (needed for --replay)."""
    return _TIMING.sub("", text)


def failure_output(adapter: RepoAdapter, image: str, src: Path | None, feature_files: dict[str, str],
                   test_ids: list[str], max_chars: int = 9000) -> str:
    """Re-run only the given tests and return their tracebacks, for feeding back to a model."""
    if not test_ids:
        return ""
    tests = tmpdir("factory-ftests-")
    for rel, code in feature_files.items():
        (tests / Path(rel).name).write_text(code)
    mounts = [(tests, "/feature", "ro")]
    if src is not None:
        mounts.append((src, f"{adapter.workdir}/{adapter.source_dir}", "ro"))
    ids = " ".join(f"'{t}'" for t in test_ids[:25])
    cmd = (
        "cp /feature/*.py tests/ 2>/dev/null; COLUMNS=80 TERM=dumb python -m pytest -p no:cacheprovider -q "
        f"--tb=short -rN {ids} 2>&1 | tail -c {max_chars}"
    )
    p = run_container(image, cmd, mounts=mounts, timeout=600, workdir=adapter.workdir)
    shutil.rmtree(tests, ignore_errors=True)
    return sanitize(p.out)[-max_chars:]
