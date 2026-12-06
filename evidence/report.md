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
| `click-choice-prefix-matching-cf19179` | parameter_types/opt_in_behaviour_change | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 7 | 2410 | 0.958 (24 mutants) | 264.6 | 14 | 108713/5698 | 0 |
| `click-get-envvar-name-cf19179` | envvar_default_resolution/new_capability | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 5 | 2410 | 0.929 (14 mutants) | 144.5 | 15 | 297867/3998 | 0 |
| `click-group-case-insensitive-cf19179` | commands_groups_context/opt_in_behaviour_change | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 7 | 2411 | 1.0 (18 mutants) | 141.2 | 8 | 183538/740 | 0 |
| `click-pass-root-context-decorator-cf19179` | commands_groups_context/new_capability | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 5 | 2410 | 0.667 (3 mutants) | 183.4 | 17 | 86432/6200 | 0 |
| `click-validate-help-headings-cf19179` | help_formatting/new_rule_or_constraint | [0.0, 0.0, 0.0] | [1.0, 1.0, 1.0] | clean | 6 | 2411 | 1.0 (16 mutants) | 213.3 | 11 | 39568/3356 | 0 |

Mutation threshold is 0.8. Below it (reported, not hidden): `click-pass-root-context-decorator-cf19179` 0.667 on 3 mutants. G4 is advisory and does not block shipping. On very few mutants a low score means the patch has few mutable lines; on many mutants it means the hidden tests leave some changed lines unchecked (often a function the model rewrote in full while changing only part of it).

Models per stage:

- `click-choice-prefix-matching-cf19179`: align=gemini-3.5-flash-lite, arbitrate=gemini-3.5-flash-lite, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash-lite, repair=gemini-3.5-flash-lite, testgen=gemini-3.5-flash-lite
- `click-get-envvar-name-cf19179`: align=gemini-3.5-flash-lite, arbitrate=gemini-3.5-flash-lite, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash-lite, testgen=gemini-3.5-flash-lite
- `click-group-case-insensitive-cf19179`: align=gemini-3.5-flash-lite, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash, testgen=gemma-4-31b-it
- `click-pass-root-context-decorator-cf19179`: align=gemini-3.5-flash-lite, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash-lite, testgen=gemini-3.5-flash-lite
- `click-validate-help-headings-cf19179`: align=gemini-3.5-flash-lite, filter_exists=gemini-3.5-flash-lite, filter_probe=gemini-3.5-flash-lite, implement=gemini-3.5-flash-lite, instruct=gemini-3.5-flash-lite, testgen=gemini-3.5-flash-lite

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
| option_argument_parsing | 95.0 | 802 | 8 | 0.58 | 8 | 1779 | 0.767 | 0.1528 | A strong readiness score of 0.767 reflects an outstanding test safety net, rich extension hooks, and high recent development activity despite moderate API churn. This subsystem is ideal for core parsing features like flag aliases, custom option behaviors, or complex argument constraints. |
| envvar_default_resolution | 93.0 | 831 | 8 | 0.61 | 8 | 1742 | 0.765 | 0.1524 | Supported by an extensive test safety net, strong activity, and flexible extension points, this subsystem achieves a 0.765 readiness score. It is well-matched for feature work involving environment variable prefixes, dynamic default fallbacks, and configuration lookup logic. |
| commands_groups_context | 88.8 | 164 | 21 | 0.61 | 8 | 1848 | 0.764 | 0.1522 | Scoring 0.764 in readiness, this subsystem benefits from high API stability, flexible extension points, and active maintenance across command execution contexts. It suits tasks focused on command routing, context lifecycle hooks, and sub-command group behaviors. |
| help_formatting | 86.9 | 75 | 10 | 0.62 | 10 | 1918 | 0.688 | 0.137 | Excellent extension points and high activity give this subsystem a 0.688 readiness score, though its test safety net is lower than core parsing modules. It is best suited for formatting enhancements, custom help renderers, ANSI styling, and documentation generator features. |
| parameter_types | 93.6 | 177 | 14 | 0.31 | 22 | 762 | 0.677 | 0.1348 | With a solid test safety net and flexible extension points offset by moderate API stability and higher internal coupling, this subsystem achieves a 0.677 readiness score. It is well-suited for feature work around custom parameter types, validation logic, or specialized type conversion helpers. |
| prompts_termui | 79.7 | 807 | 17 | 0.4 | 2 | 1442 | 0.485 | 0.0966 | A low readiness score of 0.485 stems from a weaker test safety net and limited extension points despite high recent activity and decent API stability. It suits isolated terminal user interface tasks such as prompt styling adjustments or progress bar display enhancements. |
| testing_utilities | 95.7 | 44 | 0 | 0.36 | 5 | 393 | 0.445 | 0.0886 | Low maintenance activity and low API stability reduce this subsystem's readiness score to 0.445 despite high code coverage. It is best reserved for adding lightweight test runner helpers or CLI output assertion utilities. |
| shell_completion | 89.9 | 58 | 0 | 0.46 | 6 | 293 | 0.43 | 0.0856 | Scoring 0.430 in readiness, this subsystem suffers from low recent activity, constrained extension points, and a unstable public API surface. It suits targeted completion tasks, such as generating auto-completion scripts for new shell environments. |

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
| click-replay-cal-seed7 | profiles/free.yaml | 12 | 5 | 0 | 0 | {} | 442.7 |
| click-replay-final-seed7 | profiles/free.yaml | 12 | 5 | 0 | 0 | {} | 432.9 |
| click-replay-lmc-seed7 | profiles/free.yaml | 12 | 5 | 0 | 0 | {} | 612.8 |
| click-replay-seed7 | profiles/free.yaml | 12 | 5 | 0 | 0 | {} | 416.0 |
| click-seed11 | profiles/free.yaml | 12 | 7 | 7 | 117 | {'gemini-3.5-flash-lite': 116, 'gemini-3.1-flash-lite': 1} | 2657.6 |
| click-seed7 | profiles/free.yaml | 12 | 5 | 5 | 131 | {'gemini-3.5-flash-lite': 129, 'gemini-3.5-flash': 2} | 111.1 |

## Manual fixes

Total manual fixes to generated tasks: **0**. Raw Harbor job outputs are in `evidence/harbor/`.
