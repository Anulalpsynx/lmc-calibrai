# Evidence report: LMC CalibrAI

- Repository: https://github.com/pallets/click at tag `8.5.1` = `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- Upstream `main` checked for overlap: `08b803cf32ceb2ae6a772c62d5da42757a897d44` (28 commits after base)
- Profile: `profiles/free.yaml`, seed 7, usage cap 300 model calls per run
- Baseline: 2410 tests pass in all 3 Docker runs; excluded: 24 test_echo_via_pager[*less*] cases fail in every run because the pinned image has no `less` binary (the image is built without apt so builds need no network). Excluded from pass_to_pass.

## Funnel

| stage | count |
|---|---|
| candidates sampled | 12 |
| rejected/held by filter (b) already supported at base | 4 |
| passed filters | 8 |
| selected for build | 8 |
| build attempted | 8 |
| packaged | 5 |
| G0 lint | 5 |
| G1 nop | 5 |
| G2 oracle | 5 |
| G3 repeat | 5 |
| shipped | 5 |

## Tasks

| task | cell | nop (x3) | oracle (x3) | lint | F2P | P2P | mutation score | runtime s | model calls | tokens in/out | manual fixes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `click-choice-prefix-matching-cf19179` | parameter_types/opt_in_behaviour_change | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 8 | 2415 | 0.958 (24 mutants) | 392.9 | 14 | 108713/5698 | 0 |
| `click-get-envvar-name-cf19179` | envvar_default_resolution/new_capability | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 5 | 2414 | 1.0 (13 mutants) | 343.1 | 15 | 297867/3998 | 0 |
| `click-group-case-insensitive-cf19179` | commands_groups_context/opt_in_behaviour_change | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 7 | 2415 | 1.0 (18 mutants) | 361.5 | 8 | 183538/740 | 0 |
| `click-pass-root-context-decorator-cf19179` | commands_groups_context/new_capability | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 6 | 2415 | 1.0 (2 mutants) | 170.0 | 17 | 86432/6200 | 0 |
| `click-validate-help-headings-cf19179` | help_formatting/new_rule_or_constraint | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 6 | 2412 | 1.0 (16 mutants) | 362.7 | 11 | 39568/3356 | 0 |

G4 blocks shipping: every shipped task reaches mutation score >= 0.8 (up to 4 test-repair rounds; candidates that never reach it are discarded and listed below). Docstring changes are not generated as mutants (they cannot change behaviour).

### Backward compatibility, review hardening and spec examples (G6)

Backward-compatibility tests pass on the base commit and on the reference, so they are part of pass_to_pass: an implementation that changes click's default behaviour scores 0.0. G6 runs every spec example against the reference.

| task | backward-compat tests | review-hardening tests | examples run | corrected | dropped | unverified | G4 repair rounds |
|---|---|---|---|---|---|---|---|
| `click-choice-prefix-matching-cf19179` | 5 | 1 | 3 | 2 | 0 | 0 | 0 |
| `click-get-envvar-name-cf19179` | 4 | 0 | 4 | 0 | 0 | 0 | 0 |
| `click-group-case-insensitive-cf19179` | 4 | 0 | 3 | 2 | 0 | 0 | 0 |
| `click-pass-root-context-decorator-cf19179` | 5 | 1 | 3 | 0 | 0 | 0 | 0 |
| `click-validate-help-headings-cf19179` | 1 | 0 | 4 | 0 | 1 | 0 | 0 |

Models per stage:

- `click-choice-prefix-matching-cf19179`: align=gemini-3.5-flash-lite, arbitrate=gemini-3.5-flash-lite, backcompat=gemini-3.5-flash, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash-lite, repair=gemini-3.5-flash-lite, testgen=gemini-3.5-flash-lite
- `click-get-envvar-name-cf19179`: align=gemini-3.5-flash-lite, arbitrate=gemini-3.5-flash-lite, backcompat=gemini-3.5-flash, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash-lite, testgen=gemini-3.5-flash-lite
- `click-group-case-insensitive-cf19179`: align=gemini-3.5-flash-lite, backcompat=gemini-3.5-flash, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash, testgen=gemma-4-31b-it
- `click-pass-root-context-decorator-cf19179`: align=gemini-3.5-flash-lite, backcompat=gemini-3.5-flash, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash-lite, testgen=gemini-3.5-flash-lite
- `click-validate-help-headings-cf19179`: align=gemini-3.5-flash-lite, backcompat=gemini-3.5-flash, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash-lite, testgen=gemini-3.5-flash-lite

