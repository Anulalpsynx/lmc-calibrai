# Demo video narration: LMC CalibrAI (about 3 minutes 30 seconds)

Brand on screen: **LMC CalibrAI** only (no TaskForge). Tagline: "Verified coding tasks for training and testing
AI agents." End card: "LMC CalibrAI" with "Thattippu Team".

Pronunciation: "LMC" is said as the letters **L, M, C**. "CalibrAI" is said **"Caliber A I"**.
Respellings for video.config.json: `"LMC": "L M C"` and `"CalibrAI": "Caliber A I"`. Check both by
read-back before rendering. "click" is always the Python library, never a mouse click.

Scene order follows the submission deck. Every number is measured (kit facts.md and evidence/).
No development-run counts, seeds or replay details.

| # | scene (deck slide) | on screen | narration |
|---|---|---|---|
| 1 | Intro (title) | "LMC CalibrAI", tagline, team name | "L M C Caliber A I. Verified coding tasks for training and testing AI agents. From the Thattippu Team." |
| 2 | The problem (3) | card: feature request + solution + hidden tests + sealed environment | "AI coding agents learn, and are judged, on coding tasks: a feature request, a working solution, and hidden tests that check it, sealed in their own environment." |
| 3 | What goes wrong (3) | red card: slow, expert time, wrong scores | "Good tasks are slow to write by hand. And a weak task gives a wrong score: tests that miss the feature, or a feature the code already has." |
| 4 | Our solution (2) | one line + four stat tiles | "L M C Caliber A I makes these tasks automatically from a real repository, and proves every one before it ships." |
| 5 | How it works 1 (6) | process flow: pin, readiness, ideas | "It pins the code to one release, scores which parts can carry good tasks, and samples ideas across areas and change types." |
| 6 | How it works 2 (6) | filters + Docker probe, build row | "Each idea is probed against the real code in Docker, and anything the code already does is dropped. AI then writes the spec, the solution and the hidden tests, each in a separate context." |
| 7 | Filter example (7) | still_filter, zoom + rings | "For example, showing required options in the help was dropped, because click already prints required." |
| 8 | Sample task (7) | still_task, rings on instruction.md and tests | "Prefix matching for choices became a task. The agent sees only the instruction. Seven hidden tests stay in a separate verifier with no network." |
| 9 | 12 tasks (8) | task table | "The result: twelve validated tasks on click 8.5.1, across commands, options, environment variables, help formatting and testing utilities." |
| 10 | Validation (9) | still_validate, five check boxes | "Every task passes the judges' own commands. Lint is clean. It scores zero untouched, and one with the reference solution, three runs each, while all 2,410 existing click tests stay green." |
| 11 | What the user sees (10) | CLI + report panel | "One command builds the tasks, one validates them, and the run ends in a browsable evidence report: every task, every gate, and every rejection with its reason." |
| 12 | Architecture and stack (11-12) | architecture diagram | "It is Python with Typer and Pydantic, Harbor tasks, and Docker with pinned images. Models are swappable: free Gemini, Claude, or a local model." |
| 13 | Cost (13) | $0 tile | "Model cost: zero dollars, on the free Gemini tier. Every answer is cached, so results are fully reproducible." |
| 14 | Roadmap (14) | four columns: Today, Next, Enterprise, Vision | "Next, L M C Caliber A I grows to more languages and full-stack repositories, then to maturity assessment and benchmarking across industries." |
| 15 | Close (16) | "LMC CalibrAI", tagline, Thattippu Team | "L M C Caliber A I. Tasks you can trust. Thank you." |
