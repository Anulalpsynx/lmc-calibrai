"""Stage 12, evidence report: evidence/report.md and evidence/report.html, plus evidence/funnel.json."""

from __future__ import annotations

import html
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from .config import FactoryConfig


def _load(p: Path, default=None):
    return json.loads(p.read_text()) if p.exists() else default


def _usage(rd: Path) -> list[dict]:
    f = rd / "usage.jsonl"
    if not f.exists():
        return []
    out = []
    for line in f.read_text().splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out


def _suffix(cfg: FactoryConfig) -> str:
    """The definitive run (the config's own seed) writes report.md; other seeds write report-seed<N>.md."""
    return "" if cfg.seed == FactoryConfig.load(Path(f"configs/{cfg.name}.yaml")).seed else f"-seed{cfg.seed}"


def collect(cfg: FactoryConfig) -> dict:
    ev = Path(cfg.evidence_dir)
    runs = sorted((ev / "runs").glob("*")) if (ev / "runs").exists() else []
    main = ev / "runs" / f"{cfg.name}-seed{cfg.seed}"
    flt = _load(main / "filters.json", {"log": [], "selected": [], "similarity": {}})
    cands = _load(main / "candidates.json", [])
    builds = [_load(p) for p in sorted((main / "builds").glob("*.json"))] if (main / "builds").exists() else []
    gates = {p.stem: _load(p) for p in sorted((main / "gates").glob("*.json"))} if (main / "gates").exists() else {}
    usage = _usage(main)
    readiness = _load(main / "readiness.json", _load(ev / "readiness.json", {"subsystems": {}}))
    baseline = _load(ev / "baseline.json", {})
    info = _load(ev / "bootstrap.json", {})
    # funnel
    rej = Counter()
    for e in flt["log"]:
        for r in e["reasons"]:
            rej[r.split(":")[0].strip()] += 1
    packaged = [b for b in builds if b and b.get("status") in ("packaged", "failed_gates")]
    def gate_ok(b, g):
        gg = gates.get(b.get("task_id", ""), {}) or {}
        return all(gg.get(x) for x in g)
    funnel = {
        "candidates": len(cands),
        "rejected_by_filter": dict(rej),
        "passed_filters": sum(1 for e in flt["log"] if not e["rejected"]),
        "selected_for_build": len(flt["selected"]),
        "build_attempted": len(builds),
        "packaged": len(packaged),
        "G0_lint": sum(1 for b in packaged if gate_ok(b, ["G0"])),
        "G1_nop": sum(1 for b in packaged if gate_ok(b, ["G0", "G1"])),
        "G2_oracle": sum(1 for b in packaged if gate_ok(b, ["G0", "G1", "G2"])),
        "G3_repeat": sum(1 for b in packaged if gate_ok(b, ["G0", "G1", "G2", "G3"])),
        "shipped": sum(1 for b in packaged if b.get("status") == "packaged" and gate_ok(b, ["G0", "G1", "G2", "G3"])),
    }
    (ev / f"funnel{_suffix(cfg)}.json").write_text(json.dumps(funnel, indent=1))
    other_runs = []
    for r in runs:
        s = _load(r / "summary.json")
        if s:
            u = _usage(r)
            s["calls_ok"] = sum(1 for x in u if x["status"] == "ok" and not x["cached"])
            s["models"] = dict(Counter(x["model"] for x in u if x["status"] == "ok" and not x["cached"]))
            other_runs.append({"run": r.name, **s})
    return {"cfg": cfg, "info": info, "baseline": baseline, "readiness": readiness, "cands": cands, "flt": flt,
            "builds": builds, "gates": gates, "usage": usage, "funnel": funnel, "runs": other_runs,
            "repeat": _load(ev / "repeatability.json", {}), "g6": _load(ev / "g6_agent_runs.json", {})}


FILTER_LABELS = {
    "a": "(a) bug fix, not a feature",
    "b": "(b) already supported at base",
    "c": "(c) overlaps upstream work after base",
    "d": "(d) out of scope / not testable offline",
    "e": "(e) duplicate or not selected",
    "screening": "(screening) no verdict",
}