## Variation matrix

| task | subsystem | change kind | touched modules | API surface |
|---|---|---|---|---|
| Choice Prefix Matching | parameter_types | opt_in_behaviour_change | types.py | `class Choice(ParamType[_ValueT_co], t.Generic[_ValueT_co]): def __init__(self, choices: cabc.Iterable[_ValueT_co], case_sensitive: bool = True, match_prefix: bool = False) -> None` |
| Parameter Envvar Name Resolution | envvar_default_resolution | new_capability | core.py, __init__.py | `def get_envvar_name(param: Parameter, ctx: Context \| None = None) -> list[str]` |
| Case-insensitive Subcommand Resolution for Command Groups | commands_groups_context | opt_in_behaviour_change | core.py, decorators.py | `Group.__init__(name: str \| None = None, commands: cabc.Mapping[str, Command] \| cabc.Sequence[Command] \| None = None, case_sensitive: bool = True, **attrs: t.Any) -> None; group(name: str \| None = None` |
| Pass Root Context Decorator | commands_groups_context | new_capability | decorators.py, __init__.py | `pass_root_context(f: t.Callable[te.Concatenate[Context, P], R]) -> t.Callable[P, R]` |
| Validate Single-Line Non-Empty Section Headings in HelpFormatter | help_formatting | new_rule_or_constraint | formatting.py | `HelpFormatter.write_heading(heading: str) -> None; HelpFormatter.section(name: str) -> cabc.Generator[None]` |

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

- [0] **Case-insensitive Subcommand Resolution for Command Groups** (commands_groups_context/opt_in_behaviour_change): selected. 
- [1] **Pass Root Context Decorator** (commands_groups_context/new_capability): selected. 
- [2] **IPAddress Parameter Type for IPv4/IPv6 Validation** (parameter_types/new_capability): selected. 
- [3] **Ignore Empty Environment Variables Option and Context Setting** (envvar_default_resolution/opt_in_behaviour_change): rejected. b: already supported at base (probe output already contains 'val=fallback_default': val=fallback_default)
- [4] **Choice Token Normalization Interaction** (parameter_types/new_interaction): rejected. b: already supported at base (Choice already implements this behavior in `normalize_choice`:
```python
    def normalize_choice(self, choice: object, ctx: Context | None) -> str:
        normed_value = choice.name if isinstance(choice, enum.Enum) else str(choice)

        if ctx is not None and ctx.token_normalize_func is not No)
- [5] **Parameter Envvar Name Resolution** (envvar_default_resolution/new_capability): selected. 
- [6] **Prompt and Confirm Context Color Integration** (prompts_termui/new_interaction): selected. 
- [7] **Choice Prefix Matching** (parameter_types/opt_in_behaviour_change): selected. 
- [8] **Validate Single-Line Non-Empty Section Headings in HelpFormatter** (help_formatting/new_rule_or_constraint): selected. 
- [9] **Display Required Flag in Option Help Output** (help_formatting/opt_in_behaviour_change): rejected. b: already supported at base (probe output already contains '[required]': Usage: cli [OPTIONS]

Options:
  --key TEXT  The API key.  [required]
  --help      Show this message and exit.)
- [10] **Validate Environment Variable Key Names in CliRunner** (testing_utilities/new_rule_or_constraint): rejected. b: already supported at base (def make_env(
        self, overrides: cabc.Mapping[str, str | None] | None = None
    ) -> cabc.Mapping[str, str | None]:
        """Returns the environment overrides for invoking a script."""
        rv = dict(self.env)
        if overrides:
            rv.update(overrides)
        return rv
...)
- [11] **Custom Environment Variable Delimiter for Multi-Value Options** (option_argument_parsing/new_interaction): selected. 

## Failure cases and discards

- `ip-address-param-type` (parameter_types/new_capability): **discarded**: reference implementation did not pass click's existing suite within the iteration limit
- `option-envvar-split-delimiter` (option_argument_parsing/new_interaction): **discarded**: G5: 5 of 7 acceptance criteria have no passing test (['AC1', 'AC2', 'AC3', 'AC4', 'AC5'])
- `prompt-confirm-context-color` (prompts_termui/new_interaction): **discarded**: too few fail-to-pass tests after repair (2 < 4)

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
