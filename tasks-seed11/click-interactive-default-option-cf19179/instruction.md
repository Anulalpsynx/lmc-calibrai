# Interactive Default Value Resolver Option

## Context

Command-line interface developers frequently want to offer a guided experience where users are prompted interactively for missing option values without writing manual callback logic. This feature adds an `interactive` parameter to `Option` to automate prompt fallback when options are omitted from the command line, environment variables, and default maps.

## Required behaviour

1. When `interactive=True` is set on an `Option`, and the option value is missing from command line arguments, environment variables, and default_map, click prompts the user using `click.prompt` with the option's help or name as the prompt text.
2. The prompted value goes through normal type conversion and validation as if passed via the command line.
3. If input is aborted, such as via EOF or Ctrl+C, click handles it through standard abort mechanisms.
4. Interactive prompting does not trigger if any default value other than undefined is already present unless explicitly requested.
5. When `prompt_message` is provided along with `interactive=True`, that string is used as the prompt text instead of the option's help or name.

## Public API

- `click.Option(..., interactive: bool = False, prompt_message: str | None = None)`
  Adds interactive prompting parameters to Option to support fallback prompting when values are missing.

## Errors

- Type conversion failures during interactive prompting raise click.BadParameter with exact formatting conventions matching standard option validation errors.
- Aborted interactive inputs raise click.Abort, resulting in exit code 1 and standard abort output when handled by click run execution.

## Examples

### Basic Interactive Option Prompting

```python
import click

@click.command()
@click.option('--name', interactive=True, help='Your name')
def cli(name):
    click.echo(f'Hello {name}!')

from click.testing import CliRunner
runner = CliRunner()
result = runner.invoke(cli, input='Alice\n')
print(result.output)
```

Expected:

```
Your name: Alice
Hello Alice!
```

### Interactive Option Skipped When Provided

```python
import click

@click.command()
@click.option('--name', interactive=True, help='Your name')
def cli(name):
    click.echo(f'Hello {name}!')

from click.testing import CliRunner
runner = CliRunner()
result = runner.invoke(cli, ['--name', 'Bob'])
print(result.output)
```

Expected:

```
Hello Bob!
```

## Acceptance criteria

- AC1: When `interactive=True` is set and the option is omitted, `click.prompt` is invoked and the entered value is parsed and assigned.
- AC2: When `interactive=True` is set but a command-line argument is supplied, prompting does not occur.
- AC3: When `interactive=True` is set and an environment variable supplies the value, prompting does not occur.
- AC4: When `interactive=True` is set and `default_map` supplies the value, prompting does not occur.
- AC5: When `interactive=True` and a parameter default is configured on the option, prompting does not occur unless the default is undefined.
- AC6: When `prompt_message` is specified alongside `interactive=True`, the custom message is passed to `click.prompt`.
- AC7: Invalid user input during interactive prompting raises a validation error conforming to click standards.

## Backward compatibility

Existing options without `interactive=True` retain their exact default behavior, ensuring complete backward compatibility.
All of click's existing tests must keep passing, and behaviour that this document does not mention must not change.

## Constraints

- The repository is click at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, checked out in `/app`.
- Make all changes inside `src/click/`. Changes anywhere else (including tests) are discarded before grading.
- Do not add third-party dependencies.
- Anything the Public API section names as `click.<name>` must be importable from the top-level `click` package.

## Out of scope

- Interactive prompting for positional arguments.
- Multi-value or flag option interactive collection customization beyond standard click.prompt capabilities.
