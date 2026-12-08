# Technical explanation: LMC CalibrAI

## 1. Goal and scope

The factory turns one public repository at a pinned commit into **feature-development** tasks for AI
coding agents, packaged for **Harbor 0.25.x** and validated with the judges' matrix
(`nop` → 0.0, `oracle` → 1.0). Repository: **pallets/click**, release tag **8.5.1**, commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (newest stable release when we started; the full suite builds
and passes there). License of click: **BSD-3-Clause** (checked in its `LICENSE.txt` / `pyproject.toml`).

Every task is a new feature or an opt-in change to existing behaviour. Bug fixes are filtered out, every
task starts from a pristine checkout of the base commit, and features that already exist at the base
or upstream after it are rejected.

## 2. Architecture

```mermaid
flowchart LR
  A[configs/click.yaml + profile] --> B[bootstrap: clone, pin commit, build image, baseline x3]
  B --> C[readiness assessment]
  B --> D[repo map: AST index]
  C --> E[ideation: seeded grid sampling]
  D --> E
  E --> F[filters a-e + optional human review]
  F --> G[instruction writer]
  G --> H[reference implementation: edit loop in Docker]
  G --> I[test writer: separate context]
  H --> J[F2P / P2P classification]
  I --> J
  J --> K[repair loop: arbitration]
  K --> L[G5 alignment]
  L --> M[G4 mutation testing]
  M --> N[package Harbor task]
  N --> O[G0 lint, G1 nop, G2 oracle, G3 repeat x3 via harbor run]
  O --> P[tasks/ + evidence/ + report]
```

