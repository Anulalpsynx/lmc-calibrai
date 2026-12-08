# Choice Parameter Type Aliases

## Context

Command line developers often need to support shorthand notations or legacy names for configuration choices without changing the canonical internal representation returned by click. By providing an alias mapping directly on click.Choice, developers can seamlessly map alternative input strings to their canonical choice values. This reduces user friction and maintains clean downstream code that always receives expected canonical values.

## Required behaviour

1. click.Choice accepts an optional aliases mapping where keys are alias strings and values are target canonical choice strings.
2. During Choice initialization, every target value specified in the aliases mapping must be present within the provided choices iterable, otherwise a ValueError is raised.
3. When Choice.convert processes an input string matching an alias key, it successfully resolves and returns the corresponding canonical choice value.
4. Alias lookup respects the case_sensitive setting of the Choice instance, ensuring case-insensitive matching when case_sensitive is False and strict matching when True.
5. Choice.get_invalid_choice_message, help text formatting, and choices metadata continue to display only canonical choices rather than aliases.

## Public API

- `click.Choice(choices: cabc.Iterable[_ValueT_co], case_sensitive: bool = True, aliases: cabc.Mapping[str, _ValueT_co] | None = None)`
  Initializes a Choice parameter type with an optional mapping of alias strings to canonical choice values.

## Errors

- ValueError: Raised during Choice.__init__ when an alias maps to a target value that is not present in the choices iterable.
- click.BadParameter: Raised during Choice.convert when an input value does not match any canonical choice or valid alias, showing standard choice error messages.

## Examples

### Basic Alias Mapping

```python
import click
from click.testing import CliRunner

@click.command()
@click.option('--format', type=click.Choice(['json', 'yaml'], aliases={'yml': 'yaml', 'j': 'json'}))
def cli(format):
    click.echo(f'Selected: {format}')

runner = CliRunner()
result = runner.invoke(cli, ['--format', 'yml'])
print(result.output.strip())
```

Expected:

```
Selected: yaml
```

### Invalid Alias Target Error

```python
import click
try:
    click.Choice(['yaml'], aliases={'yml': 'xml'})
except ValueError as e:
    print(e)
```

Expected:

```
Alias target 'xml' is not one of the choices.
```

### Case Insensitive Aliases

```python
import click
from click.testing import CliRunner

@click.command()
@click.option('--mode', type=click.Choice(['development', 'production'], case_sensitive=False, aliases={'dev': 'development'}))
def cli(mode):
    click.echo(f'Mode: {mode}')

runner = CliRunner()
result = runner.invoke(cli, ['--mode', 'DEV'])
print(result.output.strip())
```

Expected:

```
Mode: development
```

## Acceptance criteria

- AC1: Instantiating click.Choice with an aliases dictionary mapping valid choices succeeds when all target values exist in choices.
- AC2: Instantiating click.Choice with an alias pointing to a target value absent from choices raises a ValueError.
- AC3: Invoking convert with a matching alias key returns the corresponding canonical choice value.
- AC4: When case_sensitive is False, alias resolution matches input strings case-insensitively.
- AC5: When case_sensitive is True, alias resolution requires strict case matching of the alias key.
- AC6: Shell completion and help text messages list only canonical choice values without including aliases.

## Backward compatibility

Fully backward compatible. When aliases is omitted or set to None, click.Choice behaves identically to previous versions.
All of click's existing tests must keep passing, and behaviour that this document does not mention must not change.

## Constraints

- The repository is click at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, checked out in `/app`.
- Make all changes inside `src/click/`. Changes anywhere else (including tests) are discarded before grading.
- Do not add third-party dependencies.
- Anything the Public API section names as `click.<name>` must be importable from the top-level `click` package.

## Out of scope

- Automatic generation of auto-shorthand or prefix-based aliases without explicit mapping definitions.
- Displaying aliases in help output or error messages.
