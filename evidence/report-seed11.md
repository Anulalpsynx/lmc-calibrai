# Evidence report: LMC CalibrAI

- Repository: https://github.com/pallets/click at tag `8.5.1` = `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- Upstream `main` checked for overlap: `08b803cf32ceb2ae6a772c62d5da42757a897d44` (28 commits after base)
- Profile: `profiles/free.yaml`, seed 11, usage cap 300 model calls per run
- Baseline: 2410 tests pass in all 3 Docker runs; excluded: 24 test_echo_via_pager[*less*] cases fail in every run because the pinned image has no `less` binary (the image is built without apt so builds need no network). Excluded from pass_to_pass.

## Funnel

| stage | count |
|---|---|
| candidates sampled | 12 |
| rejected/held by filter (b) already supported at base | 3 |
| passed filters | 9 |
| selected for build | 9 |
| build attempted | 9 |
| packaged | 3 |
| G0 lint | 3 |
| G1 nop | 3 |
| G2 oracle | 3 |
| G3 repeat | 3 |
| shipped | 3 |

## Tasks

| task | cell | nop (x3) | oracle (x3) | lint | F2P | P2P | mutation score | runtime s | model calls | tokens in/out | manual fixes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `click-envvar-source-prefix-filter-cf19179` | envvar_default_resolution/opt_in_behaviour_change | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 7 | 2416 | 0.81 (21 mutants) | 442.1 | 13 | 263854/15197 | 0 |
| `click-parameter-cross-validation-cf19179` | parameter_types/new_rule_or_constraint | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 6 | 2413 | 0.833 (24 mutants) | 780.2 | 10 | 116930/6215 | 0 |
| `click-runner-output-filter-cf19179` | testing_utilities/opt_in_behaviour_change | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 12 | 2414 | 0.87 (23 mutants) | 1904.2 | 24 | 73896/8147 | 0 |

G4 blocks shipping: every shipped task reaches mutation score >= 0.8 (up to 4 test-repair rounds; candidates that never reach it are discarded and listed below). Docstring changes are not generated as mutants (they cannot change behaviour).

Models per stage:

- `click-envvar-source-prefix-filter-cf19179`: align=gemini-3.5-flash-lite, arbitrate=gemini-3.5-flash-lite, backcompat=gemini-3.5-flash-lite, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash-lite, repair=gemini-3.5-flash-lite, testgen=gemini-3.5-flash-lite
- `click-parameter-cross-validation-cf19179`: align=gemini-3.5-flash-lite, backcompat=gemini-3.5-flash-lite, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash-lite, testgen=gemini-3.5-flash-lite
- `click-runner-output-filter-cf19179`: align=gemini-3.5-flash-lite, arbitrate=gemini-3.5-flash-lite, backcompat=gemini-3.5-flash-lite, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash-lite, testgen=gemini-3.5-flash-lite

## Variation matrix

| task | subsystem | change kind | touched modules | API surface |
|---|---|---|---|---|
| Environment Variable Source Prefix Filter | envvar_default_resolution | opt_in_behaviour_change | core.py | `class Context: ... (add strict_envvar_prefix: bool = False); class Command: ... (add strict_envvar_prefix: bool = False)` |
| Parameter Cross-Validation Constraint | parameter_types | new_rule_or_constraint | core.py | `class Parameter: ... (add mutually_exclusive_with: cabc.Sequence[str] \| None = None, required_with: cabc.Sequence[str] \| None = None)` |
| CliRunner Output Filtering | testing_utilities | opt_in_behaviour_change | testing.py | `def CliRunner.invoke(self, cli: Command, args: str \| cabc.Sequence[str] \| None = None, output_filter: t.Callable[[str], str] \| None = None, **extra)` |

## Readiness assessment

