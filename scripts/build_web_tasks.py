"""Rebuild web/tasks.json (the live prototype's task data) from the task packages.

Usage: python scripts/build_web_tasks.py OLD_TASKS_JSON OUT_JSON [VALIDATE_JOB_DIR]
OLD_TASKS_JSON supplies the browser-runnable subset of click's tests (p2p_browser) and the
earlier recorded Harbor rewards; everything else is read from tasks/ and tasks-seed11/.
With VALIDATE_JOB_DIR (output of scripts/validate_all.sh) the Harbor rewards are replaced by that run."""
import glob
import json
import os
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def harbor_rewards(job_dir: str, name: str) -> dict:
    out = {}
    for agent in ("nop", "oracle"):
        files = sorted(glob.glob(f"{job_dir}/{name}/{agent}/*/*/result.json"))
        for i, f in enumerate(files, 1):
            r = ((json.load(open(f)).get("verifier_result") or {}).get("rewards") or {}).get("reward")
            out[f"{agent}-{i}"] = r
    return out


def main(old_path: str, out_path: str, job_dir: str | None = None) -> None:
    old = {t["name"]: t for t in json.load(open(old_path))}
    out = []
    for d in sorted(ROOT.glob("tasks/*/")) + sorted(ROOT.glob("tasks-seed11/*/")):
        name = d.name
        prev = old[name]
        meta = tomllib.loads((d / "task.toml").read_text())["metadata"]
        feature = {f"tests/{p.name}": p.read_text() for p in sorted((d / "tests" / "feature").glob("test_*.py"))}
        t = dict(prev)
        t.update({
            "metadata": meta,
            "seed": meta.get("seed", prev["seed"]),
            "instruction": (d / "instruction.md").read_text(),
            "patch": (d / "solution" / "solution.patch").read_text(),
            "feature_tests": feature,
            "f2p": json.loads((d / "tests" / "fail_to_pass.json").read_text()),
            "p2p_count": len(json.loads((d / "tests" / "pass_to_pass.json").read_text())),
        })
        if job_dir:
            t["harbor"] = harbor_rewards(job_dir, name)
        out.append(t)
    with open(out_path, "w") as fh:
        json.dump(out, fh, separators=(",", ":"))
    print(f"wrote {len(out)} tasks to {out_path}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
