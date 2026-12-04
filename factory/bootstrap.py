"""Stage 1, bootstrap: clone the repo, pin the base commit, build the base image and record the
baseline (3 clean runs of the full suite in Docker, plus one coverage run)."""

from __future__ import annotations

import json
import time
from pathlib import Path

from rich.console import Console

from .adapters.base import TEMPLATES, RepoAdapter
from .docker import build_image, must, run_container, sh, tmpdir

console = Console()


def clone(adapter: RepoAdapter, work: Path, base_tag: str) -> dict:
    repo = work / "repo"
    if not (repo / ".git").exists():
        must(["git", "clone", "-q", adapter.repo_url + ".git", str(repo)], timeout=1800)
    else:
        sh(["git", "fetch", "-q", "--tags", "origin"], cwd=repo, timeout=600)
    base_commit = must(["git", "rev-parse", f"refs/tags/{base_tag}^{{commit}}"], cwd=repo).strip()
    must(["git", "checkout", "-q", "--detach", base_commit], cwd=repo)
    must(["git", "reset", "-q", "--hard", base_commit], cwd=repo)
    must(["git", "clean", "-qfdx"], cwd=repo)
    head_main = must(["git", "rev-parse", "origin/main"], cwd=repo).strip()
    base_date = must(["git", "show", "-s", "--format=%cI", base_commit], cwd=repo).strip()
    upstream = work / "upstream"
    if not (upstream / ".git").exists() and not (upstream).exists():
        must(["git", "worktree", "add", "-q", "--detach", str(upstream), head_main], cwd=repo)
    else:
        sh(["git", "checkout", "-q", "--detach", head_main], cwd=upstream)
    later = must(["git", "log", "--format=%h %s", f"{base_commit}..{head_main}"], cwd=repo).strip().splitlines()
    return {
        "repo_url": adapter.repo_url,
        "base_tag": base_tag,
        "base_commit": base_commit,
        "base_commit_date": base_date,
        "upstream_main": head_main,
        "upstream_commits_after_base": len(later),
        "upstream_subjects": later[:400],
    }


def image_tags(adapter: RepoAdapter, base_commit: str) -> dict:
    return {
        "base": f"factory/{adapter.name}-base:{base_commit[:12]}",
        "tools": f"factory/{adapter.name}-tools:{base_commit[:12]}",
    }


def build_images(adapter: RepoAdapter, base_commit: str) -> dict:
    tags = image_tags(adapter, base_commit)
    ctx = tmpdir()
    build_image(tags["base"], ctx, adapter.env_dockerfile(base_commit))
    ctx2 = tmpdir()
    build_image(tags["tools"], ctx2, adapter.tools_dockerfile(tags["base"]))
    return tags


def run_suite(adapter: RepoAdapter, image: str, coverage: bool = False, extra_mounts=None) -> dict:
    logs = tmpdir("factory-logs-")
    runner = tmpdir("factory-runner-")
    (runner / "factory_report.py").write_text((TEMPLATES / "factory_report.py").read_text())
    t0 = time.time()
    p = run_container(
        image,
        adapter.baseline_command(coverage),
        mounts=[(logs, "/logs", "rw"), (runner, "/runner", "ro")] + (extra_mounts or []),
        workdir=adapter.workdir,
    )
    elapsed = time.time() - t0
    res = json.loads((logs / "results.json").read_text()) if (logs / "results.json").exists() else {}
    dur = json.loads((logs / "durations.json").read_text()) if (logs / "durations.json").exists() else {}
    cov = json.loads((logs / "coverage.json").read_text()) if (logs / "coverage.json").exists() else None
    tail = (logs / "pytest.log").read_text()[-1500:] if (logs / "pytest.log").exists() else p.err[-1500:]
    return {"results": res, "durations": dur, "coverage": cov, "elapsed_s": round(elapsed, 1), "log_tail": tail}


def baseline(adapter: RepoAdapter, tags: dict, runs: int = 3) -> dict:
    outcomes = []
    for i in range(runs):
        r = run_suite(adapter, tags["base"])
        console.print(f"  baseline run {i + 1}: {sum(v == 'passed' for v in r['results'].values())} passed, "
                      f"{sum(v == 'failed' for v in r['results'].values())} failed in {r['elapsed_s']}s")
        outcomes.append(r)
    cov_run = run_suite(adapter, tags["tools"], coverage=True)
    all_ids = sorted(set().union(*[o["results"].keys() for o in outcomes]))
    passing, flaky, failing, skipped = [], [], [], []
    for t in all_ids:
        vals = [o["results"].get(t, "missing") for o in outcomes]
        if all(v == "passed" for v in vals):
            passing.append(t)
        elif any(v == "passed" for v in vals):
            flaky.append({"test": t, "outcomes": vals})
        elif all(v == "skipped" for v in vals):
            skipped.append(t)
        else:
            failing.append({"test": t, "outcomes": vals})
    # Per-module line coverage for the readiness assessment.
    module_cov = {}
    if cov_run["coverage"]:
        for f, d in cov_run["coverage"]["files"].items():
            module_cov[Path(f).name] = round(d["summary"]["percent_covered"], 1)
    return {
        "runs": runs,
        "counts_per_run": [
            {k: sum(v == k for v in o["results"].values()) for k in ("passed", "failed", "skipped")} for o in outcomes
        ],
        "elapsed_s_per_run": [o["elapsed_s"] for o in outcomes],
        "passing": passing,
        "flaky_excluded": flaky,
        "failing_excluded": failing,
        "skipped": skipped,
        "exclusion_reasons": _explain(failing, flaky),
        "durations": outcomes[0]["durations"],
        "module_coverage": module_cov,
        "coverage_total": round(cov_run["coverage"]["totals"]["percent_covered"], 1) if cov_run["coverage"] else None,
    }


def _explain(failing: list[dict], flaky: list[dict]) -> list[str]:
    reasons = []
    less = [f["test"] for f in failing if "echo_via_pager" in f["test"] and "less" in f["test"]]
    if less:
        reasons.append(
            f"{len(less)} test_echo_via_pager[*less*] cases fail in every run because the pinned image has no `less` "
            "binary (the image is built without apt so builds need no network). Excluded from pass_to_pass."
        )
    other = [f["test"] for f in failing if f["test"] not in less]
    if other:
        reasons.append(f"{len(other)} other tests fail in every baseline run and are excluded: {other[:20]}")
    if flaky:
        reasons.append(f"{len(flaky)} tests changed outcome across the 3 runs (flaky) and are excluded.")
    return reasons
