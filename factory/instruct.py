"""Stage 6, instruction writer: candidate -> structured Spec -> instruction.md.

The instruction is the only file the evaluated agent sees. It states the exact public API, error
behaviour, worked examples, acceptance criteria, backward compatibility and constraints, and gives no
hints about the hidden tests or the reference implementation."""

from __future__ import annotations

import re

from .models import Candidate, Spec
from .repomap import module_summary


def write_spec(llm, cand: Candidate, repomap: dict, sources: dict[str, str]) -> Spec:
    mods = "\n\n".join(module_summary(repomap, m, max_chars=6000) for m in cand.touched_modules if m in repomap["modules"])
    excerpt = "\n\n".join(f"### {p}\n{t[:30000]}" for p, t in sources.items())
    prompt = f"""Write a precise requirement specification for a feature to be added to the Python CLI library click.
An AI coding agent will implement it from this specification alone, and hidden tests will check it, so every
behaviour that matters must be stated exactly: names, signatures, defaults, return values, error types and the
exact error message text. Use click's existing conventions (e.g. click.BadParameter / click.UsageError for user errors,
which CliRunner shows as "Error: <message>" with exit code 2).

Feature idea:
Title: {cand.title}
User story: {cand.user_story}
Behaviour change: {cand.behaviour_delta}
Rules: {cand.rules}
Interactions with existing features: {cand.interactions}
Proposed API: {cand.api_surface}

Rules for the specification:
- Keep default behaviour unchanged: the feature is new or opt-in.
- 5 to 9 acceptance criteria (AC1..ACn), each independently testable offline with pytest (click.testing.CliRunner or
  direct calls). No TTY, network, timing, randomness or environment-specific output.
- 2 to 4 worked examples with complete code and exact expected output.
- In public_api, for an existing callable that gains a parameter, show only the new or changed parameters, e.g.
  `click.Option(..., new_param: int | None = None)`; give complete signatures only for new callables.
- required_behaviour items are plain sentences without leading numbers.
- Do not describe how to implement it internally and do not mention tests.
- No industry or business story; the context is about people writing command-line tools.

Relevant click signatures:
{mods}

Relevant click source (base commit):
{excerpt[:60000]}
"""
    return llm.complete([{"role": "user", "content": prompt}], Spec, "fast", f"instruct_{cand.slug}")


def _strip_num(s: str) -> str:
    return re.sub(r"^\s*(\d+[.)]\s*)+", "", s.strip())


def render(spec: Spec, base_commit: str, source_dir: str = "src/click") -> str:
    out = [f"# {spec.title}", "", "## Context", "", spec.context.strip(), "", "## Required behaviour", ""]
    out += [f"{i}. {_strip_num(b)}" for i, b in enumerate(spec.required_behaviour, 1)]
    out += ["", "## Public API", ""]
    for a in spec.public_api:
        out += [f"- `{a.signature.strip()}`", f"  {a.description.strip()}"]
    if spec.error_handling:
        out += ["", "## Errors", ""]
        out += [f"- {e.strip()}" for e in spec.error_handling]
    out += ["", "## Examples", ""]
    for ex in spec.examples:
        out += [f"### {ex.title.strip()}", "", "```python", ex.code.strip("\n"), "```", "", "Expected:", "", "```", ex.expected.strip("\n"), "```", ""]
    out += ["## Acceptance criteria", ""]
    for i, ac in enumerate(spec.acceptance_criteria, 1):
        text = ac.strip()
        if not text.upper().startswith("AC"):
            text = f"AC{i}: {text}"
        out.append(f"- {text}")
    out += [
        "",
        "## Backward compatibility",
        "",
        spec.backward_compatibility.strip(),
        "All of click's existing tests must keep passing, and behaviour that this document does not mention must not change.",
        "",
        "## Constraints",
        "",
        f"- The repository is click at commit `{base_commit}`, checked out in `/app`.",
        f"- Make all changes inside `{source_dir}/`. Changes anywhere else (including tests) are discarded before grading.",
        "- Do not add third-party dependencies.",
        "- Anything the Public API section names as `click.<name>` must be importable from the top-level `click` package.",
        "",
        "## Out of scope",
        "",
    ]
    out += [f"- {o.strip()}" for o in spec.out_of_scope] or ["- Anything not described above."]
    return "\n".join(out).rstrip() + "\n"