def _task_rows(d) -> list[dict]:
    rows = []
    usage_by_task = defaultdict(lambda: {"calls": 0, "in": 0, "out": 0})
    for u in d["usage"]:
        for b in d["builds"]:
            if b and b["slug"] in u.get("stage", "") and not u["cached"]:
                usage_by_task[b["slug"]]["calls"] += 1
                usage_by_task[b["slug"]]["in"] += u["input_tokens"]
                usage_by_task[b["slug"]]["out"] += u["output_tokens"]
    for b in d["builds"]:
        if not b:
            continue
        g = d["gates"].get(b.get("task_id", ""), {}) or {}
        c = b["candidate"]
        rows.append({
            "slug": b["slug"], "task_id": b.get("task_id", "-"), "status": b["status"],
            "cell": f"{c['subsystem']}/{c['change_kind']}", "title": c["title"],
            "nop": g.get("nop_rewards"), "oracle": g.get("oracle_rewards"), "lint": "clean" if g.get("G0") else ("-" if not g else "FAIL"),
            "f2p": len(b.get("f2p", [])), "p2p": b.get("p2p_count", 0),
            "mutation": (b.get("G4") or {}).get("score"),
            "mutants": len((b.get("G4") or {}).get("mutants", [])),
            "g5_uncovered": (b.get("G5") or {}).get("uncovered_criteria"),
            "g5_unfair_dropped": len((b.get("G5") or {}).get("unfair_dropped", [])),
            "seconds": b.get("seconds"), "calls": usage_by_task[b["slug"]]["calls"],
            "tokens_in": usage_by_task[b["slug"]]["in"], "tokens_out": usage_by_task[b["slug"]]["out"],
            "models": b.get("models_by_stage", {}), "manual_fixes": b.get("manual_fixes", 0),
            "discard_reason": b.get("discard_reason"), "modules": c.get("touched_modules"), "api": c.get("api_surface"),
        })
    return rows


