"""`factory` command line. Every interactive question in `factory init` also has a flag, so runs
stay fully non-interactive and reproducible: `factory run --config configs/click.yaml`."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from .config import CHANGE_KINDS, SUBSYSTEMS, FactoryConfig

app = typer.Typer(add_completion=False, help="LMC CalibrAI TaskForge: verified coding tasks for training and testing AI agents (Innodata AI Hackathon, Track 1).")
console = Console()


def _cfg(config: Path, **over) -> FactoryConfig:
    return FactoryConfig.load(config, **over)


@app.command()
def init(
    output: Path = typer.Option(Path("configs/click.yaml"), help="config file to write"),
    name: Optional[str] = typer.Option(None),
    base_tag: Optional[str] = typer.Option(None),
    num_tasks: Optional[int] = typer.Option(None),
    num_candidates: Optional[int] = typer.Option(None),
    focus: Optional[str] = typer.Option(None, help="comma-separated subsystems"),
    kinds: Optional[str] = typer.Option(None, help="comma-separated change kinds"),
    profile: Optional[str] = typer.Option(None),
    seed: Optional[int] = typer.Option(None),
    usage_cap: Optional[int] = typer.Option(None),
    mutation_threshold: Optional[float] = typer.Option(None),
    show_readiness: bool = typer.Option(True, help="build the base image and show the readiness table first"),
    yes: bool = typer.Option(False, "--yes", "-y", help="accept defaults for anything not given as a flag"),
):
    """Interactive wizard that writes a validated config file."""
    d = FactoryConfig()

    def ask(flag, label, default, cast=str):
        if flag is not None:
            return flag
        if yes:
            return default
        return cast(typer.prompt(label, default=str(default)))

    console.rule("[bold]factory init")
    nm = ask(name, "config name", d.name)
    tag = ask(base_tag, "click base tag (newest stable release)", d.base_tag)
    if show_readiness:
        from .pipeline import assess_readiness, prepare, readiness_table

        tmp = FactoryConfig(name=nm, base_tag=tag)
        ctx = prepare(tmp, None)
        r = assess_readiness(ctx, narrative=False)
        console.print(readiness_table(r))
    console.print(f"subsystems: {', '.join(SUBSYSTEMS)}")
    fa = ask(focus, "focus areas (comma-separated, or 'all')", "all")
    fa_list = list(SUBSYSTEMS) if fa in ("all", "") else [s.strip() for s in fa.split(",")]
    console.print(f"change kinds: {', '.join(CHANGE_KINDS)}")
    ck = ask(kinds, "change kinds (comma-separated, or 'all')", "all")
    ck_list = list(CHANGE_KINDS) if ck in ("all", "") else [s.strip() for s in ck.split(",")]
    cfg = FactoryConfig(
        name=nm,
        base_tag=tag,
        num_tasks=int(ask(num_tasks, "tasks to ship (>=5)", d.num_tasks, int)),
        num_candidates=int(ask(num_candidates, "candidates to sample", d.num_candidates, int)),
        focus_areas=fa_list,
        change_kinds=ck_list,
        profile=ask(profile, "model profile (profiles/free.yaml, profiles/claude.yaml, profiles/local.yaml)", d.profile),
        seed=int(ask(seed, "seed", d.seed, int)),
        usage_cap_calls=int(ask(usage_cap, "usage cap (model calls per run)", d.usage_cap_calls, int)),
        mutation_threshold=float(ask(mutation_threshold, "mutation score threshold", d.mutation_threshold, float)),
    )
    cfg.dump(output)
    console.print(f"[green]wrote {output}")


@app.command()
def run(
    config: Path = typer.Option(Path("configs/click.yaml")),
    replay: bool = typer.Option(False, help="use only cached model answers (no keys, no model calls)"),
    interactive: bool = typer.Option(False, help="review candidates before building"),
    seed: Optional[int] = typer.Option(None),
    profile: Optional[str] = typer.Option(None),
    tasks_dir: Optional[str] = typer.Option(None),
    no_validate: bool = typer.Option(False, help="skip the Harbor gates"),
    only: Optional[str] = typer.Option(None, help="comma-separated slugs to (re)build"),
    name: Optional[str] = typer.Option(None, help="run name (separate work dir and evidence/runs/<name>-seed<seed>)"),
):
    """Generate, validate and package tasks end to end."""
    from .pipeline import run as run_pipeline

    cfg = _cfg(config, seed=seed, profile=profile, tasks_dir=tasks_dir, name=name)
    run_pipeline(cfg, replay=replay, interactive=interactive or cfg.interactive, validate=not no_validate,
                 only=only.split(",") if only else None)


@app.command()
def readiness(config: Path = typer.Option(Path("configs/click.yaml"))):
    """Bootstrap the repo and print the readiness table."""
    from .pipeline import assess_readiness, make_llm, prepare, readiness_table

    cfg = _cfg(config)
    ctx = prepare(cfg, make_llm(cfg, False))
    console.print(readiness_table(assess_readiness(ctx)))


@app.command()
def validate(
    tasks: Path = typer.Argument(Path("tasks")),
    repeats: int = typer.Option(1, help="repeat nop/oracle runs (3 = flake check G3)"),
    out: Path = typer.Option(Path("evidence/validate"), help="where Harbor job outputs go"),
):
    """Re-run the judges' exact nop/oracle matrix (and lint) on every task folder."""
    from .validate import validate_task

    dirs = sorted(p for p in tasks.iterdir() if (p / "task.toml").exists()) if not (tasks / "task.toml").exists() else [tasks]
    results = []
    for d in dirs:
        console.rule(d.name)
        r = validate_task(d, out, repeats=repeats, stop_on_fail=False)
        results.append({k: r.get(k) for k in ("task", "G0", "G1", "G2", "G3", "nop_rewards", "oracle_rewards", "lint")})
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(results, indent=1))
    ok = all(r["G0"] and r["G1"] and r["G2"] for r in results)
    for r in results:
        console.print(f"{r['task']}: lint={'ok' if r['G0'] else 'FAIL'} nop={r['nop_rewards']} oracle={r['oracle_rewards']}")
    console.print("[green]ALL TASKS VALID" if ok else "[red]SOME TASKS FAILED")
    raise typer.Exit(0 if ok else 1)


@app.command()
def report(config: Path = typer.Option(Path("configs/click.yaml")),
           seed: int = typer.Option(None, help="report on another seed's run (writes report-seed<N>.md)")):
    """Write evidence/report.md and evidence/report.html from the run records."""
    from .report import write_report

    cfg = _cfg(config)
    if seed is not None:
        cfg = cfg.model_copy(update={"seed": seed})
    md, html = write_report(cfg)
    console.print(f"wrote {md} and {html}")


if __name__ == "__main__":
    app()
