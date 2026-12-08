# Choice Prefix Matching

## Context

CLI developers often provide large sets of choices for options and arguments, which can be tedious for users to type fully. By enabling prefix matching, command-line interfaces become more user-friendly by letting users type an unambiguous prefix instead of the full choice string.

## Required behaviour

1. Choice accepts an optional boolean parameter match_prefix defaulting to False.
2. When match_prefix is False, input values must match a choice exactly.
3. When match_prefix is True and an input value does not match any choice exactly, Choice.convert evaluates normalized choice candidates starting with the normalized input value.
4. When exactly one choice matches the prefix, Choice.convert returns that matched original choice.
5. When multiple choices match the prefix, Choice.convert raises click.BadParameter indicating the value is ambiguous.
6. When no choices match the prefix, Choice.convert raises the standard invalid choice click.BadParameter.
7. Prefix matching respects the case_sensitive parameter configuration.

## Public API

- `click.Choice(choices: cabc.Iterable[_ValueT_co], case_sensitive: bool = True, match_prefix: bool = False)`
  Initialize a Choice parameter type with an optional match_prefix flag to allow prefix matching on convert.

## Errors

- When match_prefix=True and multiple choices match the given prefix, raise click.BadParameter with message 'Error: Invalid value for "<param>": {value!r} is ambiguous ({matches}).'
- When no choices match the input value or prefix, raise click.BadParameter using the existing invalid choice formatting.

## Examples

### Exact match when prefix matching is disabled

```python
import click
from click.testing import CliRunner

@click.command()
@click.option('--color', type=click.Choice(['red', 'green', 'blue']))
def cli(color):
    click.echo(color)

result = CliRunner().invoke(cli, ['--color', 'gr'])
print(result.exit_code)
print(result.output.strip())
```

Expected:

```
2
Usage: cli [OPTIONS]
Try 'cli --help' for help.

Error: Invalid value for '--color': 'gr' is not one of 'red', 'green', 'blue'.
```

### Unambiguous prefix match when enabled

```python
import click
from click.testing import CliRunner

@click.command()
@click.option('--color', type=click.Choice(['red', 'green', 'blue'], match_prefix=True))
def cli(color):
    click.echo(color)

result = CliRunner().invoke(cli, ['--color', 'gr'])
print(result.exit_code)
print(result.output.strip())
```

Expected:

```
0
green
```

### Ambiguous prefix match raises error

```python
import click
from click.testing import CliRunner

@click.command()
@click.option('--color', type=click.Choice(['red', 'green', 'grape', 'blue'], match_prefix=True))
def cli(color):
    click.echo(color)

result = CliRunner().invoke(cli, ['--color', 'gr'])
print(result.exit_code)
print(result.output.strip())
```

Expected:

```
2
Usage: cli [OPTIONS]
Try 'cli --help' for help.

Error: Invalid value for '--color': 'gr' is ambiguous (green, grape).
```

## Acceptance criteria

- AC1: Instantiating Choice with match_prefix=True stores the attribute correctly and info dict includes it if applicable.
- AC2: When match_prefix=False, calling Choice.convert with a prefix instead of an exact choice raises click.BadParameter.
- AC3: When match_prefix=True, calling Choice.convert with a unique prefix returns the corresponding full choice value.
- AC4: When match_prefix=True, calling Choice.convert with an exact match returns that choice directly without ambiguity checks.
- AC5: When match_prefix=True, calling Choice.convert with a prefix matching multiple choices raises click.BadParameter specifying the ambiguous candidates.
- AC6: When match_prefix=True, calling Choice.convert with a string matching no choices raises standard invalid choice click.BadParameter.
- AC7: Prefix matching respects case_sensitive=False by matching lowercased or casefolded inputs correctly.

## Backward compatibility

Fully backward compatible. match_prefix defaults to False, maintaining existing exact matching behavior for all current Choice parameters.
All of click's existing tests must keep passing, and behaviour that this document does not mention must not change.

## Constraints

- The repository is click at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, checked out in `/app`.
- Make all changes inside `src/click/`. Changes anywhere else (including tests) are discarded before grading.
- Do not add third-party dependencies.
- Anything the Public API section names as `click.<name>` must be importable from the top-level `click` package.

## Out of scope

- Automatic shell completion changes beyond existing shell completion behavior.
- Custom prefix matching algorithms or wildcard support.
