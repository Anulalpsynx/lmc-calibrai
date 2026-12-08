# LMC CalibrAI

**Verified coding tasks for training and testing AI agents.**

**Demo video:** [watch online](https://anulalpsynx.github.io/lmc-calibrai/) or [media/lmc_calibrai_demo.mp4](media/lmc_calibrai_demo.mp4) (about 3 minutes) ·
**Solution deck:** [media/LMC_Track1_LMC_CalibrAI.pdf](media/LMC_Track1_LMC_CalibrAI.pdf) ·
**Team:** LMC Team (Muhsin Villan, Anulal M G, Dhanya Soman)

**LMC CalibrAI** is an automated **coding task factory** for the Innodata AI Hackathon
(Track 1). It reads a real code repository at a pinned commit, here
[pallets/click](https://github.com/pallets/click) (a Python command-line library; "click" is the library's
name, not UI clicks), and produces realistic, validated **feature-development** tasks as
[Harbor 0.25](https://harborframework.com) task packages. Each task is a feature request, a reference
solution and hidden tests, sealed in Docker: an AI agent scores 0 if it changes nothing and 1 if it builds
the feature correctly without breaking anything. No task is hand-written, and every shipped task passes the
judges' validation matrix.

LMC CalibrAI is not tied to UI work or to Python: a task is any code change a test can check. The core is
repository-agnostic behind an adapter interface; today it is proven on Python (click), with zod
(TypeScript) and jsoncpp (C++) adapters stubbed. See *Roadmap* in [`TECHNICAL.md`](TECHNICAL.md).

Team **LMC Team**: Muhsin Villan (leader), Anulal M G, Dhanya Soman.

```
click 8.5.1 ──► bootstrap ─► readiness ─► ideation ─► filters ─► instruction ─► reference impl ─► hidden tests
 (cf19179)       (baseline    (subsystem   (seeded      (bug-fix,   (spec with      (edit loop in     (separate
                  x3 Docker)   scores)      grid)        upstream,   exact API)      Docker)           context)
                                                        distinct)
          ─► F2P/P2P split ─► repair loop ─► G5 alignment ─► G4 mutation ─► package ─► G6 examples ─► G0 lint ─► G1 nop=0.0 ─► G2 oracle=1.0 ─► G3 x3
```

## Quick start (5 commands)

Requirements: Docker running, git, Python 3.12+, [uv](https://docs.astral.sh/uv/). On **Windows**, use
WSL2 (Ubuntu) with Docker Desktop's WSL integration enabled and run everything inside the WSL shell.

If you clone on Windows itself (outside WSL), long file names need `git -c core.longpaths=true clone <this repo>`.
The long development-run logs are packed in `evidence/dev-runs.zip`.

```bash
git clone <this repo> && cd lmc-calibrai
make setup                      # uv sync: installs harbor==0.25.0 and the factory
make validate                   # judges' exact nop/oracle commands on every task in tasks/ (no keys needed)
make test                       # factory unit tests
make replay                     # rebuild all tasks from the committed model cache (no keys needed)
make attack                     # reward hacks and wrong fixes graded by the tasks' own verifiers (all must fail)
make demo-live                  # safe live demo: replay one task, nop/oracle, attacks (recorded video is the fallback)
```

To **generate** new tasks you need one model backend (see Profiles):

```bash
export GEMINI_API_KEY=...       # free tier from Google AI Studio (keys only ever live in env vars)
make init                       # optional wizard: shows the readiness table, writes configs/click.yaml
make generate                   # = factory run --config configs/click.yaml
make report                     # evidence/report.md + evidence/report.html
```

## Terms used here

| term | meaning |
|---|---|
| **F2P** (fail to pass) | hidden feature tests: fail on the untouched code, must pass once the feature is built |
| **P2P** (pass to pass) | click's existing tests (2,410): every one must keep passing, otherwise the reward is 0.0 |
| **nop / oracle** | reference agents: nop changes nothing (must score 0.0), oracle applies the reference solution (must score 1.0) |
| **G0–G6** | the automatic gates every task passes before it ships (lint, nop, oracle, repeat, mutation ≥ 0.8 (blocking), alignment, spec examples); see [`TECHNICAL.md`](TECHNICAL.md) §4 |
| **Anti-tamper** | the verifier rejects agent code that hooks into pytest, and canary tests that must fail catch forged results (§4) |

## What is in this repository

| path | contents |
|---|---|
| `tasks/` | **the submission set**: 5 tasks from the definitive run (seed 7), each nop 0.0 / oracle 1.0 ×3, lint clean, mutation score ≥ 0.8 |
| `tasks-seed11/`, `tasks-seed13/` | 3 + 1 more tasks from seeds 11 and 13, same gates passed (the stricter mutation gate dropped 4 of the 7 earlier seed-11 tasks; seed 13 was run to add more) |
| `evidence/report.md`, `report.html` | definitive run: funnel, per-task table, mutation, readiness, variation, failures, repeatability |
| `evidence/report-seed11.md`, `report-seed13.md` | the same for seeds 11 and 13 |
| `evidence/harbor/` | raw Harbor job outputs of the judges' commands for every task in `tasks/` |
| `hardening/` | review-hardening hidden tests (added after an independent review; see TECHNICAL.md §4) |
| `web/` | source of the live in-browser prototype (GitHub Pages `/app/`); `scripts/build_web_tasks.py` builds its task data |
| `evidence/runs/` | per-run records: candidates, filter log, builds, gates, model usage (`usage.jsonl`) |
| `cache/llm/` | every model response, content-addressed, so `make replay` needs no keys |
| `docs/` | demo script, deck content; `scripts/build_deck.py` fills the official slide template |

## What a task package looks like

```
tasks/click-<slug>-cf19179/
├── instruction.md              # the only file the evaluated agent sees
├── task.toml                   # schema 1.4; [metadata] has base_commit, repo_url, license, variation cell, models...
├── environment/Dockerfile      # click at the base commit, pinned by digest and SHA-256; no network in RUN steps
├── solution/solve.sh           # git apply --check, then git apply solution.patch (fails loudly)
├── solution/solution.patch     # reference implementation (src/ only)
└── tests/
    ├── Dockerfile              # separate verifier image (pristine click + these tests), network disabled
    ├── test.sh                 # copies feature tests into click's tests/, runs the full suite, ALWAYS writes a reward
    ├── grade.py                # reward rule: any P2P failure -> 0.0, else passed F2P / total F2P
    ├── factory_report.py       # stdlib pytest plugin: node id -> outcome JSON
    ├── tamper_guard.py         # anti-tamper: flags new pytest/interpreter hooks in src/ vs the base commit
    ├── verifier_canary.py      # anti-tamper: tests that must fail; a "pass" means results were forged
    ├── feature/test_factory_<slug>.py   # hidden feature tests
    ├── fail_to_pass.json       # SWE-bench style
    └── pass_to_pass.json       # every baseline-passing click test (2,410) + feature tests that pass on base
```

The agent's changes reach the verifier only through Harbor's `artifacts = ["/app/src"]`, so the
regression tests always come from the untouched image and the agent cannot edit them.

## Commands

| command | what it does |
|---|---|
| `factory init` | wizard (every question also has a flag) that writes `configs/<name>.yaml` |
| `factory run --config configs/click.yaml` | full pipeline; resumable; `--replay` uses only the cache; `--interactive` adds human review; `--seed`, `--profile`, `--tasks-dir` override the config |
| `factory readiness` | bootstrap + readiness table |
| `factory validate tasks/ --repeats 3` | judges' matrix + lint on every task, with a flake check |
| `factory report` | evidence report (funnel, per-task table, readiness, variation matrix, heatmap, failures) |
| `scripts/validate_all.sh [tasks/]` | bash version of the judges' matrix; asserts nop 0.0, oracle 1.0, lint clean |

## Profiles (model backends)

| profile | backends | tested end to end |
|---|---|---|
| `profiles/free.yaml` (default) | Google AI Studio free tier via its OpenAI-compatible endpoint: `gemini-3.5-flash`, falling back to `gemini-3.5-flash-lite`, `gemini-3.1-flash-lite` and `gemma-4-31b-it` | **yes**: produced every task in `tasks/` (flash-lite answered almost every call because flash's free daily quota is tiny) |
| `profiles/claude.yaml` | headless Claude Code (`claude -p`, your subscription via `CLAUDE_CODE_OAUTH_TOKEN` from `claude setup-token`), Gemini as fallback | backend unit-tested; not used for the shipped tasks |
| `profiles/local.yaml` | Ollama (`http://localhost:11434/v1`), e.g. `qwen2.5-coder` | not tested (no GPU in our build environment) |
| `profiles/anthropic_api.yaml` | Anthropic API key | not tested |

Any OpenAI-compatible server (OpenRouter `:free` models, Groq, LM Studio) works by adding an entry with
`base_url`, `model` and `api_key_env`. Weaker models lower the **yield** (more discarded candidates), not
correctness: every shipped task passes the same gates.

## Results

See [`evidence/report.md`](evidence/report.md) (or `report.html`) for the funnel, per-task table,
mutation scores, readiness table, variation matrix, similarity heatmap, failures and repeatability.
Raw Harbor job outputs are in `evidence/harbor/`. Changes after the independent review (anti-tamper verifier,
review-hardening tests, gate G6) and their attack-test evidence: [`evidence/review-hardening.md`](evidence/review-hardening.md). Design and declarations: [`TECHNICAL.md`](TECHNICAL.md).
