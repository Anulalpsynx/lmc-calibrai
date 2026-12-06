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
| packaged | 7 |
| G0 lint | 7 |
| G1 nop | 7 |
| G2 oracle | 7 |
| G3 repeat | 7 |
| shipped | 7 |

## Tasks

| task | cell | nop (x3) | oracle (x3) | lint | F2P | P2P | mutation score | runtime s | model calls | tokens in/out | manual fixes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `click-ansi-stripped-confirmation-prompts-cf19179` | prompts_termui/opt_in_behaviour_change | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 7 | 2412 | 0.5 (2 mutants) | 281.1 | 20 | 100210/8131 | 0 |
| `click-context-default-provider-cf19179` | commands_groups_context/new_interaction | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 7 | 2418 | 0.292 (24 mutants) | 761.6 | 19 | 195990/8385 | 0 |
| `click-envvar-source-prefix-filter-cf19179` | envvar_default_resolution/opt_in_behaviour_change | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 7 | 2412 | 0.81 (21 mutants) | 312.3 | 11 | 259449/14535 | 0 |
| `click-help-page-footer-banner-cf19179` | help_formatting/opt_in_behaviour_change | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 11 | 2410 | 0.792 (24 mutants) | 635.9 | 20 | 343316/10667 | 0 |
| `click-interactive-default-option-cf19179` | option_argument_parsing/new_capability | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 13 | 2410 | 0.792 (24 mutants) | 919.8 | 19 | 237102/9779 | 0 |
| `click-parameter-cross-validation-cf19179` | parameter_types/new_rule_or_constraint | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 6 | 2410 | 0.833 (24 mutants) | 476.4 | 8 | 113166/5747 | 0 |
| `click-runner-output-filter-cf19179` | testing_utilities/opt_in_behaviour_change | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 14 | 2410 | 0.783 (23 mutants) | 1302.8 | 16 | 57659/6227 | 0 |

Mutation threshold is 0.8. Below it (reported, not hidden): `click-ansi-stripped-confirmation-prompts-cf19179` 0.5 on 2 mutants, `click-context-default-provider-cf19179` 0.292 on 24 mutants, `click-help-page-footer-banner-cf19179` 0.792 on 24 mutants, `click-interactive-default-option-cf19179` 0.792 on 24 mutants, `click-runner-output-filter-cf19179` 0.783 on 23 mutants. G4 is advisory and does not block shipping. On very few mutants a low score means the patch has few mutable lines; on many mutants it means the hidden tests leave some changed lines unchecked (often a function the model rewrote in full while changing only part of it).

Models per stage:

- `click-ansi-stripped-confirmation-prompts-cf19179`: align=gemini-3.5-flash-lite, arbitrate=gemini-3.5-flash-lite, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash-lite, repair=gemini-3.5-flash-lite, testgen=gemini-3.5-flash-lite
- `click-context-default-provider-cf19179`: align=gemini-3.5-flash-lite, arbitrate=gemini-3.5-flash-lite, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash-lite, testgen=gemini-3.5-flash-lite
- `click-envvar-source-prefix-filter-cf19179`: align=gemini-3.5-flash-lite, arbitrate=gemini-3.5-flash-lite, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash-lite, repair=gemini-3.5-flash-lite, testgen=gemini-3.5-flash-lite
- `click-help-page-footer-banner-cf19179`: align=gemini-3.5-flash-lite, arbitrate=gemini-3.5-flash-lite, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash-lite, repair=gemini-3.5-flash-lite, testgen=gemini-3.5-flash-lite
- `click-interactive-default-option-cf19179`: align=gemini-3.5-flash-lite, arbitrate=gemini-3.5-flash-lite, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash-lite, repair=gemini-3.5-flash-lite, testgen=gemini-3.5-flash-lite
- `click-parameter-cross-validation-cf19179`: align=gemini-3.5-flash-lite, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash-lite, testgen=gemini-3.5-flash-lite
- `click-runner-output-filter-cf19179`: align=gemini-3.5-flash-lite, arbitrate=gemini-3.5-flash-lite, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash-lite, testgen=gemini-3.5-flash-lite

## Variation matrix

