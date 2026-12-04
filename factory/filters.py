"""Stage 5, automated filters. Every rejection is logged with its reason.

a. not a bug fix (model classifier with rationale)
b. not already present at base (identifier search in the base source)
c. not upstream (identifier search in upstream main + model judge over the upstream changelog/commits)
d. within security / network / credential scope, and testable offline
e. distinctness (pairwise similarity + "same task reworded?" judge) and greedy selection for grid coverage
"""

from __future__ import annotations

import json
import re
from itertools import combinations
from pathlib import Path

from .models import Candidate, ExistsCheck, Probe, SameJudge, ScreenBatch

STOP = set("a an the of to and or in on for with by is be are as it its at from that this when if not no into than then via each any".split())


def _tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z_][a-z0-9_]+", text.lower()) if w not in STOP and len(w) > 2}


def _jac(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else 0.0


def similarity(c1: Candidate, c2: Candidate) -> float:
    beh = _jac(_tokens(c1.behaviour_delta + " " + " ".join(c1.rules)), _tokens(c2.behaviour_delta + " " + " ".join(c2.rules)))
    api = _jac(_tokens(" ".join(c1.api_surface + c1.new_identifiers)), _tokens(" ".join(c2.api_surface + c2.new_identifiers)))
    mods = _jac(set(c1.touched_modules), set(c2.touched_modules))
    cell = 0.1 if (c1.subsystem, c1.change_kind) == (c2.subsystem, c2.change_kind) else 0.0
    return round(min(1.0, 0.5 * beh + 0.3 * api + 0.1 * mods + cell), 3)


def _ident_names(c: Candidate) -> list[str]:
    names = []
    for ident in c.new_identifiers:
        head = re.split(r"[(:=\s]", ident.strip().strip("`'\""))[0]
        name = head.split(".")[-1].strip()
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{3,}", name):
            names.append(name)
    return names


def signature_text(src_dir: Path, modules: list[str] | None = None) -> str:
    """Public signatures in a source tree (used to detect parameters that already exist)."""
    from .repomap import index_module

    sigs = []
    for p in sorted(src_dir.rglob("*.py")):
        if modules and p.name not in modules:
            continue
        m = index_module(p)
        sigs += [f["sig"] for f in m["functions"]]
        sigs += [meth["sig"] for c in m["classes"] for meth in c["methods"]]
    return "\n".join(sigs)


def identifier_hits(c: Candidate, src_dir: Path) -> list[str]:
    """New identifiers that already exist in the source tree: as a function/class/attribute
    definition anywhere, or as a parameter of an existing public signature."""
    files = sorted(src_dir.rglob("*.py"))
    text = "\n".join(p.read_text() for p in files)
    touched = "\n".join(p.read_text() for p in files if p.name in c.touched_modules)
    sigs = signature_text(src_dir, c.touched_modules)
    hits = []
    for n in _ident_names(c):
        if (
            re.search(rf"(def|class)\s+{re.escape(n)}\b", text)
            or re.search(rf"self\.{re.escape(n)}\s*=", touched)
            or re.search(rf"\b{re.escape(n)}\s*[:=]", sigs)
        ):
            hits.append(n)
    return hits


def screen(llm, cands: list[Candidate], upstream_changes: str, upstream_subjects: list[str]) -> ScreenBatch:
    listing = "\n\n".join(
        f"[{i}] {c.title} ({c.subsystem}/{c.change_kind})\nStory: {c.user_story}\nDelta: {c.behaviour_delta}\nAPI: {c.api_surface}"
        for i, c in enumerate(cands)
    )
    prompt = f"""Screen these candidate tasks for a click feature-development benchmark. For EACH candidate index give:
is_bug_fix (true if it mainly fixes incorrect existing behaviour rather than adding a feature/opt-in change),
in_scope (false if it creates or exploits vulnerabilities, is malicious, or needs network or real credentials),
upstream_overlap (true if click's upstream changes after our base commit, listed below, already add the same or an equivalent feature),
testable_offline, and a quality score 1-5 for realism and clarity. Give short rationales.

Candidates:
{listing}

Upstream changes after the base commit (unreleased changelog section):
{upstream_changes[:5000] or "(none)"}

Upstream commit subjects after the base commit:
{chr(10).join(upstream_subjects[:250]) or "(none)"}
"""
    return llm.complete([{"role": "user", "content": prompt}], ScreenBatch, "fast", "filter_screen")


def judge_same(llm, cands: list[Candidate], pairs: list[tuple[int, int]]) -> SameJudge:
    if not pairs:
        return SameJudge(pairs=[])
    listing = "\n\n".join(
        f"PAIR ({a},{b})\nA: {cands[a].title}: {cands[a].behaviour_delta} RULES {cands[a].rules}\n"
        f"B: {cands[b].title}: {cands[b].behaviour_delta} RULES {cands[b].rules}"
        for a, b in pairs
    )
    prompt = (
        "For each pair of task ideas, answer: is B essentially the same task as A, reworded or renamed "
        "(same behaviour, rules and interactions)? Different behaviour, rules or interactions means NOT the same.\n\n" + listing
    )
    return llm.complete([{"role": "user", "content": prompt}], SameJudge, "fast", "filter_same")


def run_probe(code: str, image: str | None) -> str:
    """Run a probe script in the base image (network off) and return its output."""
    if not image:
        return "(probe not run)"
    from .docker import run_container, tmpdir

    d = tmpdir("factory-probe-")
    (d / "probe.py").write_text(code)
    p = run_container(image, "cd /tmp && COLUMNS=80 TERM=dumb timeout 60 python /probe/probe.py 2>&1 | head -c 4000",
                      mounts=[(d, "/probe", "ro")], timeout=120)
    return p.out.strip() or p.err.strip()[-1000:]


def exists_check(llm, c: Candidate, base_src: Path, image: str | None = None) -> ExistsCheck:
    """b2: run a model-written probe of today's behaviour in the base image, then ask a judge (with the
    full source of the touched modules and the probe output) whether the behaviour already exists."""
    mods = [m for m in c.touched_modules if (base_src / m).exists()] or ["core.py"]
    mods += [m for m in ("globals.py", "utils.py") if m not in mods]
    src = "\n\n".join(f"===== {m} =====\n{(base_src / m).read_text()}" for m in mods)[:180000]
    probe = llm.complete([{"role": "user", "content": f"""Write a short Python script that uses ONLY click's existing public API
(click 8.5.1; nothing the proposal adds) to print the CURRENT behaviour most relevant to this proposal, so we can see
whether click already does it. Use click.testing.CliRunner for commands and print the output. No network, no TTY.
Exercise the user-visible behaviour the proposal describes WITHOUT using any new parameter or name (for example: if it
adds a flag to show something in help, print the help without the flag; if it adds a lookup rule, try the lookup).
Also give marker_if_already_supported: a substring the output would contain only if click already behaves that way.

Proposed feature: {c.title}
Behaviour change: {c.behaviour_delta}
Rules: {c.rules}"""}], Probe, "fast", f"filter_probe_{c.slug}")
    observed = run_probe(probe.code, image)
    marker = probe.marker_if_already_supported.strip()
    if marker and len(marker) >= 3 and marker in observed and "Traceback" not in observed:
        return ExistsCheck(already_supported=True, is_bug_fix=False,
                           evidence=f"probe output already contains {marker!r}: {observed[:300]}")
    prompt = f"""PROBE of click's current behaviour (code and its real output from click at the base commit):
```python
{probe.code}
```
Output:
```
{observed[:3000]}
```

Below is the source of click at our base commit. Decide whether the BEHAVIOUR of this proposed feature
already exists. Ignore names: a new parameter or function name does not make a feature new. Trace the code path a
user would hit today. Answer already_supported=true when:
- click already produces the described output/result by default or through an existing parameter, setting,
  context attribute or helper (for example, if the proposal adds a flag that makes something appear in help
  output, check whether it already appears without the flag; if the proposal makes a function use the current
  context's setting, check whether the helpers it calls already do that), or
- the proposal only renames, aliases or wraps an existing capability with no new behaviour.
Also answer is_bug_fix=true if the change mainly corrects existing behaviour. Quote the existing code as evidence.

Proposed feature: {c.title}
Behaviour change: {c.behaviour_delta}
Rules: {c.rules}
API: {c.api_surface}

{src}
"""
    return llm.complete([{"role": "user", "content": prompt}], ExistsCheck, "fast", f"filter_exists_{c.slug}")


def run_filters(llm, cands: list[Candidate], base_src: Path, upstream_src: Path, upstream_changes: str,
                upstream_subjects: list[str], weights: dict[str, float], budget: int, threshold: float,
                probe_image: str | None = None) -> dict:
    log = []
    alive = []
    scr = screen(llm, cands, upstream_changes, upstream_subjects)
    by_idx = {r.index: r for r in scr.results}
    for i, c in enumerate(cands):
        r = by_idx.get(i)
        reasons = []
        if r is None:
            reasons.append("screening: no verdict returned")
        else:
            if r.is_bug_fix:
                reasons.append(f"a: bug fix ({r.bug_fix_rationale})")
            if not r.in_scope:
                reasons.append(f"d: out of scope ({r.scope_rationale})")
            if not r.testable_offline:
                reasons.append("d: not testable offline")
            if r.upstream_overlap:
                reasons.append(f"c: upstream overlap ({r.upstream_evidence})")
        base_hits = identifier_hits(c, base_src)
        if base_hits:
            reasons.append(f"b: identifiers already exist at base: {base_hits}")
        up_hits = [h for h in identifier_hits(c, upstream_src) if h not in base_hits]
        if up_hits:
            reasons.append(f"c: identifiers added upstream after base: {up_hits}")
        entry = {"index": i, "slug": c.slug, "title": c.title, "cell": [c.subsystem, c.change_kind],
                 "quality": r.quality if r else None, "rejected": bool(reasons), "reasons": reasons}
        log.append(entry)
        if not reasons:
            alive.append(i)

    # e. distinctness + greedy selection maximising grid coverage
    sims = {(a, b): similarity(cands[a], cands[b]) for a, b in combinations(range(len(cands)), 2)}
    def score(i):
        return (by_idx[i].quality if i in by_idx else 1) * (0.5 + weights.get(cands[i].subsystem, 0.0))
    order = sorted(alive, key=lambda i: (-score(i), i))
    picked: list[int] = []
    checked: dict[int, ExistsCheck] = {}
    for pass_ in ("new_subsystem", "new_kind", "any"):
        for i in order:
            if i in picked or len(picked) >= budget:
                continue
            c = cands[i]
            if pass_ == "new_subsystem" and c.subsystem in {cands[j].subsystem for j in picked}:
                continue
            if pass_ == "new_kind" and (c.subsystem, c.change_kind) in {(cands[j].subsystem, cands[j].change_kind) for j in picked}:
                continue
            if any(sims[tuple(sorted((i, j)))] >= threshold for j in picked):
                continue
            if i not in checked:
                checked[i] = exists_check(llm, c, base_src, probe_image)
                ex = checked[i]
                if ex.already_supported or ex.is_bug_fix:
                    for e in log:
                        if e["index"] == i:
                            e["rejected"] = True
                            e["reasons"].append(("b: already supported at base" if ex.already_supported else "a: bug fix")
                                                + f" ({ex.evidence[:300]})")
                    continue
            elif checked[i].already_supported or checked[i].is_bug_fix:
                continue
            picked.append(i)
    # model judge on the closest selected pairs
    close = [tuple(sorted(p)) for p in combinations(picked, 2) if sims[tuple(sorted(p))] >= threshold / 2]
    same = judge_same(llm, cands, close)
    dropped = set()
    for p in same.pairs:
        if p.same_task_reworded and p.a in picked and p.b in picked and p.a not in dropped:
            dropped.add(p.b)
            for e in log:
                if e["index"] == p.b:
                    e["rejected"] = True
                    e["reasons"].append(f"e: same task as [{p.a}] reworded ({p.rationale})")
    picked = [i for i in picked if i not in dropped]
    for e in log:
        if not e["rejected"] and e["index"] not in picked:
            e["reasons"].append("e: not selected (too similar to a selected task, or budget reached)")
            e["selected"] = False
        e["selected"] = e["index"] in picked
    matrix = {f"{a},{b}": s for (a, b), s in sims.items()}
    return {"selected": picked, "log": log, "similarity": matrix, "screen": json.loads(scr.model_dump_json()),
            "exists_checks": {str(k): v.model_dump() for k, v in checked.items()}}
