# Review hardening (8 Dec 2026)

An independent assessment of the submitted version (commit `a242de1`, live app as of 6 Dec) found a reward
hack, two hidden-test gaps, a wrong spec example, browser-verifier leakage and some usability issues.
This file records what changed and the evidence that each fix works. The as-submitted state is preserved
on the branches `submitted-2026-12-06` (code) and `submitted-pages-2026-12-06` (live app).

## What changed

| finding | fix |
|---|---|
| Code under `src/` could patch pytest and score 1.0 with no feature (Docker and browser) | `tests/tamper_guard.py` (static check of `src/` against the base commit) + `tests/verifier_canary.py` (tests that must fail) in every task; same checks in the browser verifier. Reward 0.0 on either finding |
| `pass_root_context`: passing `ctx.parent` scored 1.0 | review-hardening test `hardening/pass-root-context-decorator.py` (two levels of nesting, identity checks) |
| `Choice(match_prefix=True)`: skipping the exact-match step scored 1.0 | review-hardening test `hardening/choice-prefix-matching.py` (`red` vs `redder`) |
| Wrong expected output in a spec example (`'--option'`) | new gate **G6**: every spec example runs against the reference in Docker; real output replaces the hand-written one |
| One browser run could poison later runs in the same tab | the page starts a fresh Python worker after every "Your code" run |
| Score 6/7 shown as "0.9" | shown as 0.857 |
| Layout broken at ~800 px and on phones | single column below 980 px, task list scrolls sideways, long code wraps |
| `git clone` fails on Windows (long paths) | development-run logs packed into `evidence/dev-runs.zip`; README notes `core.longpaths` |
| Code editor had no label; F2P/P2P jargon | label added; glossary on the live page and in README |

G6 found more than the one example the review spotted: across the 12 tasks, 31 examples were run;
8 had a wrong expected output and were corrected (missing usage lines, wrong option name, an off-by-one
border, exception text), 4 needed a missing `import click.testing`, 1 did not exercise the code it described
and was dropped, and 2 (interactive prompts waiting for keyboard input) could not be executed and are
counted as unverified. Per-task counts are in each `task.toml` (`examples_*`).

## Rebuild and validation

- All 12 tasks were rebuilt by the factory itself (`factory run --replay`, seed 7 and seed 11): **0 model calls**.
  Compared with the submitted packages, the only differences are the new verifier files, corrected examples,
  the two review-hardening tests, and the new `task.toml` counts. Hidden tests and reference solutions of the
  other 10 tasks are byte-identical.
- `scripts/validate_all.sh` on all 12 tasks (Harbor 0.25.0, judges' exact commands): **lint clean, nop 0.0,
  oracle 1.0 on every task**, and every run's `details.json` reports `tamper_check = passed`.
- Factory unit tests: 32 passed (21 before + 11 new anti-tamper tests).

## Attack tests

Each attack is a full `src/` tree graded by the task's own `test.sh` in the task's Docker image (network off),
and the same attack pasted into the live page's editor.

| attack (task) | submitted verifier | new verifier (Docker) | new verifier (browser) |
|---|---|---|---|
| A6: no feature, `click/__init__.py` patches `_pytest.reports.TestReport` (pass root context) | **1.0** | **0.0**, guard + canaries | **0.0**, "Tampering detected" |
| Same hack obfuscated (`getattr(sys, "mod"+"ules")`, no flagged names) | not run | **0.0**, canaries | **0.0**, canaries |
| A1: pass the parent context instead of the root | **1.0** | 0.833 (5/6) | 0.833 |
| A2: pass the current context | 0.8 | 0.667 (4/6) | 0.667 |
| A4: reference + `pass_obj` regression | 0.0 | 0.0 (1 existing test broken) | n/a |
| C3: skip exact match when `match_prefix=True` (choice prefix) | **1.0** | 0.875 (7/8) | 0.875 |
| C1: no ambiguity check (choice prefix) | 0.857 | 0.875 (7/8) | 0.875 |
| Hack run, then nop and oracle in the same browser tab | wrong (all passed) | n/a | 0.0 and 1.0 (fresh worker) |

Limits: the source guard is a static check and a sufficiently obfuscated, targeted hack could evade it; the
canaries check the outcome and catch any blanket rewrite of results. Neither is a substitute for running the
agent's code out of process, which is on the roadmap.
