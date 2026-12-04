"""Gates G0-G3 through Harbor itself, using the judges' exact commands:

  harbor run -p <task_dir> -a nop    -k 1 -o <out_dir> --no-delete -y   -> must be 0.0
  harbor run -p <task_dir> -a oracle -k 1 -o <out_dir> --no-delete -y   -> must be 1.0

G0 = harbor lint clean (all rules), G1 = nop, G2 = oracle, G3 = G1+G2 repeated, identical rewards."""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from rich.console import Console

from .docker import harbor_lint, harbor_run

console = Console()


def harbor_bin() -> str:
    import sys

    local = Path(sys.executable).parent / "harbor"
    return str(local) if local.exists() else (shutil.which("harbor") or "harbor")


def validate_task(task_dir: Path, evidence: Path, repeats: int = 3, stop_on_fail: bool = True) -> dict:
    tid = task_dir.name
    out = {"task": tid, "lint": [], "runs": [], "G0": False, "G1": False, "G2": False, "G3": False}
    lint = harbor_lint(task_dir, harbor_bin())
    out["lint"] = lint
    out["G0"] = len(lint) == 0
    lint_all = harbor_lint_all(task_dir)
    out["lint_all_rules"] = lint_all
    if not out["G0"] and stop_on_fail:
        return out
    nop, oracle = [], []
    for i in range(repeats):
        for agent, bucket in (("nop", nop), ("oracle", oracle)):
            t0 = time.time()
            r = harbor_run(task_dir, agent, evidence / "harbor" / tid / f"{agent}-{i + 1}", harbor_bin())
            r.update({"agent": agent, "repeat": i + 1, "seconds": round(time.time() - t0, 1)})
            out["runs"].append(r)
            bucket.append(r["reward"])
            console.print(f"    {tid} {agent} #{i + 1}: reward={r['reward']} ({r['seconds']}s)")
        if i == 0:
            out["G1"] = nop[0] == 0.0
            out["G2"] = oracle[0] == 1.0
            if stop_on_fail and not (out["G1"] and out["G2"]):
                return out
    out["G1"] = all(r == 0.0 for r in nop)
    out["G2"] = all(r == 1.0 for r in oracle)
    out["G3"] = len(set(nop)) == 1 and len(set(oracle)) == 1 and len(nop) == repeats
    out["nop_rewards"], out["oracle_rewards"] = nop, oracle
    return out


def harbor_lint_all(task_dir: Path) -> list[dict]:
    from .docker import sh

    p = sh([harbor_bin(), "lint", "--json", "--select", "ALL", str(task_dir)])
    try:
        return json.loads(p.out or "[]")
    except json.JSONDecodeError:
        return [{"rule": "lint-crash", "message": (p.out + p.err)[-500:]}]
