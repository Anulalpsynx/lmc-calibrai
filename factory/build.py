"""Per-task build: instruction -> reference implementation -> hidden tests -> F2P/P2P classification
-> repair loop -> G5 alignment -> G4 mutation testing -> package. Every decision is recorded in the
task's build record; a discarded task keeps its record as evidence."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

from rich.console import Console

from . import align, examples, hardening, implement, instruct, mutate, package, testgen
from .models import Arbitration, Candidate
from .repomap import api_summary
from .sandbox import failure_output, make_worktree, reset_worktree, run_verifier, src_diff

console = Console()


@dataclass
class Ctx:
    cfg: object
    adapter: object
    llm: object
    work: Path
    repo: Path
    info: dict
    baseline: dict
    tags: dict
    repomap: dict
    readiness: dict
    evidence: Path
    tasks_dir: Path
    usage_start: int = 0
    extra: dict = field(default_factory=dict)


def _sources(ctx: Ctx, wt: Path, cand: Candidate) -> dict[str, str]:
    pkg = ctx.adapter.package_dir
    mods = [m for m in cand.touched_modules if (wt / pkg / m).exists()]
    if "core.py" in mods and "decorators.py" not in mods:
        mods.append("decorators.py")
    if "__init__.py" not in mods:
        mods.append("__init__.py")
    # include new files the model created
    for p in sorted((wt / pkg).glob("*.py")):
        if p.name not in mods and not (ctx.repo / pkg / p.name).exists():
            mods.append(p.name)
    return {f"{pkg}/{m}": (wt / pkg / m).read_text() for m in mods}


def _classify(ctx: Ctx, wt: Path, feature: dict[str, str], feature_rel: str) -> dict:
    image = ctx.tags["base"]
    r_base = run_verifier(ctx.adapter, image, None, feature, [], [])
    r_patch = run_verifier(ctx.adapter, image, wt / ctx.adapter.source_dir, feature, [], [])
    ids = sorted(k for k in r_patch["results"] if k.startswith(feature_rel + "::"))
    collect_err = [k for k in r_patch["results"] if k.startswith("__collect_error__") and feature_rel in k]
    passed_patch = {k for k, v in r_patch["results"].items() if v == "passed"}
    passed_base = {k for k, v in r_base["results"].items() if v == "passed"}
    fail_on_patch = [t for t in ids if t not in passed_patch]
    f2p = [t for t in ids if t in passed_patch and t not in passed_base]
    feature_p2p = [t for t in ids if t in passed_patch and t in passed_base]
    regressions = [t for t in ctx.baseline["passing"] if t not in passed_patch]
    return {
        "feature_ids": ids,
        "collect_errors": collect_err,
        "fail_on_patch": fail_on_patch,
        "f2p": f2p,
        "feature_p2p": feature_p2p,
        "regressions": regressions,
        "patch_log_tail": r_patch["log"][-3000:],
    }


def _funcs(ids: list[str]) -> set[str]:
    return {t.split("::")[-1].split("[")[0] for t in ids}


def build_task(ctx: Ctx, cand: Candidate, idx: int) -> dict:
    cfg, ad = ctx.cfg, ctx.adapter
    bdir = ctx.work / "build" / cand.slug
    bdir.mkdir(parents=True, exist_ok=True)
    rec_path = bdir / "build.json"
    if rec_path.exists():
        rec = json.loads(rec_path.read_text())
        if rec.get("status") == "packaged" or (rec.get("status") == "discarded" and not str(rec.get("discard_reason", "")).startswith("crash")):
            console.print(f"  [{cand.slug}] already {rec['status']} (resume)")
            return rec
    t0 = time.time()
    calls0 = ctx.llm.calls_made
    rec = {"slug": cand.slug, "candidate": cand.model_dump(), "status": "building", "events": [], "manual_fixes": 0}

    def event(stage, **kw):
        rec["events"].append({"stage": stage, **kw})
        console.print(f"  [{cand.slug}] {stage}: " + ", ".join(f"{k}={str(v)[:80]}" for k, v in kw.items()))
        rec_path.write_text(json.dumps(rec, indent=1))

    def discard(reason):
        rec["status"] = "discarded"
        rec["discard_reason"] = reason
        rec["seconds"] = round(time.time() - t0, 1)
        rec["model_calls"] = ctx.llm.calls_made - calls0
        event("discarded", reason=reason)
        return rec

    base_commit = ctx.info["base_commit"]
    wt = make_worktree(ctx.repo, ctx.work / "wt" / cand.slug, base_commit)
    reset_worktree(wt, base_commit)

    # 6. instruction
    spec = instruct.write_spec(ctx.llm, cand, ctx.repomap, _sources(ctx, wt, cand))
    instruction = instruct.render(spec, base_commit, ad.package_dir)
    (bdir / "instruction.md").write_text(instruction)
    (bdir / "spec.json").write_text(spec.model_dump_json(indent=1))
    event("instruction", criteria=len(spec.acceptance_criteria), examples=len(spec.examples))

    # 7. reference implementation (edit loop, checked against click's full suite in Docker)
    def check():
        r = run_verifier(ad, ctx.tags["base"], wt / ad.source_dir, {}, [], ctx.baseline["passing"])
        bad = r["details"].get("p2p_not_passed", [])
        if r["details"].get("p2p_not_passed_count", 1) == 0:
            return True, ""
        if not r["results"]:
            return False, "The test run crashed (likely a syntax or import error):\n" + r["log"][-4000:]
        out = failure_output(ad, ctx.tags["base"], wt / ad.source_dir, {}, bad[:10])
        return False, f"{r['details'].get('p2p_not_passed_count')} existing click tests now fail (backward compatibility broken). First failures:\n{out}"

    impl = implement.implement(ctx.llm, instruction, wt, lambda: _sources(ctx, wt, cand), check, ad.package_dir,
                               cand.slug, cfg.impl_iterations)
    event("implement", ok=impl["ok"], iterations=impl["iterations"])
    rec["implement"] = impl
    if not impl["ok"]:
        return discard("reference implementation did not pass click's existing suite within the iteration limit")

    # 8. hidden tests in a separate context (instruction + base API only)
    feature_rel = ad.feature_test_relpath(cand.slug)
    api_ctx = api_summary(ctx.repomap, [m for m in cand.touched_modules if m in ctx.repomap["modules"]])
    tf = testgen.generate(ctx.llm, instruction, api_ctx, cfg.min_f2p + 2, cand.slug)
    code = tf.code
    try:
        names = testgen.test_functions(code)
    except SyntaxError as e:
        return discard(f"test writer produced invalid Python: {e}")
    rec["criteria_map_writer"] = tf.criteria_map
    event("testgen", tests=len(names))

    # classification + repair loop
    cls = _classify(ctx, wt, {feature_rel: code}, feature_rel)
    for rnd in range(cfg.repair_rounds + 1):
        event("classify", round=rnd, f2p=len(cls["f2p"]), fail_on_patch=len(cls["fail_on_patch"]),
              regressions=len(cls["regressions"]), already_passing=len(cls["feature_p2p"]))
        need_more = len(cls["f2p"]) < cfg.min_f2p
        if not cls["fail_on_patch"] and not cls["regressions"] and not cls["collect_errors"] and not need_more:
            break
        if rnd == cfg.repair_rounds:
            break
        fails = cls["fail_on_patch"] + cls["regressions"][:5]
        fout = failure_output(ad, ctx.tags["base"], wt / ad.source_dir, {feature_rel: code}, fails) if fails else ""
        if cls["collect_errors"] or (cls["feature_ids"] == [] and names):
            tf = testgen.generate(ctx.llm, instruction, api_ctx, cfg.min_f2p + 2, cand.slug,
                                  extra=f"\nThe previous test module failed to import/collect:\n{cls['patch_log_tail'][-2500:]}\nWrite a corrected module.",
                                  round_=rnd + 1)
            code = tf.code
            event("repair_tests_collect", round=rnd)
        else:
            impl_fault, test_fault = [], []
            if cls["fail_on_patch"]:
                failing_funcs = _funcs(cls["fail_on_patch"])
                arb = ctx.llm.complete([{"role": "user", "content": _arb_prompt(instruction, code, failing_funcs, fout)}],
                                       Arbitration, "strong", f"arbitrate_{cand.slug}_{rnd}")
                for v in arb.verdicts:
                    (impl_fault if v.fault == "implementation" else test_fault).append(v.test)
                event("arbitrate", round=rnd, implementation=impl_fault, test=test_fault)
            if cls["regressions"] or impl_fault:
                fb = ("These tests fail against your implementation; the tests follow the specification:\n" + fout)
                r = implement.implement(ctx.llm, instruction, wt, lambda: _sources(ctx, wt, cand), check, ad.package_dir,
                                        cand.slug, 2, feedback=fb, stage_prefix=f"repair{rnd}")
                event("repair_implementation", round=rnd, ok=r["ok"])
            if test_fault:
                code = testgen.drop_functions(code, set(test_fault))
                event("drop_unfair_failing_tests", round=rnd, dropped=sorted(test_fault))
            if need_more:
                more = testgen.generate(
                    ctx.llm, instruction, api_ctx, cfg.min_f2p, cand.slug,
                    extra=("\nThese tests already PASS on click without the feature, so they do not test it: "
                           f"{sorted(_funcs(cls['feature_p2p']))}. Write additional tests that exercise the NEW behaviour."),
                    round_=rnd + 1,
                )
                code = testgen.merge_tests(code, more.code)
                event("more_tests", round=rnd)
        names = testgen.test_functions(code)
        cls = _classify(ctx, wt, {feature_rel: code}, feature_rel)

    if cls["regressions"]:
        return discard(f"reference implementation breaks {len(cls['regressions'])} existing tests")
    if cls["fail_on_patch"]:
        code = testgen.drop_functions(code, _funcs(cls["fail_on_patch"]))
        event("drop_tests_failing_reference", dropped=sorted(_funcs(cls["fail_on_patch"])))
        cls = _classify(ctx, wt, {feature_rel: code}, feature_rel)

    # G5 alignment: static API check + model judge; unfair tests are dropped
    base_api = set(ctx.repomap["public_api"]) | {"testing", "types", "core", "exceptions", "formatting", "termui", "shell_completion", "decorators", "utils", "parser"}
    unknown = align.static_check(code, base_api, instruction, set())
    al = align.judge(ctx.llm, instruction, code, cand.slug)
    unfair = set(al.unfair_tests) & set(testgen.test_functions(code))
    acs = align.criteria_ids(instruction)
    uncovered = [a for a in acs if not al.criteria_coverage.get(a)]
    if uncovered:
        # one targeted round: tests for the uncovered criteria, then keep only those that pass on the reference
        more = testgen.generate(
            ctx.llm, instruction, api_ctx, len(uncovered), cand.slug,
            extra=(f"\nThe current tests do not check these acceptance criteria: {uncovered}. Write tests for exactly "
                   "those criteria (use new function names).\n\nCurrent tests (do not repeat them):\n" + code[:12000]),
            round_=5,
        )
        new_code = testgen.merge_tests(code, more.code)
        cls2 = _classify(ctx, wt, {feature_rel: new_code}, feature_rel)
        if not cls2["regressions"] and not cls2["collect_errors"]:
            code = testgen.drop_functions(new_code, _funcs(cls2["fail_on_patch"]))
            al = align.judge(ctx.llm, instruction, code, cand.slug, round_=5)
            unfair |= set(al.unfair_tests) & set(testgen.test_functions(code))
            unknown = align.static_check(code, base_api, instruction, set())
            uncovered = [a for a in acs if not al.criteria_coverage.get(a)]
        event("G5_extra_tests", uncovered_after=uncovered)
    present = set(testgen.test_functions(code)) - unfair
    uncovered = [a for a in acs if not (set(al.criteria_coverage.get(a) or []) & present)]
    rec["G5"] = {"unknown_api_names": unknown, "unfair_dropped": sorted(unfair), "criteria": acs,
                 "uncovered_criteria": uncovered, "coverage": al.criteria_coverage, "rationale": al.rationale}
    if unfair:
        code = testgen.drop_functions(code, unfair)
    cls = _classify(ctx, wt, {feature_rel: code}, feature_rel)
    rec["G5"]["passed"] = not unknown and not uncovered
    event("G5_alignment", unfair=len(unfair), uncovered=uncovered, unknown_names=unknown)
    if acs and len(uncovered) / len(acs) > cfg.max_uncovered_ratio:
        return discard(f"G5: {len(uncovered)} of {len(acs)} acceptance criteria have no passing test ({uncovered})")
    if unknown:
        return discard(f"G5: tests use names that are neither click API nor in the instruction: {unknown}")

    if len(cls["f2p"]) < cfg.min_f2p or cls["fail_on_patch"] or cls["regressions"]:
        return discard(f"too few fail-to-pass tests after repair ({len(cls['f2p'])} < {cfg.min_f2p})")

    patch = src_diff(wt, ad.source_dir)
    (bdir / "solution.patch").write_text(patch)

    # review hardening: extra hidden tests from an independent review (hardening/<slug>.py), kept only if
    # they fail on the base commit and pass on the reference
    extra = hardening.load(cand.slug)
    if extra:
        hard_code = hardening.merge(code, extra)
        cls_h = _classify(ctx, wt, {feature_rel: hard_code}, feature_rel)
        added = sorted(set(cls_h["f2p"]) - set(cls["f2p"]))
        if added and not (cls_h["fail_on_patch"] or cls_h["regressions"] or cls_h["collect_errors"]):
            code, cls = hard_code, cls_h
        else:
            added = []
        rec["review_hardening"] = {"tests_added": added}
        event("review_hardening", tests_added=len(added))

    # Backward compatibility: tests that pin click's current default behaviour on the code the feature touches.
    # Kept only if they pass on the base commit AND on the reference, so they join pass_to_pass: an
    # implementation that changes default behaviour then scores 0.0. Mutants that change defaults are killed too.
    if cfg.backcompat_tests:
        bc = testgen.generate_backcompat(ctx.llm, instruction, api_ctx, cand.new_identifiers, code, cand.slug)
        bc_code = testgen.merge_tests(code, bc.code) if bc.code else code
        cls_bc = _classify(ctx, wt, {feature_rel: bc_code}, feature_rel)
        new_names = set(testgen.test_functions(bc_code)) - set(testgen.test_functions(code))
        keep = {f for f in new_names if f in _funcs(cls_bc["feature_p2p"])}
        if keep and not (cls_bc["regressions"] or cls_bc["collect_errors"]):
            code = testgen.drop_functions(bc_code, new_names - keep)
            cls = _classify(ctx, wt, {feature_rel: code}, feature_rel)
        else:
            keep = set()
        rec["backcompat"] = {"generated": len(new_names), "kept": sorted(keep)}
        event("backcompat_tests", generated=len(new_names), kept=len(keep))

    # G4 mutation testing (fast path: same test.sh in the base image), up to N test-writer rounds
    mutants = mutate.generate(wt, patch, cfg.max_mutants, cfg.seed + idx)
    mres = []
    mut_rounds = []
    for mr in range(cfg.mutation_rounds + 1):
        p2p = sorted(set(ctx.baseline["passing"]) | set(cls["feature_p2p"]))
        mres = mutate.run_mutants(ad, ctx.tags["base"], wt, mutants, {feature_rel: code}, cls["f2p"], p2p, bdir / "mutants")
        killed = sum(m["killed"] for m in mres)
        score = killed / len(mres) if mres else 1.0
        mut_rounds.append({"round": mr, "mutants": len(mres), "killed": killed, "score": round(score, 3)})
        event("G4_mutation", round=mr, mutants=len(mres), killed=killed, score=round(score, 3))
        if score >= cfg.mutation_threshold or mr == cfg.mutation_rounds:
            break
        survivors = "\n".join(mutate.mutant_context(wt, m) for m in mres if not m["killed"])[:6000]
        more = testgen.generate(
            ctx.llm, instruction, api_ctx, 2, cand.slug,
            extra=("\nMutation testing found that the current tests do not detect these deliberately broken variants "
                   "of a correct implementation. Add tests ONLY for behaviour the specification states, that would catch them:\n"
                   + survivors + "\n\nCurrent tests (do not repeat them):\n" + code[:12000]),
            round_=10 + mr,
        )
        new_code = testgen.merge_tests(code, more.code)
        cls2 = _classify(ctx, wt, {feature_rel: new_code}, feature_rel)
        if cls2["regressions"] or cls2["collect_errors"]:
            event("mutation_tests_rejected", round=mr, reason="new tests broke collection or regressions")
            continue
        # drop new tests that fail on the reference, then judge fairness of what is left
        new_code = testgen.drop_functions(new_code, _funcs(cls2["fail_on_patch"]))
        al2 = align.judge(ctx.llm, instruction, new_code, cand.slug, round_=10 + mr)
        unfair2 = (set(al2.unfair_tests) & set(testgen.test_functions(new_code))) - set(testgen.test_functions(code))
        new_code = testgen.drop_functions(new_code, unfair2)
        code = new_code
        cls = _classify(ctx, wt, {feature_rel: code}, feature_rel)
        rec["G5"]["unfair_dropped"] = sorted(set(rec["G5"]["unfair_dropped"]) | unfair2)
    rec["G4"] = {"rounds": mut_rounds, "mutants": mres, "threshold": cfg.mutation_threshold,
                 "score": mut_rounds[-1]["score"] if mut_rounds else None,
                 "passed": bool(mut_rounds) and mut_rounds[-1]["score"] >= cfg.mutation_threshold}

    if len(cls["f2p"]) < cfg.min_f2p or cls["fail_on_patch"] or cls["regressions"]:
        return discard("final classification failed after mutation rounds")
    if cfg.mutation_blocking and not rec["G4"]["passed"]:
        return discard(f"G4: mutation score {rec['G4']['score']} below {cfg.mutation_threshold} after "
                       f"{len(mut_rounds) - 1} test-repair rounds")

    # G6: run every specification example against the reference; correct wrong expected outputs
    g6 = examples.check(ctx.tags["base"], wt / ad.source_dir, f"{ad.workdir}/{ad.source_dir}", ad.workdir, spec)
    rec["G6"] = {"summary": g6["summary"], "examples": g6["examples"]}
    event("G6_examples", **g6["summary"])
    instruction = instruct.render(g6["spec"], base_commit, ad.package_dir)

    # 9. package
    tid = package.task_id(ad, cand.slug, base_commit)
    p2p = sorted(set(ctx.baseline["passing"]) | set(cls["feature_p2p"]))
    rw = ctx.readiness["subsystems"].get(cand.subsystem, {})
    models = _models_by_stage(ctx, cand.slug)
    meta = {
        "base_commit": base_commit,
        "base_tag": ctx.info["base_tag"],
        "repo_url": ad.repo_url,
        "license": ad.license,
        "task_family": cand.subsystem,
        "subsystem": cand.subsystem,
        "change_kind": cand.change_kind,
        "variation_cell": f"{cand.subsystem}/{cand.change_kind}",
        "difficulty": cand.difficulty,
        "readiness_score": rw.get("readiness", 0.0),
        "readiness_weight": rw.get("ideation_weight", 0.0),
        "generator": "lmc-calibrai",
        "generator_version": __import__("factory").__version__,
        "seed": cfg.seed,
        "profile": ctx.llm.profile.name,
        "fail_to_pass_count": len(cls["f2p"]),
        "pass_to_pass_count": len(p2p),
        "mutation_score": rec["G4"]["score"],
        "acceptance_criteria": len(acs),
        "touched_modules": cand.touched_modules,
        "models_by_stage": models,
        "manual_fixes": 0,
        "examples_checked": g6["summary"]["checked"],
        "examples_corrected": g6["summary"]["corrected"],
        "examples_dropped": g6["summary"]["dropped"],
        "examples_unverified": g6["summary"]["unverified"],
    }
    if rec.get("review_hardening", {}).get("tests_added"):
        meta["review_hardening_tests"] = len(rec["review_hardening"]["tests_added"])
    if "backcompat" in rec:
        meta["backcompat_tests"] = len(rec["backcompat"]["kept"])
    meta["mutation_repair_rounds"] = len(mut_rounds) - 1
    desc = cand.user_story.strip()
    tdir = package.write_task(ctx.tasks_dir, ad, tid, base_commit, instruction, patch, feature_rel, code,
                              cls["f2p"], p2p, meta, ctx.cfg.authors, desc)
    rec.update({
        "status": "packaged", "task_id": tid, "task_dir": str(tdir), "f2p": cls["f2p"], "feature_p2p": cls["feature_p2p"],
        "p2p_count": len(p2p), "seconds": round(time.time() - t0, 1), "model_calls": ctx.llm.calls_made - calls0,
        "models_by_stage": models,
    })
    event("packaged", task_id=tid, f2p=len(cls["f2p"]), mutation=rec["G4"]["score"])
    return rec


def _arb_prompt(instruction: str, code: str, failing: set[str], output: str) -> str:
    return f"""A reference implementation and hidden tests were written independently from the same specification.
These tests fail against the reference implementation: {sorted(failing)}.
For each failing test decide who is wrong: "implementation" (it deviates from the specification), "test" (the test
checks something the specification does not say, or contradicts it), or "unclear".

SPECIFICATION:
{instruction}

TEST MODULE:
```python
{code[:15000]}
```

FAILURE OUTPUT:
{output[:7000]}
"""


def _models_by_stage(ctx: Ctx, slug: str) -> dict:
    """Which model actually answered each stage of this task (from the cache records)."""
    out = {}
    log = ctx.llm.usage_log
    if log.exists():
        for line in log.read_text().splitlines():
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            st = r.get("stage", "")
            if slug in st and r.get("status") == "ok" and r.get("model"):
                key = st.replace(f"_{slug}", "").rstrip("_0123456789") or st
                out[key] = r["model"]
    return out