def write_report(cfg: FactoryConfig) -> tuple[Path, Path]:
    d = collect(cfg)
    ev = Path(cfg.evidence_dir)
    rows = _task_rows(d)
    md = []
    md.append("# Evidence report: LMC CalibrAI\n")
    info = d["info"]
    md.append(f"- Repository: {info.get('repo_url')} at tag `{info.get('base_tag')}` = `{info.get('base_commit')}`")
    md.append(f"- Upstream `main` checked for overlap: `{info.get('upstream_main')}` ({info.get('upstream_commits_after_base')} commits after base)")
    md.append(f"- Profile: `{cfg.profile}`, seed {cfg.seed}, usage cap {cfg.usage_cap_calls} model calls per run")
    b = d["baseline"]
    md.append(f"- Baseline: {len(b.get('passing', []))} tests pass in all 3 Docker runs; excluded: " + "; ".join(b.get("exclusion_reasons", [])) + "\n")
    md.append("## Funnel\n")
    f = d["funnel"]
    md.append("| stage | count |\n|---|---|")
    md.append(f"| candidates sampled | {f['candidates']} |")
    for k, v in sorted(f["rejected_by_filter"].items()):
        md.append(f"| rejected/held by filter {FILTER_LABELS.get(k, k)} | {v} |")
    for k in ("passed_filters", "selected_for_build", "build_attempted", "packaged", "G0_lint", "G1_nop", "G2_oracle", "G3_repeat", "shipped"):
        md.append(f"| {k.replace('_', ' ')} | {f[k]} |")
    md.append("\n## Tasks\n")
    md.append("| task | cell | nop (x3) | oracle (x3) | lint | F2P | P2P | mutation score | runtime s | model calls | tokens in/out | manual fixes |")
    md.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        if r["status"] != "packaged":
            continue
        md.append(f"| `{r['task_id']}` | {r['cell']} | {r['nop']} | {r['oracle']} | {r['lint']} | {r['f2p']} | {r['p2p']} | "
                  f"{r['mutation']} ({r['mutants']} mutants) | {r['seconds']} | {r['calls']} | {r['tokens_in']}/{r['tokens_out']} | {r['manual_fixes']} |")
    low = [r for r in rows if r["status"] == "packaged" and isinstance(r["mutation"], (int, float)) and r["mutation"] < cfg.mutation_threshold]
    if low:
        md.append(f"\nMutation threshold is {cfg.mutation_threshold}. Below it (reported, not hidden): "
                  + ", ".join(f"`{r['task_id']}` {r['mutation']} on {r['mutants']} mutants" for r in low)
                  + (". G4 blocks shipping in this configuration, so this should not happen; check the run records."
                     if cfg.mutation_blocking else ". G4 is advisory in this configuration (mutation_blocking: false)."))
    elif cfg.mutation_blocking:
        md.append(f"\nG4 blocks shipping: every shipped task reaches mutation score >= {cfg.mutation_threshold} "
                  f"(up to {cfg.mutation_rounds} test-repair rounds; candidates that never reach it are discarded and listed below). "
                  "Docstring changes are not generated as mutants (they cannot change behaviour).")
    extra_rows = []
    for r in rows:
        if r["status"] != "packaged":
            continue
        tt = Path(cfg.tasks_dir) / r["task_id"] / "task.toml"
        if tt.exists():
            import tomllib
            m = tomllib.loads(tt.read_text()).get("metadata", {})
            extra_rows.append(f"| `{r['task_id']}` | {m.get('backcompat_tests', '-')} | {m.get('review_hardening_tests', 0)} | "
                              f"{m.get('examples_checked', '-')} | {m.get('examples_corrected', '-')} | {m.get('examples_dropped', '-')} | "
                              f"{m.get('examples_unverified', '-')} | {m.get('mutation_repair_rounds', '-')} |")
    if extra_rows:
        md.append("\n### Backward compatibility, review hardening and spec examples (G6)\n")
        md.append("Backward-compatibility tests pass on the base commit and on the reference, so they are part of pass_to_pass: "
                  "an implementation that changes click's default behaviour scores 0.0. G6 runs every spec example against the reference.\n")
        md.append("| task | backward-compat tests | review-hardening tests | examples run | corrected | dropped | unverified | G4 repair rounds |")
        md.append("|---|---|---|---|---|---|---|---|")
        md += extra_rows
    md.append("\nModels per stage:\n")
    for r in rows:
        if r["status"] == "packaged":
            md.append(f"- `{r['task_id']}`: " + ", ".join(f"{k}={v}" for k, v in sorted(r["models"].items())))
    md.append("\n## Variation matrix\n")
    md.append("| task | subsystem | change kind | touched modules | API surface |\n|---|---|---|---|---|")
    for r in rows:
        if r["status"] == "packaged":
            sub, kind = r["cell"].split("/")
            api = " ".join("; ".join(r["api"] or []).split())[:200].replace("|", "\\|")
            md.append(f"| {r['title']} | {sub} | {kind} | {', '.join(r['modules'] or [])} | `{api}` |")
    md.append("\n## Readiness assessment\n")
    md.append("| subsystem | coverage % | mapped tests | public names | doc ratio | classes | churn 12m | readiness | ideation weight | narrative |")
    md.append("|---|---|---|---|---|---|---|---|---|---|")
    for k, v in sorted(d["readiness"].get("subsystems", {}).items(), key=lambda kv: -kv[1]["readiness"]):
        md.append(f"| {k} | {v['coverage_pct']} | {v['mapped_tests']} | {v['public_names']} | {v['doc_ratio']} | {v['public_classes']} | "
                  f"{v['churn_12m_lines']} | {v['readiness']} | {v['ideation_weight']} | {v.get('narrative', '')} |")
    md.append("\n## Filter log (every candidate)\n")
    for e in d["flt"]["log"]:
        status = "selected" if e.get("selected") else ("rejected" if e["rejected"] else "not selected")
        md.append(f"- [{e['index']}] **{e['title']}** ({'/'.join(e['cell'])}): {status}. " + "; ".join(e["reasons"]))
    md.append("\n## Failure cases and discards\n")
    fails = [r for r in rows if r["status"] != "packaged"]
    if not fails:
        md.append("None in this run.")
    for r in fails:
        md.append(f"- `{r['slug']}` ({r['cell']}): **{r['status']}**: {r['discard_reason'] or 'failed a Harbor gate'}")
    md.append("\n## Repeatability\n")
    rep = d["repeat"]
    if rep:
        for k, v in rep.items():
            md.append(f"- **{k}**: {v}")
    else:
        md.append("Not recorded yet.")
    md.append("\n## Runs and yield per profile/model\n")
    md.append("| run | profile | candidates | built | shipped | fresh model calls | models used | seconds |\n|---|---|---|---|---|---|---|---|")
    for r in d["runs"]:
        md.append(f"| {r['run']} | {r['profile']} | {r['candidates']} | {r['built']} | {r['shipped']} | {r['calls_ok']} | {r['models']} | {r['seconds']} |")
    if d["g6"]:
        md.append("\n## G6: real agent solve attempts\n")
        md.append("```\n" + json.dumps(d["g6"], indent=1)[:4000] + "\n```")
    md.append("\n## Manual fixes\n")
    md.append(f"Total manual fixes to generated tasks: **{sum(r['manual_fixes'] for r in rows)}**. Raw Harbor job outputs are in `evidence/harbor/`.")
    md_text = "\n".join(md) + "\n"
    md_path = ev / f"report{_suffix(cfg)}.md"
    md_path.write_text(md_text)
    html_path = ev / f"report{_suffix(cfg)}.html"
    html_path.write_text(_html(md_text, d, rows))
    return md_path, html_path