| task | subsystem | change kind | touched modules | API surface |
|---|---|---|---|---|
| ANSI-Stripped Confirmation Prompts | prompts_termui | opt_in_behaviour_change | termui.py | `def confirm(text: str, default: bool \| None = False, abort: bool = False, prompt_suffix: str = ': ', show_default: bool = True, err: bool = False, strip_color: bool = False) -> bool` |
| Contextual Default Providers | commands_groups_context | new_interaction | core.py, decorators.py | `Option(..., default: t.Any \| t.Callable[[Context], t.Any] = None)` |
| Environment Variable Source Prefix Filter | envvar_default_resolution | opt_in_behaviour_change | core.py | `class Context: ... (add strict_envvar_prefix: bool = False); class Command: ... (add strict_envvar_prefix: bool = False)` |
| Help Page Footer Banner via Epilog Formatting Flag | help_formatting | opt_in_behaviour_change | core.py, formatting.py | `class Command: def __init__(self, ..., frame_epilog: bool = False) -> None` |
| Interactive Default Value Resolver Option | option_argument_parsing | new_capability | core.py, decorators.py | `class Option: ... (add interactive: bool = False, prompt_message: str \| None = None)` |
| Parameter Cross-Validation Constraint | parameter_types | new_rule_or_constraint | core.py | `class Parameter: ... (add mutually_exclusive_with: cabc.Sequence[str] \| None = None, required_with: cabc.Sequence[str] \| None = None)` |
| CliRunner Output Filtering | testing_utilities | opt_in_behaviour_change | testing.py | `def CliRunner.invoke(self, cli: Command, args: str \| cabc.Sequence[str] \| None = None, output_filter: t.Callable[[str], str] \| None = None, **extra)` |

## Readiness assessment

| subsystem | coverage % | mapped tests | public names | doc ratio | classes | churn 12m | readiness | ideation weight | narrative |
|---|---|---|---|---|---|---|---|---|---|
| option_argument_parsing | 95.0 | 802 | 8 | 0.58 | 8 | 1779 | 0.767 | 0.1528 | A strong readiness score of 0.767 reflects an outstanding test safety net, rich extension hooks, and high recent development activity despite moderate API churn. This subsystem is ideal for core parsing features like flag aliases, custom option behaviors, or complex argument constraints. |
| envvar_default_resolution | 93.0 | 831 | 8 | 0.61 | 8 | 1742 | 0.765 | 0.1524 | Supported by an extensive test safety net, strong activity, and flexible extension points, this subsystem achieves a 0.765 readiness score. It is well-matched for feature work involving environment variable prefixes, dynamic default fallbacks, and configuration lookup logic. |
| commands_groups_context | 88.8 | 164 | 21 | 0.61 | 8 | 1848 | 0.764 | 0.1522 | Scoring 0.764 in readiness, this subsystem benefits from high API stability, flexible extension points, and active maintenance across command execution contexts. It suits tasks focused on command routing, context lifecycle hooks, and sub-command group behaviors. |
| help_formatting | 86.9 | 75 | 10 | 0.62 | 10 | 1918 | 0.688 | 0.137 | Excellent extension points and high activity give this subsystem a 0.688 readiness score, though its test safety net is lower than core parsing modules. It is best suited for formatting enhancements, custom help renderers, ANSI styling, and documentation generator features. |
| parameter_types | 93.6 | 177 | 14 | 0.31 | 22 | 762 | 0.677 | 0.1348 | With a solid test safety net and flexible extension points offset by moderate API stability and higher internal coupling, this subsystem achieves a 0.677 readiness score. It is well-suited for feature work around custom parameter types, validation logic, or specialized type conversion helpers. |
| prompts_termui | 79.7 | 807 | 17 | 0.4 | 2 | 1442 | 0.485 | 0.0966 | A low readiness score of 0.485 stems from a weaker test safety net and limited extension points despite high recent activity and decent API stability. It suits isolated terminal user interface tasks such as prompt styling adjustments or progress bar display enhancements. |
| testing_utilities | 95.7 | 44 | 0 | 0.36 | 5 | 393 | 0.445 | 0.0886 | Low maintenance activity and low API stability reduce this subsystem's readiness score to 0.445 despite high code coverage. It is best reserved for adding lightweight test runner helpers or CLI output assertion utilities. |
| shell_completion | 89.9 | 58 | 0 | 0.46 | 6 | 293 | 0.43 | 0.0856 | Scoring 0.430 in readiness, this subsystem suffers from low recent activity, constrained extension points, and a unstable public API surface. It suits targeted completion tasks, such as generating auto-completion scripts for new shell environments. |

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

- `context-aware-help-section-sorting` (help_formatting/new_interaction): **discarded**: reference implementation did not pass click's existing suite within the iteration limit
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
| click-replay-cal-seed7 | profiles/free.yaml | 12 | 5 | 0 | 0 | {} | 442.7 |
| click-replay-final-seed7 | profiles/free.yaml | 12 | 5 | 0 | 0 | {} | 432.9 |
| click-replay-lmc-seed7 | profiles/free.yaml | 12 | 5 | 0 | 0 | {} | 612.8 |
| click-replay-seed7 | profiles/free.yaml | 12 | 5 | 0 | 0 | {} | 416.0 |
| click-seed11 | profiles/free.yaml | 12 | 7 | 7 | 117 | {'gemini-3.5-flash-lite': 116, 'gemini-3.1-flash-lite': 1} | 2657.6 |
| click-seed7 | profiles/free.yaml | 12 | 5 | 5 | 131 | {'gemini-3.5-flash-lite': 129, 'gemini-3.5-flash': 2} | 111.1 |

## Manual fixes

Total manual fixes to generated tasks: **0**. Raw Harbor job outputs are in `evidence/harbor/`.