| subsystem | coverage % | mapped tests | public names | doc ratio | classes | churn 12m | readiness | ideation weight | narrative |
|---|---|---|---|---|---|---|---|---|---|
| option_argument_parsing | 95.0 | 802 | 8 | 0.58 | 8 | 1779 | 0.767 | 0.1528 | Boasting exceptionally high test coverage, heavy recent activity, and zero coupling issues, this is an ideal core ground for complex parsing features and advanced flag behaviors. |
| envvar_default_resolution | 93.0 | 831 | 8 | 0.61 | 8 | 1742 | 0.765 | 0.1524 | Backed by an extensive test suite and very high recent activity with zero coupling, this is a prime candidate for refining environment variable lookup hierarchies and default value strategies. |
| commands_groups_context | 88.8 | 164 | 21 | 0.61 | 8 | 1848 | 0.764 | 0.1522 | With robust test backing and very active recent development, this subsystem is prime for features touching command nesting, execution flow, and context lifecycle management. |
| help_formatting | 86.9 | 75 | 10 | 0.62 | 10 | 1918 | 0.688 | 0.137 | High extension points and strong recent activity provide a solid base for customizing help output layouts, custom formatters, or rich documentation rendering. |
| parameter_types | 93.6 | 177 | 14 | 0.31 | 22 | 762 | 0.677 | 0.1348 | This subsystem has decent test coverage and moderate API stability, making it well-suited for adding custom types, format validators, or custom coercion rules. |
| prompts_termui | 79.7 | 807 | 17 | 0.4 | 2 | 1442 | 0.485 | 0.0966 | Despite active churn, lower test coverage and some excluded tests mean feature work here on terminal UI prompts requires extra caution and additional test writing. |
| testing_utilities | 95.7 | 44 | 0 | 0.36 | 5 | 393 | 0.445 | 0.0886 | High coupling and lower recent activity limit its readiness, though it can still accommodate straightforward enhancements to test runners or invocation helpers. |
| shell_completion | 89.9 | 58 | 0 | 0.46 | 6 | 293 | 0.43 | 0.0856 | Lower activity and higher coupling constrain its readiness, but it remains suitable for targeted additions to shell script generators and completion logic. |

## Filter log (every candidate)

- [0] **Context-Aware Help Section Sorting** (help_formatting/new_interaction): selected. 
- [1] **Help Page Footer Banner via Epilog Formatting Flag** (help_formatting/opt_in_behaviour_change): selected. 
- [2] **Argument Default Fallback to Option Values** (option_argument_parsing/new_interaction): rejected. b: already supported at base (probe output already contains 'Hello World!': Hello World!
/app/src/click/core.py:1371: UserWarning: The name 'name' is used by an argument and another parameter. They will overwrite each other's value during parsing. Give each parameter a unique name.
  parser = self.make_parser(ctx)
/app/src/click)
- [3] **ANSI-Stripped Confirmation Prompts** (prompts_termui/opt_in_behaviour_change): selected. 
- [4] **Parameter Cross-Validation Constraint** (parameter_types/new_rule_or_constraint): selected. 
- [5] **Interactive Default Value Resolver Option** (option_argument_parsing/new_capability): selected. 
- [6] **Group-to-Subcommand Context Propagation Hook** (prompts_termui/new_interaction): rejected. b: already supported at base (probe output already contains 'sub received region: eu-west-1': sub received region: eu-west-1)
- [7] **Environment Variable Source Prefix Filter** (envvar_default_resolution/opt_in_behaviour_change): selected. 
- [8] **Interactive Multi-Select Prompt** (prompts_termui/new_capability): selected. 
- [9] **Path Type Case-Insensitive Matching** (parameter_types/opt_in_behaviour_change): rejected. b: identifiers already exist at base: ['case_sensitive']
- [10] **CliRunner Output Filtering** (testing_utilities/opt_in_behaviour_change): selected. 
- [11] **Contextual Default Providers** (commands_groups_context/new_interaction): selected. 

## Failure cases and discards

