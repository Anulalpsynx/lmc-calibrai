"""Stage 4, ideation with variation control.

Seeded sampling of (subsystem, change-kind) grid cells, weighted by readiness and the config's focus
areas, then one model call per batch of cells to propose concrete candidates."""

from __future__ import annotations

import random
import re

from .models import Candidate, CandidateBatch
from .repomap import module_summary

CHANGE_KIND_TEXT = {
    "new_capability": "a new capability (new public function, class, parameter type or option that did not exist)",
    "opt_in_behaviour_change": "an opt-in change to existing behaviour (a new flag/parameter that changes how an existing feature behaves; default behaviour unchanged)",
    "new_rule_or_constraint": "a new rule or constraint that click enforces (validation across values or parameters, with exact error messages)",
    "new_interaction": "a new interaction between existing components (e.g. how groups pass data to subcommands, how defaults interact with envvars, how types interact with help)",
}

RULES = """Hard requirements for every candidate:
- It is a FEATURE or an opt-in behaviour change. NOT a bug fix, NOT a refactor, NOT docs or typing only.
- Default behaviour of existing code stays exactly the same (backward compatible); all existing tests keep passing.
- It must not already exist in click (check the API listing and changelog below) and must not be a known upstream addition.
- Implementable inside src/click/ in roughly 40-250 lines, without new dependencies.
- Checkable by deterministic offline pytest tests (click.testing.CliRunner, direct API calls); no TTY, network, credentials, sleeping or timing.
- Realism comes from genuine needs of people writing command-line tools with click. Do NOT add any industry or business story.
- No security vulnerabilities, malicious code, network access or real credentials.
- Use precise names: give every new public identifier in new_identifiers, and exact signatures in api_surface."""


def sample_cells(weights: dict[str, float], kinds: list[str], n: int, seed: int) -> list[tuple[str, str]]:
    rng = random.Random(seed)
    subs = [s for s, w in weights.items() if w > 0]
    cells = []
    used = set()
    for _ in range(n):
        for _try in range(20):
            s = rng.choices(subs, weights=[weights[x] for x in subs])[0]
            k = rng.choice(kinds)
            if (s, k) not in used or _try == 19:
                break
        used.add((s, k))
        cells.append((s, k))
    # make sure every focused subsystem appears at least once when n allows
    missing = [s for s in subs if s not in {c[0] for c in cells}]
    for i, s in enumerate(missing):
        if i < len(cells) and n >= len(subs):
            idx = len(cells) - 1 - i
            cells[idx] = (s, rng.choice(kinds))
    return cells


def slugify(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return "-".join(s.split("-")[:5])[:40] or "task"


def generate(llm, cells: list[tuple[str, str]], subsystems: dict, repomap: dict, changelog: str,
             batch_size: int = 4) -> list[Candidate]:
    out: list[Candidate] = []
    for b in range(0, len(cells), batch_size):
        batch = cells[b : b + batch_size]
        mods = sorted({m for s, _ in batch for m in subsystems[s]["modules"]})
        context = "\n\n".join(module_summary(repomap, m, max_chars=5000) for m in mods)
        wanted = "\n".join(
            f"{i + 1}. subsystem={s} ({subsystems[s]['description']}); change kind={k}: {CHANGE_KIND_TEXT[k]}"
            for i, (s, k) in enumerate(batch)
        )
        prompt = f"""You design realistic feature-development tasks for the Python CLI library click (version at our base commit).
Propose exactly {len(batch)} candidate features, one per grid cell below, in the same order. Each must be substantively
different in behaviour, rules or interactions from the others (not the same idea renamed).

Grid cells:
{wanted}

{RULES}

Public API of click: {", ".join(repomap["public_api"])}

Relevant modules (signatures):
{context}

Recent changelog of click (features that already exist; do not propose these):
{changelog[:6000]}
"""
        res = llm.complete([{"role": "user", "content": prompt}], CandidateBatch, "fast", f"ideate_{b // batch_size}")
        for (s, k), c in zip(batch, res.candidates):
            c.subsystem, c.change_kind = s, k
            c.slug = slugify(c.slug or c.title)
            c.touched_modules = [m.split("/")[-1] for m in c.touched_modules]
            out.append(c)
    # deterministic unique slugs
    seen = {}
    for c in out:
        if c.slug in seen:
            seen[c.slug] += 1
            c.slug = f"{c.slug}-{seen[c.slug]}"
        else:
            seen[c.slug] = 1
    return out
