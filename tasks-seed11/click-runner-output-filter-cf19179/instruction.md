# CliRunner Output Filtering

## Context

CLI developers often need to write assertions against command output that contains dynamic information like timestamps, request IDs, or temporary file paths. This feature introduces an output filtering mechanism to CliRunner.invoke that transforms captured streams before storing them in the Result object, enabling stable and robust test assertions.

## Required behaviour

1. CliRunner.invoke accepts an optional output_filter parameter that is a callable taking a single string argument and returning a string.
2. When output_filter is provided, the captured stdout, stderr, and output strings are transformed by the callable after capture finishes but before the Result object is instantiated.
3. If output_filter is None, no transformation is applied and captured output remains unmodified.
4. The transformed output is stored in Result.stdout, Result.stderr, and Result.output respectively.
5. The output filter does not affect the command exit code, return value, or raised exceptions.

## Public API

- `click.testing.CliRunner.invoke(self, cli: Command, args: str | cabc.Sequence[str] | None = None, input: str | bytes | t.IO[t.Any] | None = None, env: cabc.Mapping[str, str | None] | None = None, catch_exceptions: bool | None = None, color: bool = False, output_filter: t.Callable[[str], str] | None = None, **extra: t.Any) -> Result`
  Invokes a command in an isolated environment and applies an optional output_filter callable to the captured output strings before returning the Result object.

## Errors

- If the output_filter callable raises an exception, the exception propagates normally out of invoke unless catch_exceptions handles command execution errors (though filter errors occur during post-processing and are not caught by catch_exceptions).

## Examples

### Filtering Timestamps from Output

```python
import click
from click.testing import CliRunner
import re

@click.command()
def cli():
    click.echo("[2026-03-30 10:00:00] Hello World")

runner = CliRunner()
filter_fn = lambda s: re.sub(r'\[.*?\]', '[TIMESTAMP]', s)
result = runner.invoke(cli, output_filter=filter_fn)
print(result.stdout)
```

Expected:

```
[TIMESTAMP] Hello World
```

### Default Behavior with No Filter

```python
import click
from click.testing import CliRunner

@click.command()
def cli():
    click.echo("Static Output")

runner = CliRunner()
result = runner.invoke(cli)
print(result.stdout)
```

Expected:

```
Static Output
```

## Acceptance criteria

- AC1: When output_filter is None, Result.stdout matches the raw captured standard output without modification.
- AC2: When output_filter is a custom callable, Result.stdout receives the return value of calling the callable with the raw captured standard output string.
- AC3: When output_filter is provided, Result.stderr receives the return value of calling the callable with the raw captured standard error string.
- AC4: When output_filter is provided, Result.output receives the return value of calling the callable with the raw captured combined output string.
- AC5: Providing an output_filter does not alter the command exit code or return value stored on the Result object.

## Backward compatibility

Existing usages of CliRunner.invoke without the output_filter parameter remain fully unchanged as the parameter defaults to None.
All of click's existing tests must keep passing, and behaviour that this document does not mention must not change.

## Constraints

- The repository is click at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, checked out in `/app`.
- Make all changes inside `src/click/`. Changes anywhere else (including tests) are discarded before grading.
- Do not add third-party dependencies.
- Anything the Public API section names as `click.<name>` must be importable from the top-level `click` package.

## Out of scope

- Applying different filter functions independently to stdout, stderr, and combined output.
- Asynchronous or non-blocking output filtering during stream writing.
