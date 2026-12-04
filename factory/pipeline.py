"""End-to-end orchestration. Every stage writes its output to the run directory and is skipped on
re-run when that output exists, so an interrupted run (rate limit, usage cap) resumes without losing work."""

from __future__ import annotations

import json
import time
from pathlib import Path

from rich.console import Console
from rich.table import Table

from . import bootstrap, filters, ideate, readiness, repomap, review
from .adapters.base import get_adapter
from .build import Ctx, build_task
from .config import FactoryConfig, Profile
from .llm import LLM, UsageCapReached
from .models import Candidate
from .validate import validate_task

console = Console()


def _load(p: Path):
    return json.loads(p.read_text()) if p.exists() else None


def _save(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, default=str))


def run_dir(cfg: FactoryConfig) -> Path:
    return Path(cfg.evidence_dir) / "runs" / f"{cfg.name}-seed{cfg.seed}"


def make_llm(cfg: FactoryConfig, replay: bool) -> LLM:
    prof = Profile.load(cfg.profile)
    return LLM(prof, cache_dir="cache/llm", usage_log=run_dir(cfg) / "usage.jsonl", usage_cap=cfg.usage_cap_calls, replay=replay)


def prepare(cfg: FactoryConfig, llm: LLM | None) -> Ctx:
    adapter = get_adapter(cfg.adapter)
    work = Path(cfg.work_dir).resolve() / cfg.name
    work.mkdir(parents=True, exist_ok=True)
    shared = Path(cfg.work_dir).resolve() / cfg.adapter / "state"
    if cfg.name != cfg.adapter and shared.exists() and not (work / "state").exists():
        import shutil

        shutil.copytree(shared, work / "state")  # same base commit: reuse the recorded baseline
    ev = Path(cfg.evidence_dir)
    st = work / "state"
    info = _load(st / "bootstrap.json")
    if not info or info.get("base_tag") != cfg.base_tag:
        console.rule("[bold]1. bootstrap")
        info = bootstrap.clone(adapter, work, cfg.base_tag)
        _save(st / "bootstrap.json", info)
    else:
        bootstrap.clone(adapter, work, cfg.base_tag)  # idempotent: makes sure the checkout is pristine
    console.print(f"base {cfg.base_tag} = {info['base_commit']} (upstream main {info['upstream_main'][:12]}, "
                  f"{info['upstream_commits_after_base']} commits later)")
    tags = bootstrap.build_images(adapter, info["base_commit"])
    base = _load(st / "baseline.json")
    if not base:
        console.rule("[bold]baseline: full suite x3 in Docker + coverage")
        base = bootstrap.baseline(adapter, tags)
        _save(st / "baseline.json", base)
    _save(ev / "baseline.json", {k: v for k, v in base.items() if k not in ("durations",)} | {"base_commit": info["base_commit"], "base_tag": cfg.base_tag})
    _save(ev / "bootstrap.json", info)
    repo = work / "repo"
    rmap = _load(st / "repomap.json")
    if not rmap:
        rmap = repomap.build(repo, adapter.package_dir, adapter.tests_dir)
        _save(st / "repomap.json", rmap)
    return Ctx(cfg=cfg, adapter=adapter, llm=llm, work=work, repo=repo, info=info, baseline=base, tags=tags,
               repomap=rmap, readiness={}, evidence=ev, tasks_dir=Path(cfg.tasks_dir))


def assess_readiness(ctx: Ctx, narrative: bool = True) -> dict:
    rd = run_dir(ctx.cfg)
    r = _load(rd / "readiness.json")
    if r:
        return r
    console.rule("[bold]2. readiness assessment")
    r = readiness.assess(ctx.repo, ctx.repomap, ctx.baseline, ctx.adapter.subsystems(), ctx.adapter.package_dir,
                         ctx.info["base_commit"], ctx.info["base_commit_date"], ctx.cfg.focus_areas)
    if narrative and ctx.llm is not None:
        r = readiness.add_narratives(r, ctx.llm)
    _save(rd / "readiness.json", r)
    _save(ctx.evidence / "readiness.json", r)
    return r


def readiness_table(r: dict) -> Table:
    t = Table(title="Codebase readiness (click)")
    for col in ("subsystem", "cov%", "tests", "API", "ext", "coupl", "churn", "score", "weight"):
        t.add_column(col)
    for k, v in sorted(r["subsystems"].items(), key=lambda kv: -kv[1]["readiness"]):
        s = v["scores"]
        t.add_row(k, str(v["coverage_pct"]), str(v["mapped_tests"]), f"{s['api']:.2f}", f"{s['extension']:.2f}",
                  f"{s['coupling']:.2f}", str(v["churn_12m_lines"]), f"{v['readiness']:.3f}", f"{v['ideation_weight']:.3f}")
    return t


def upstream_changes(ctx: Ctx) -> str:
    up = ctx.work / "upstream" / ctx.adapter.changelog_path()
    if not up.exists():
        return ""
    text = up.read_text()
    marker = f"## Version {ctx.cfg.base_tag}"
    return text.split(marker, 1)[0] if marker in text else text[:4000]


