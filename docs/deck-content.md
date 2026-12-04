# Submission deck content (Innodata AI Hackathon, Track 1: Coding Task Factory)

Paste each section into the matching slide of the official template. Numbers come from
`evidence/report.md` (definitive run, seed 7) and are final unless that file says otherwise.

---

## Slide 1: Title

- **Team name:** Thattippu Team
- **Problem statement:** Track 1, Coding Task Factory. Build an automated pipeline that reads a real
  repository and keeps producing realistic, validated feature-development tasks for AI coding agents.
- **Team leader:** Muhsin Villan
- **Members:** Anulal M G, Dhanya Soman
- **Project:** click-task-factory (repository: pallets/click, release 8.5.1)

## Slide 2: Brief about the idea

click-task-factory turns pallets/click at a pinned release commit into Harbor 0.25 task packages without
hand-writing anything. It assesses which parts of click can carry good tasks, samples ideas across a grid
of subsystems and change kinds, rejects bug fixes, features that exist upstream, and anything click already
does (it runs a probe of click's current behaviour in Docker to check), then writes a precise
specification, a reference solution and hidden tests in separate model contexts. Every shipped task passes
the judges' matrix (nop 0.0, oracle 1.0, three times) and mutation testing, with zero manual fixes. It runs
on free Gemini models by default, or on Claude Code or a local model.

## Slide 3: Opportunity

**How it is different**
- Proves a task is good instead of hoping: lint, nop 0.0, oracle 1.0, repeated 3 times, mutation testing
  of the reference solution, and an instruction–test alignment check. Discards are kept as evidence.
- Variation is engineered: a seeded subsystem × change-kind grid weighted by a codebase readiness
  assessment, a similarity matrix and a "same task reworded?" judge.
- Executes before it believes: a Docker probe of click's current behaviour rejects ideas click already
  supports, something a language-model judge alone missed in our runs.

**How it solves the problem**
- Fully automated from repo to validated package; resumable and cached; `--replay` rebuilds the same
  packages with no keys.
- The agent's changes reach a network-less, separate verifier only as `src/` artifacts, so regression tests
  and the grader cannot be tampered with.

**USP**
- Free to run (free Gemini tier) and reproducible by judges in one command (`make validate`).
- Repository-agnostic core with an adapter interface (click implemented; zod and jsoncpp stubs).

## Slide 4: List of features

1. `factory init` wizard (every question also a CLI flag) and YAML configs validated with Pydantic
2. Bootstrap: pinned base image, click at the release SHA, baseline suite ×3 in Docker with coverage
3. Codebase readiness assessment: coverage, mapped tests, API surface, extension points, coupling, churn
4. Seeded ideation over 8 subsystems × 4 change kinds, weighted by readiness
5. Filters: bug fix, already at base (identifier search + Docker behaviour probe), upstream `main`,
   security/network scope, distinctness
6. Specification writer: exact API, errors, worked examples, acceptance criteria, constraints
7. Reference implementation: model-agnostic edit loop (whole-function edits) checked in Docker
8. Hidden test writer in a separate context; automatic F2P / P2P split; arbitration-based repair loop
9. Gates: G0 lint, G1 nop 0.0, G2 oracle 1.0, G3 repeat ×3, G4 mutation testing, G5 alignment
10. Multi-backend model layer: free Gemini, Claude Code, Anthropic API, any OpenAI-compatible server,
    Ollama; fallbacks, rate limiting, usage cap, cache and replay
11. Evidence report (Markdown + HTML): funnel, per-task metrics, variation matrix, heatmap, failures

## Slide 5: Process flow

```mermaid
flowchart LR
  A[click 8.5.1 at pinned SHA] --> B[Bootstrap + baseline x3]
  B --> C[Readiness scores]
  C --> D[Seeded ideation grid]
  D --> E[Filters + Docker probe]
  E --> F[Spec writer]
  F --> G[Reference impl edit loop]
  F --> H[Hidden tests, separate context]
  G --> I[F2P / P2P split + repair]
  H --> I
  I --> J[G5 alignment]
  J --> K[G4 mutation]
  K --> L[Package]
  L --> M[G0 lint, G1 nop 0.0, G2 oracle 1.0, G3 x3]
  M --> N[tasks/ + evidence report]
```

## Slide 6: Wireframes / mock-ups (optional)

- Screenshot 1: `factory init` showing the readiness table.
- Screenshot 2: `evidence/report.html` funnel and per-task table.
- Screenshot 3: `scripts/validate_all.sh` output (nop 0.0, oracle 1.0, lint ok for every task).

## Slide 7: Architecture

```mermaid
flowchart TB
  subgraph Host["Factory (Python, Typer CLI)"]
    CFG[configs + profiles] --> PIPE[pipeline]
    PIPE --> LLM[llm.py: backends, fallback, cache, usage cap]
    PIPE --> AD[RepoAdapter: ClickAdapter / zod, jsoncpp stubs]
    PIPE --> REP[report.py]
  end
  subgraph Docker["Docker (network off)"]
    BASE[base image: click@SHA, pinned deps]
    SCR[scratch runs: edit loop, classification, mutants, probes]
  end
  subgraph Harbor["Harbor 0.25"]
    AG[agent container] -- "artifacts: /app/src" --> VER[separate verifier, no network]
  end
  LLM --> GEM[Gemini free tier / Claude Code / Ollama]
  PIPE --> SCR
  PIPE --> TASKS[tasks/*: instruction, task.toml, environment, solution, tests]
  TASKS --> Harbor
```

## Slide 8: Technologies used

Python 3.12/3.13, Typer, Pydantic, httpx, PyYAML, Rich, uv · Harbor 0.25.0 · Docker (BuildKit, pinned
digests and checksums) · git · pytest 9.0.2 · ruff 0.15.9 · Python `ast` (repo map, symbol edits, mutation
operators) · Models: gemini-3.5-flash, gemini-3.5-flash-lite, gemma-4-31b-it (Google AI Studio free tier,
OpenAI-compatible endpoint); optional Claude Code headless, Anthropic API, Ollama · Claude Code (Claude
Opus 5.5) as the team's engineering partner while building the factory.

## Slide 9: Estimated implementation cost

We had no organiser subscriptions or event credits. Our real setup:
- **Models:** Google AI Studio free tier only. The definitive run used about 130 fresh model calls
  (about 2 million tokens) to produce 5 validated tasks from 12 candidates: about 26 calls per shipped
  task, **$0**.
- **Compute:** one 4-vCPU, 15 GB machine with Docker. A Harbor nop or oracle run takes about 38 s; one
  task's full gate set (6 runs) about 4 minutes.
- **Tooling:** open source (Harbor, Docker, pytest, ruff, uv).
- **Optional:** a Claude Code subscription or an Anthropic API key can replace the free models for higher
  yield; the cost is then that subscription or the API usage.

## Slide 10: Deliverables (per the hackathon requirements)

1. **Runnable source code:** public GitHub repository with `README.md` (5-command setup) and `Makefile`.
2. **Sample outputs:** `tasks/` with validated Harbor task packages tied to click commit
   `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`.
3. **Validation evidence:** `evidence/` with Harbor job outputs, gate results, mutation results, the
   funnel, discards with reasons, usage logs and `report.html`; zero manual fixes.
4. **Technical explanation:** `TECHNICAL.md` (design decisions, assumptions, reused components, all tools
   and models, variation strategy, readiness method, limitations, roadmap).
5. **Walkthrough demo video:** end-to-end run, following `docs/demo-script.md`.

## Extra slide: Roadmap, Enterprise mode (vision only, not built)

- **Intake** asks for the industry and an end-to-end business process, for example lead-to-cash:
  lead → quote → order → fulfilment → invoice → cash application.
- A **business-process and architecture maturity assessment** decides where to generate tasks, extending
  today's codebase readiness assessment.
- The factory runs on **private enterprise codebases** to produce domain-tagged evaluation sets for AI
  coding agents.
- **Continuous regeneration** as the code evolves keeps the sets fresh and resistant to contamination.