def _heat(d, rows) -> str:
    sel = [r for r in rows if r["status"] == "packaged"]
    idx = {}
    for i, c in enumerate(d["cands"]):
        idx[c["slug"]] = i
    sims = d["flt"].get("similarity", {})
    if not sel:
        return ""
    cells = ["<table class='heat'><tr><th></th>" + "".join(f"<th>{html.escape(r['slug'][:18])}</th>" for r in sel) + "</tr>"]
    for a in sel:
        row = [f"<tr><th>{html.escape(a['slug'][:18])}</th>"]
        for b in sel:
            ia, ib = idx.get(a["slug"]), idx.get(b["slug"])
            if ia is None or ib is None:
                v = 0.0
            elif ia == ib:
                v = 1.0
            else:
                v = sims.get(f"{min(ia, ib)},{max(ia, ib)}", 0.0)
            shade = int(255 - 180 * v)
            row.append(f"<td style='background: rgb(255,{shade},{shade})'>{v:.2f}</td>")
        cells.append("".join(row) + "</tr>")
    cells.append("</table>")
    return "".join(cells)


def _html(md_text: str, d, rows) -> str:
    body = []
    in_table = False
    for line in md_text.splitlines():
        if line.startswith("|"):
            cols = [html.escape(c.strip().replace("\\|", "|").strip("`")) for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
            if set("".join(cols)) <= set("-: "):
                continue
            if not in_table:
                body.append("<table><tr>" + "".join(f"<th>{c}</th>" for c in cols) + "</tr>")
                in_table = True
            else:
                body.append("<tr>" + "".join(f"<td>{c}</td>" for c in cols) + "</tr>")
            continue
        if in_table:
            body.append("</table>")
            in_table = False
        if line.startswith("# "):
            body.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("## "):
            title = line[3:]
            body.append(f"<h2>{html.escape(title)}</h2>")
            if title == "Variation matrix":
                body.append("<p>Pairwise similarity of shipped tasks (behaviour, API surface, touched modules):</p>" + _heat(d, rows))
        elif line.startswith("- "):
            body.append(f"<li>{html.escape(line[2:])}</li>")
        elif line.strip():
            body.append(f"<p>{html.escape(line)}</p>")
    if in_table:
        body.append("</table>")
    css = ("body{font-family:system-ui,sans-serif;max-width:1200px;margin:2rem auto;color:#1f2933}"
           "table{border-collapse:collapse;margin:1rem 0;font-size:13px}td,th{border:1px solid #cbd2d9;padding:4px 8px;vertical-align:top}"
           "th{background:#f0f4f8}h2{border-bottom:2px solid #e4e7eb;padding-bottom:4px}.heat td{text-align:center;min-width:60px}")
    return f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>LMC CalibrAI: evidence report</title><style>{css}</style></head><body>{''.join(body)}</body></html>"