def run(cfg: FactoryConfig, replay: bool = False, interactive: bool = False, validate: bool = True,
        only: list[str] | None = None) -> dict:
    t0 = time.time()
    rd = run_dir(cfg)
    rd.mkdir(parents=True, exist_ok=True)
    console.rule(f"[bold]factory run: {cfg.name} seed={cfg.seed} profile={cfg.profile} replay={replay}")
    console.print(cfg.model_dump())
    cfg.dump(rd / "effective_config.yaml")
    llm = make_llm(cfg, replay)
    ctx = prepare(cfg, llm)
    ctx.readiness = assess_readiness(ctx)
    console.print(readiness_table(ctx.readiness))
    weights = {k: v["ideation_weight"] for k, v in ctx.readiness["subsystems"].items()}

    # 4. ideation
    cpath = rd / "candidates.json"
    if cpath.exists():
        cands = [Candidate.model_validate(c) for c in json.loads(cpath.read_text())]
    else:
        console.rule("[bold]4. ideation")
        cells = ideate.sample_cells(weights, cfg.change_kinds, cfg.num_candidates, cfg.seed)
        changelog = (ctx.repo / ctx.adapter.changelog_path()).read_text()
        cands = ideate.generate(llm, cells, ctx.adapter.subsystems(), ctx.repomap, changelog)
        _save(cpath, [c.model_dump() for c in cands])
    for i, c in enumerate(cands):
        console.print(f"  [{i}] {c.subsystem}/{c.change_kind}: {c.title}")

    # 5. filters
    fpath = rd / "filters.json"
    flt = _load(fpath)
    if not flt:
        console.rule("[bold]5. filters")
        flt = filters.run_filters(llm, cands, ctx.repo / ctx.adapter.package_dir,
                                  ctx.work / "upstream" / ctx.adapter.package_dir, upstream_changes(ctx),
                                  ctx.info["upstream_subjects"], weights, cfg.build_budget, cfg.similarity_threshold,
                                  probe_image=ctx.tags["base"])
        _save(fpath, flt)
    for e in flt["log"]:
        mark = "SELECTED" if e.get("selected") else ("rejected" if e["rejected"] else "spare")
        console.print(f"  [{e['index']}] {mark}: {e['title']} {('; '.join(e['reasons']))[:160]}")
    selected = flt["selected"]
    if interactive:
        selected, cands = review.interactive_review(cands, selected, flt, rd)

    # 6-9. build (several tasks concurrently; each has its own worktree and records)
    from concurrent.futures import ThreadPoolExecutor

    todo = [i for i in selected if not only or cands[i].slug in only]

    def one(i: int) -> dict:
        c = cands[i]
        console.rule(f"[bold]build: {c.slug}")
        try:
            rec = build_task(ctx, c, i)
        except UsageCapReached as e:
            console.print(f"[red]{e}; stopping (resume later with the same command)")
            return {"slug": c.slug, "status": "paused", "candidate": c.model_dump(), "events": []}
        except Exception as e:  # a crash in one task never stops the factory; it is recorded as a discard
            import traceback

            rec = {"slug": c.slug, "status": "discarded", "discard_reason": f"crash: {type(e).__name__}: {str(e)[:500]}",
                   "traceback": traceback.format_exc()[-3000:], "candidate": c.model_dump(), "events": []}
            _save(ctx.work / "build" / c.slug / "build.json", rec)
            console.print(f"[red]  {c.slug} crash: {e}")
        if rec["status"] == "packaged":
            gpath = rd / "gates" / f"{rec['task_id']}.json"
            g = _load(gpath)
            if validate and not g:
                console.print(f"  {c.slug}: gates G0-G3 via harbor (judges' exact commands)")
                g = validate_task(Path(rec["task_dir"]), ctx.evidence, repeats=cfg.gate_repeats)
                _save(gpath, g)
            rec["gates"] = g
            if g and not (g["G0"] and g["G1"] and g["G2"] and g["G3"]):
                rec["status"] = "failed_gates"
                _quarantine(Path(rec["task_dir"]), ctx.evidence)
        _save(rd / "builds" / f"{c.slug}.json", rec)
        return rec

    with ThreadPoolExecutor(max_workers=cfg.parallel) as pool:
        builds = list(pool.map(one, todo))
    shipped = sum(1 for b in builds if b["status"] == "packaged" and b.get("gates"))

    summary = {
        "config": cfg.name, "seed": cfg.seed, "profile": cfg.profile, "replay": replay,
        "candidates": len(cands), "selected": len(selected),
        "built": sum(1 for b in builds if b["status"] in ("packaged", "failed_gates")),
        "shipped": shipped, "discarded": [{"slug": b["slug"], "reason": b.get("discard_reason")} for b in builds if b["status"] == "discarded"],
        "failed_gates": [b["slug"] for b in builds if b["status"] == "failed_gates"],
        "model_calls_this_run": llm.calls_made, "seconds": round(time.time() - t0, 1),
    }
    _save(rd / "summary.json", summary)
    console.print(summary)
    return summary


def _quarantine(task_dir: Path, evidence: Path) -> None:
    """A task that fails a Harbor gate is moved out of tasks/ into evidence/failed_tasks/ (kept as evidence)."""
    import shutil

    dest = evidence / "failed_tasks" / task_dir.name
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(task_dir), str(dest))
