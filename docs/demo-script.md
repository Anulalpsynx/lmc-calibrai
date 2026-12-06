# Demo video script (3 to 5 minutes)

Record in a terminal at about 110 columns with a large font. On Windows, run everything in the WSL2 Ubuntu
shell (Docker Desktop with WSL integration on). Prepare beforehand: `make setup`, Docker running,
`export GEMINI_API_KEY=...` (only needed for shot 3), and one task already validated so shot 5 is fast.

| # | time | on screen | say |
|---|---|---|---|
| 1 | 0:00 to 0:20 | `README.md` top + the pipeline line | "This is TaskForge, the first module of LMC CalibrAI and our Track 1 entry. It turns pallets/click at release 8.5.1 into validated feature-development tasks for AI coding agents, in Harbor 0.25 format. Nothing is hand-written." |
| 2 | 0:20 to 0:55 | `uv run factory init` (accept defaults; the readiness table appears) | "The wizard bootstraps click in Docker, runs its 2,410 tests three times, and scores each subsystem: coverage, API surface, extension points, coupling and recent churn. Those scores weight where ideas are generated." |
| 3 | 0:55 to 1:40 | `uv run factory run --config configs/click.yaml` (it resumes from the cache, so the log scrolls quickly): ideation list, filter log with rejections, a build log with implement, testgen, classify, G5 and G4 lines | "Twelve ideas from a seeded grid of subsystems and change kinds. The filters reject bug fixes, anything upstream, and anything click already does: the factory runs a probe in Docker, for example it saw that `[required]` already appears in help and rejected that idea. Then each task gets a spec, a reference implementation from an edit loop in Docker, and hidden tests written in a separate context." |
| 4 | 1:40 to 2:20 | `tree tasks/<one task>`, then `instruction.md`, `task.toml` metadata, `tests/fail_to_pass.json` | "One task package: the instruction is all the agent sees. The verifier is a separate, network-less container that only receives the agent's `src/`. The metadata records the base commit, license, variation cell and which model did each stage." |
| 5 | 2:20 to 3:20 | `./scripts/validate_all.sh tasks/<one task>` live: nop 0.0, oracle 1.0, lint ok (about 90 s; speed up in edit if needed) | "These are the judges' exact commands. Without changes the reward is 0.0; with the reference patch it is 1.0, and click's 2,410 regression tests must still pass." |
| 6 | 3:20 to 3:50 | `evidence/report.html`: mutation section of one task | "Mutation testing: we break the reference solution on purpose, swapping operators, shifting boundaries, deleting statements, and the hidden tests must catch each broken version." |
| 7 | 3:50 to 4:30 | `evidence/report.html`: funnel, per-task table, variation matrix, heatmap, failures | "The report shows the funnel from candidates to shipped tasks, every rejection and discard with its reason, the variation matrix and similarity heatmap, repeatability and the model used for each stage. Zero manual fixes." |
| 8 | 4:30 to 4:50 | `profiles/` and `TECHNICAL.md` models table | "It runs on free Gemini models by default, or Claude Code, or a local Ollama model, and the adapter interface is ready for zod and jsoncpp." |

Tips: keep `GEMINI_API_KEY` out of the recording (set it before you start). If a shot is slow, cut it in
editing; do not edit any generated file on camera.