| module | role |
|---|---|
| `factory/llm.py` | one adapter `complete(messages, schema, tier, stage)`; backends `openai_compatible`, `claude_code`, `anthropic_api`; Pydantic validation with retry, JSON mode, fenced-JSON extraction, rate limiting, backoff, fallback chain, usage cap, usage log |
| `factory/cache.py` | content-addressed cache: SHA-256 of the canonical request (stage, tier, profile, messages, schema). Committed, so `--replay` needs no keys |
| `factory/adapters/` | `RepoAdapter` protocol; `ClickAdapter` (full); `zod_stub`, `jsoncpp_stub` (documented `NotImplementedError`) |
| `factory/bootstrap.py` | clone, resolve tag to SHA, upstream `main` worktree, build images, baseline x3 + coverage |
| `factory/readiness.py` | subsystem scores and ideation weights |
| `factory/repomap.py` | AST index: public API, classes, methods, signatures, docstrings, test-to-module map |
| `factory/ideate.py` | seeded sampling of (subsystem × change-kind) cells, candidate generation |
| `factory/filters.py` | filters a–e and greedy selection |
| `factory/instruct.py` | structured spec → `instruction.md` |
| `factory/implement.py` | generic edit loop (whole-symbol or search/replace edits, atomic) |
| `factory/testgen.py` | hidden tests from the instruction only |
| `factory/build.py` | per-task orchestration, classification, repair, G4/G5 |
| `factory/mutate.py` | AST mutation operators and mutant runs |
| `factory/align.py` | G5 static API check + model judge |
| `factory/validate.py` | G0–G3 through `harbor lint` / `harbor run` (judges' exact commands) |
| `factory/package.py` | deterministic task folders |
| `factory/report.py` | `evidence/report.md|html`, `funnel.json` |

## 3. Key design decisions

1. **Separate verifier + artifacts (Harbor 0.25 option A).** `task.toml` declares
   `artifacts = ["/app/src"]` and `[verifier] environment_mode = "separate"`. The verifier image
   (`tests/Dockerfile`) is a pristine build of click plus the hidden tests; only the agent's `src/`
   is copied in. The agent cannot touch click's regression tests or the grader. The verifier runs with
   `network_mode = "no-network"`. We prototyped this on the first task and it worked, so option B (shared
   verifier) was never needed.
2. **Hermetic, pinned images.** Base image `python:3.12@sha256:c4aa5ba4…`; click is fetched with BuildKit
   `ADD <repo>.git#<sha>`; test dependencies (pytest 9.0.2 and its deps, the exact versions in click's
   `uv.lock`, plus flit_core 3.12.0) are fetched with `ADD --checksum=sha256:…`. No `RUN` step needs the
   network, so builds are reproducible and pass `harbor lint --select ALL` (including `unpinned-image`,
   `unpinned-python-dependency`, `verifier-runtime-install`, `verifier-network-download`,
   `agent-image-test-leak`, `root-agent`: the agent runs as user `agent`).
3. **A reward is always written.** `tests/test.sh` installs an `EXIT` trap that writes `0.0` if nothing
   else did; pytest runs with `--continue-on-collection-errors`; a stdlib plugin records every node id's
   outcome; `grade.py` treats a missing or skipped test as not passed. An `ImportError` on the not-yet
   existing API therefore yields 0.0, never null. Only `reward.txt` is written (details go to
   `details.json`, because Harbor prefers `reward.json` if present).
4. **Reward rule exactly as specified**: any `pass_to_pass` test not passing → 0.0; otherwise
   passed `fail_to_pass` / total `fail_to_pass`.
5. **Determinism.** `LANG=C.UTF-8`, `PYTHONHASHSEED=0`, `COLUMNS=80`, `TERM=dumb`, `-p no:cacheprovider`.
   The baseline suite runs 3 times; tests whose outcome is not identical are excluded and recorded.
   Prompts are sanitised (test durations removed) so cache keys are stable; package content has no
   timestamps.
6. **Generated code never runs on the host.** Model edits are applied as text to a git worktree; all
   execution happens in the base image with `--network none`, with the scratch `src/` mounted read-only.
   Formatting the patch with `ruff format` (click's own formatter, same version as its `uv.lock`) parses
   but never executes it.
7. **Edits by whole symbol.** Free models often fail to copy "search" text verbatim. The edit loop lets
   the model replace a whole function, class or method by name (`symbol` / `insert_after`, located with
   the AST); edit sets apply atomically. This took the implementation step from 0/1 to first-try success
   on most tasks (see evidence: the first run's discard is kept).
8. **Independent tests.** The test writer sees only `instruction.md` and click's base-commit API
   listing, never the reference patch, so tests check the specification, not the implementation.
9. **Arbitration instead of blind repair.** When a hidden test fails against the reference, a judge decides
   whether the implementation or the test deviates from the spec; implementation faults go back to the
   edit loop, test faults are dropped (logged). Feature tests that already pass on the base commit go into
   `pass_to_pass` (they guard backward compatibility); a task needs at least 4 F2P tests.

## 4. Validation gates (all automated, results stored per task)

| gate | check |
|---|---|
| G0 | `harbor lint` reports nothing (we also record `--select ALL`, including the optional `unpinned-image`) |
| G1 | `harbor run -p <task> -a nop -k 1 -o <out> --no-delete -y` → 0.0 |
| G2 | `harbor run -p <task> -a oracle -k 1 -o <out> --no-delete -y` → 1.0 |
| G3 | G1 and G2 repeated 3 times with identical rewards |
| G4 | mutation testing: AST mutants of the patch's added lines (swap comparison, swap boolean, negate condition, shift boundary ±1, change constant/string, return None, delete statement); each mutant replaces the reference and is graded by the task's own `test.sh` in the base image; must score < 1.0. **Blocking**: a task ships only with mutation score >= 0.8; up to 4 rounds feed surviving mutants back to the test writer, and a candidate that never reaches 0.8 is discarded (listed in the report). Docstrings are not mutated (such mutants can never be killed) |
| G5 | instruction–test alignment: static check that tests only use click's base API or names in `instruction.md`; a judge maps every acceptance criterion to tests and flags unfair tests, which are dropped |
| G6 | spec examples executed: every example in `instruction.md` runs in the task's Docker image against the reference (no stdin). A clean run's real output replaces the hand-written "Expected" block; an exception example gets the real final exception line; a snippet using `click.testing.` without importing it gets the import. Examples that cannot be checked are dropped when checked ones remain. No model calls, so replay stays byte-identical. Counts are in `task.toml` (`examples_checked/corrected/dropped/unverified`) |
| G7 (optional) | real agent attempts with Harbor's agents (see report if run) |

### Isolated, anti-tamper verifier

An independent review showed that code under `src/` could patch pytest from inside the test process and report
every test as passed. Every task's `test.sh` now does this (the live browser verifier does 1, 3 and a fresh
Python worker per user run):

1. **Source guard** (`tests/tamper_guard.py`, stdlib, run as root with `python -I`, so it never imports the agent's
   code): every Python file under `src/` is compared with the base commit (`git show HEAD:<path>`), and new uses of
   test-framework imports (`pytest`, `_pytest`, `pluggy`, `importlib`, `builtins`, `atexit`, `gc`, `ctypes`,
   `inspect`, ...), interpreter internals (`sys.modules`, frames, `__globals__`, `__subclasses__`), dynamic code
   (`eval`, `exec`, `__import__`), process spawning, and strings naming the verifier's files are flagged.
   New `conftest.py`, `*.pth`, `sitecustomize.py` or binary files are flagged too. Uses the base commit already
   had are allowed. No shipped reference solution triggers it.
2. **Separate, unprivileged test process**: pytest (and so the agent's code) runs as the `agent` user in its own
   process with a clean environment. It cannot write `/tests`, `/logs/verifier` (mode 700), the guard report,
   the canary list or the reward; every process it leaves behind is killed before grading. The grader runs as root
   afterwards, in a separate process that never imports the agent's code.
3. **Canary tests** (`tests/verifier_canary.py`): three tests that must fail (assertion, exception, broken
   fixture) run in the same pytest session under **random per-run file and function names**, recorded where the
   agent's process cannot read them. If any is reported as passed or is missing, results were altered.

Any finding sets the reward to 0.0 and is recorded in `details.json` (`tamper_check`, `tamper_reasons`).
Limits, stated plainly: the tests themselves must import the agent's code to test it, so a sufficiently clever,
targeted hack inside that process could still try to forge individual results; the guard, the random canaries
and the privilege separation make that much harder but are not a formal proof. The factory's own build sandbox
runs the same `test.sh` with `FACTORY_SANDBOX=1` (these checks off), so build logs and the replay cache are
unchanged. Reproduce the attacks with `make attack` (patches in `attacks/`).

### Backward-compatibility tests

For every task the test writer also produces tests that pin click's current default behaviour on the code the
feature touches, using only the existing API. They are kept only if they pass on the base commit AND on the
reference, so they become part of `pass_to_pass`: an implementation that changes a default scores 0.0. Example
(`attacks/group-case-default-changed.patch`, `Group(case_sensitive=False)` by default): the submitted verifier saw
1 broken existing test, the new one sees 5. Counts per task are in `task.toml` (`backcompat_tests`).

### Review-hardening tests

An independent review found two plausible wrong implementations that the generated hidden tests accepted
(`pass_root_context` passing the parent context; `Choice(match_prefix=True)` skipping the exact-match step).
Mutation testing (G4) only mutates lines the reference adds, so it cannot see missing behaviour like this.
The tests that catch them live in `hardening/<slug>.py`, are appended at packaging time, and are kept only if
they fail on the base commit and pass on the reference (same Docker classification as every other test).
Tasks that received them carry `review_hardening_tests` in `task.toml`.

A task that fails G1–G3 is moved to `evidence/failed_tasks/` and kept as evidence. Every discard keeps its
build record (`.work/…/build.json`, summarised in the report).

## 5. Variation strategy

Variation is controlled, not hoped for:

- **Grid**: 8 click subsystems (parameter types; option/argument parsing; commands, groups and context;
  help formatting; prompts/termui; testing utilities; shell completion; env-var/default resolution) ×
  4 change kinds (new capability; opt-in change to existing behaviour; new rule or constraint; new
  interaction between existing components).
- **Seeded sampling** of cells weighted by the readiness assessment and the config's focus areas.
- **Distinctness**: pairwise similarity over behaviour/rules tokens (50%), API surface (30%), touched
  modules (10%) and same cell (10%); greedy selection first maximises new subsystems, then new cells,
  under a similarity threshold; a judge then asks "is B the same task as A reworded?" for close pairs.
- **No narrative padding**: realism comes from genuine CLI-developer needs; no industry stories.

## 6. Codebase readiness assessment

For each subsystem: test safety net (line coverage from the baseline coverage run in Docker, mapped tests,
excluded/flaky tests), API (public names, docstring ratio), extension points (public classes, methods,
callback hooks), coupling (import fan-in/out), and change activity (git churn in the 12 months before the
base commit). Weighted score → ideation weight; stored in `evidence/readiness.json`, in the report, and in
each task's `[metadata] readiness_score / readiness_weight`. A model writes a one-line narrative per
subsystem. The method only uses the adapter, so it is reusable on another repository.

## 7. Repeatability

- `factory run --config configs/click.yaml` regenerates everything; each stage writes its output and is
  skipped on resume, so a rate-limit pause or the usage cap never loses work.
- `--replay` rebuilds the task packages from the committed cache with no keys and no model calls.
- `factory validate tasks/` and `scripts/validate_all.sh` re-run the judges' matrix from the packages.
- The replay of the definitive run was byte-identical to `tasks/` (`evidence/repeatability.json`).
- A second seed (11) is run into a separate tasks directory; its yield is in the report's runs table.

## 8. Tools and models declared

| tool / model | version / id | used for |
|---|---|---|
| Harbor | 0.25.0 (`pip install "harbor==0.25.*"`) | task format, lint, nop/oracle runs |
| Docker Engine | 29.9.3 (build env) | all builds and test runs |
| Python | 3.13 (factory), 3.12.16 (task images) | |
| uv | factory dependency management | |
| pytest | 9.0.2 (task images; click's lock) | |
| ruff | 0.15.9 (click's lock) | formatting the reference patch |
| **gemini-3.5-flash** | Google AI Studio free tier, OpenAI-compatible endpoint | first choice for every stage; its free daily quota ran out after a few calls, so it answered only 2 of the 131 fresh calls in the definitive run |
| **gemini-3.5-flash-lite** | same endpoint | fallback; in practice answered 129 of 131 fresh calls in the definitive run (about 2.0 M input and 66 k output tokens) |
| **gemini-3.1-flash-lite** | same endpoint | fallback added after the definitive run for 503 "high demand" errors; used in the second-seed run |
| **gemma-4-31b-it** | same endpoint | last fallback (one test-writing call in the shipped tasks) |
| **Claude Code** (Claude Opus 5.5, `claude-opus-5-5`) | Anthropic | engineering partner that wrote the factory code with the team; not used inside the pipeline runs |
| Claude Code headless backend | `claude -p` | supported (`profiles/claude.yaml`), not used for shipped tasks |

The exact model that answered each stage of each task is recorded in the task's
`[metadata.models_by_stage]` and in `evidence/runs/*/usage.jsonl`. Pro-tier Gemini models had no free
quota on our key, so the factory runs on Flash-class free models only.

## 9. Assumptions and limitations

- The base image has no `less` binary (we cannot use apt without network in `RUN`), so 24 parametrised
  `test_echo_via_pager[*less*]` cases fail on the base commit and are excluded from `pass_to_pass`
  (recorded in `evidence/baseline.json`). 2,410 tests are used as regression guards.
- The "not upstream" check covers click `main` at the time of the run (source identifiers, changelog,
  commit subjects); open pull requests are not checked.
- Free-tier rate limits make a full run take hours and push some stages to fallback models; the yield
  per model is in the report.
- Only the click adapter is implemented; zod and jsoncpp are documented stubs.
- Mutation testing only mutates lines the reference adds, so it cannot detect behaviour that is missing from
  both the reference and a wrong solution; review-hardening tests (above) cover the two cases found so far.
- No real AI agent (Claude Code, Codex, Gemini CLI) has been run against the tasks yet, so difficulty is the
  model's estimate, not a measured solve rate. This needs paid API keys and is the next step.
- Some spec examples are interactive transcripts (they wait for keyboard input) and cannot be executed by G6;
  they are counted as `examples_unverified` in `task.toml`.

## 10. LMC CalibrAI roadmap (only the Python task factory is built and proven today)

1. **More languages and stacks**: working zod (TypeScript) and jsoncpp (C++) adapters (vitest
   JSON reporter; ctest JUnit; language-specific mutators), then full-stack repositories (front end, API,
   database) where a task can span layers. Nothing in the core is Python-specific: an adapter supplies the
   image, test runner and module map.
2. **Difficulty calibration (G6 at scale)**: solve rates of several agents per task, so each task carries a
   measured difficulty.
3. **Enterprise mode**: an intake for industry and an end-to-end business process (e.g. lead-to-cash), runs
   on private codebases (local model profile, nothing leaves the customer), domain-tagged evaluation sets,
   continuous regeneration as code evolves.
4. **Wider CalibrAI modules**: maturity assessment and benchmarking of business, functional and technical
   processes, code repositories and tools, across industries and domains, reusing today's pieces:
   readiness scoring (assessment), gated validation (proof) and the evidence report (benchmark output).
