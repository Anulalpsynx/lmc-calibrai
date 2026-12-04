"""Stage 2, codebase readiness assessment: scores each subsystem on how well it can support
good tasks, then turns the scores into ideation weights.

Dimensions (each normalised to 0..1):
- tests: line coverage of the subsystem's modules (baseline coverage run) and mapped test count,
  minus a penalty for flaky/excluded tests
- api: public names defined in the modules and the share with docstrings
- extension: public classes and public methods (subclassing / hook points) and callback parameters
- coupling: import fan-in and fan-out between modules (lower is better for isolated tasks)
- activity: git churn (lines changed) in the 12 months before the base commit
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from pydantic import BaseModel

from .docker import sh

WEIGHTS = {"tests": 0.35, "api": 0.2, "extension": 0.2, "coupling": 0.1, "activity": 0.15}


class Narrative(BaseModel):
    subsystem: str
    narrative: str


class Narratives(BaseModel):
    items: list[Narrative]


def _churn(repo: Path, modules: list[str], package_dir: str, base_commit: str, base_date: str) -> int:
    since = (dt.datetime.fromisoformat(base_date) - dt.timedelta(days=365)).date().isoformat()
    files = [f"{package_dir}/{m}" for m in modules]
    p = sh(["git", "log", f"--since={since}", "--numstat", "--format=", base_commit, "--", *files], cwd=repo)
    total = 0
    for line in p.out.splitlines():
        parts = line.split("\t")
        if len(parts) == 3 and parts[0].isdigit():
            total += int(parts[0]) + int(parts[1])
    return total


def assess(repo: Path, repomap: dict, baseline: dict, subsystems: dict, package_dir: str, base_commit: str,
           base_date: str, focus: list[str]) -> dict:
    modules = repomap["modules"]
    # import graph between package modules
    fan_in = {m: 0 for m in modules}
    for m, info in modules.items():
        for imp in info["imports"]:
            target = imp.split(".")[-1] + ".py"
            if target in fan_in and target != m:
                fan_in[target] += 1
    total_dur = sum(baseline["durations"].values()) or 1.0
    excluded = [f["test"] for f in baseline["failing_excluded"]] + [f["test"] for f in baseline["flaky_excluded"]]
    rows = {}
    for name, sub in subsystems.items():
        mods = [m for m in sub["modules"] if m in modules]
        tests = [t for t in baseline["passing"] if any(t.startswith(p) for p in sub["tests"])]
        excl = [t for t in excluded if any(t.startswith(p) for p in sub["tests"])]
        cov = [baseline["module_coverage"].get(m) for m in mods if baseline["module_coverage"].get(m) is not None]
        coverage = sum(cov) / len(cov) if cov else 0.0
        runtime = sum(baseline["durations"].get(t, 0.0) for t in tests) / total_dur
        api_names = [n for n, m in repomap["public_api"].items() if m in mods]
        pub_fns = [f for m in mods for f in modules[m]["functions"] if not f["name"].startswith("_")]
        pub_meths = [meth for m in mods for c in modules[m]["classes"] for meth in c["methods"]]
        documented = [x for x in pub_fns + pub_meths if x["doc"]]
        doc_ratio = len(documented) / max(1, len(pub_fns) + len(pub_meths))
        classes = [c for m in mods for c in modules[m]["classes"] if not c["name"].startswith("_")]
        callbacks = sum((repo / package_dir / m).read_text().count("callback") for m in mods)
        fin = sum(fan_in[m] for m in mods)
        fout = sum(len(modules[m]["imports"]) for m in mods)
        churn = _churn(repo, mods, package_dir, base_commit, base_date)
        s_tests = max(0.0, 0.6 * coverage / 100 + 0.4 * min(1.0, len(tests) / 250) - 0.02 * len(excl))
        s_api = 0.6 * min(1.0, len(api_names) / 15) + 0.4 * doc_ratio
        s_ext = 0.5 * min(1.0, len(classes) / 12) + 0.3 * min(1.0, len(pub_meths) / 60) + 0.2 * min(1.0, callbacks / 40)
        s_coup = 1.0 - min(1.0, (fin + fout) / 30)
        s_act = min(1.0, churn / 1500)
        score = (WEIGHTS["tests"] * s_tests + WEIGHTS["api"] * s_api + WEIGHTS["extension"] * s_ext
                 + WEIGHTS["coupling"] * s_coup + WEIGHTS["activity"] * s_act)
        rows[name] = {
            "modules": mods,
            "coverage_pct": round(coverage, 1),
            "mapped_tests": len(tests),
            "runtime_share": round(runtime, 3),
            "excluded_tests": len(excl),
            "public_names": len(api_names),
            "doc_ratio": round(doc_ratio, 2),
            "public_classes": len(classes),
            "public_methods": len(pub_meths),
            "callback_mentions": callbacks,
            "fan_in": fin,
            "fan_out": fout,
            "churn_12m_lines": churn,
            "scores": {"tests": round(s_tests, 3), "api": round(s_api, 3), "extension": round(s_ext, 3),
                       "coupling": round(s_coup, 3), "activity": round(s_act, 3)},
            "readiness": round(score, 3),
        }
    in_focus = {k: v["readiness"] for k, v in rows.items() if k in focus}
    tot = sum(in_focus.values()) or 1.0
    for k, v in rows.items():
        v["ideation_weight"] = round(in_focus.get(k, 0.0) / tot, 4)
    return {"method": WEIGHTS, "subsystems": rows}


def add_narratives(readiness: dict, llm) -> dict:
    table = {k: {kk: vv for kk, vv in v.items() if kk not in ("modules",)} for k, v in readiness["subsystems"].items()}
    prompt = (
        "You are assessing which parts of the Python CLI library `click` are good ground for realistic "
        "feature-development tasks for AI coding agents. For each subsystem below, write one or two plain "
        "sentences explaining its readiness score (test safety net, API stability, extension points, coupling, "
        "recent activity) and what kind of feature work it suits.\n\n" + json.dumps(table, indent=1)
    )
    try:
        res = llm.complete([{"role": "user", "content": prompt}], Narratives, "fast", "readiness_narrative")
        by = {n.subsystem: n.narrative for n in res.items}
    except Exception as e:  # narrative is optional; never block the run on it
        by = {}
        readiness["narrative_error"] = str(e)[:300]
    for k, v in readiness["subsystems"].items():
        v["narrative"] = by.get(k, "")
    return readiness