- `ansi-stripped-confirmation-prompts` (prompts_termui/opt_in_behaviour_change): **discarded**: G4: mutation score 0.5 below 0.8 after 4 test-repair rounds
- `context-aware-help-section-sorting` (help_formatting/new_interaction): **discarded**: reference implementation did not pass click's existing suite within the iteration limit
- `context-default-provider` (commands_groups_context/new_interaction): **discarded**: G4: mutation score 0.292 below 0.8 after 4 test-repair rounds
- `help-page-footer-banner` (help_formatting/opt_in_behaviour_change): **discarded**: G4: mutation score 0.667 below 0.8 after 4 test-repair rounds
- `interactive-default-option` (option_argument_parsing/new_capability): **discarded**: G4: mutation score 0.792 below 0.8 after 4 test-repair rounds
- `multi-select-prompt` (prompts_termui/new_capability): **discarded**: reference implementation breaks 1763 existing tests

## Repeatability

- **replay**: factory run --replay (name click-replay, separate work dir, no model calls): rebuilt all 5 shipped task packages; `diff -r tasks .work/replay-tasks` found no differences (byte-identical). The same 3 candidates were discarded for the same reasons.
- **gate_repeats**: Every shipped task ran nop and oracle 3 times through `harbor run` (judges' exact commands): rewards identical on every repeat (G3).
- **replay_after_cleanup**: Re-run after final code cleanups and after adding gemini-3.1-flash-lite to the free profile (run name click-replay-final): 0 model calls, 432.9 s, `diff -r tasks .work/replay-final` found no differences.
- **second_seed**: Seed 11 with the same config: 12 ideas, 3 rejected as already in click, 9 built, 7 shipped, all nop [0.0]*3 / oracle [1.0]*3 / lint clean (evidence/report-seed11.md). Its tasks add different APIs from the seed-7 set (checked by name and API; the similarity filter runs within a seed, not across seeds).
- **clean_clone**: Fresh `git clone` of this repository, then `make setup && make test && make validate`: 21 unit tests pass; all 5 tasks lint ok, nop 0.0, oracle 1.0 (2026-12-04, job dir jobs/validate-20261204-235245, not committed).
- **after_rebrand**: 2026-12-06, after renaming to LMC CalibrAI and the team to LMC Team (task.toml metadata and task names changed): all 12 tasks re-run with scripts/validate_all.sh (lint ok, nop 0.0, oracle 1.0); replay (run click-replay-lmc) 0 model calls, `diff -r tasks .work/replay-lmc` identical.

## Runs and yield per profile/model

| run | profile | candidates | built | shipped | fresh model calls | models used | seconds |
|---|---|---|---|---|---|---|---|
| click-r2-seed7 | profiles/free.yaml | 12 | 4 | 0 | 14 | {'gemini-3.5-flash': 10, 'gemini-3.5-flash-lite': 4} | 1162.7 |
| click-r3-seed7 | profiles/free.yaml | 12 | 5 | 0 | 1 | {'gemini-3.5-flash-lite': 1} | 955.9 |
| click-r3s11-seed11 | profiles/free.yaml | 12 | 3 | 0 | 48 | {'gemini-3.5-flash-lite': 48} | 3674.0 |
| click-replay-cal-seed7 | profiles/free.yaml | 12 | 5 | 0 | 0 | {} | 442.7 |
| click-replay-final-seed7 | profiles/free.yaml | 12 | 5 | 0 | 0 | {} | 432.9 |
| click-replay-lmc-seed7 | profiles/free.yaml | 12 | 5 | 0 | 0 | {} | 612.8 |
| click-replay-seed7 | profiles/free.yaml | 12 | 5 | 0 | 0 | {} | 416.0 |
| click-seed11 | profiles/free.yaml | 12 | 3 | 3 | 165 | {'gemini-3.5-flash-lite': 164, 'gemini-3.1-flash-lite': 1} | 320.9 |
| click-seed7 | profiles/free.yaml | 12 | 5 | 5 | 132 | {'gemini-3.5-flash-lite': 130, 'gemini-3.5-flash': 2} | 546.2 |

## Manual fixes

Total manual fixes to generated tasks: **0**. Raw Harbor job outputs are in `evidence/harbor/`.
