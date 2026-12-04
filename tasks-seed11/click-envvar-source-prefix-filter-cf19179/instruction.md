# Environment Variable Source Prefix Filter

## Context

CLI developers using click often enable automatic environment variable prefix matching via auto_envvar_prefix to load configuration. However, broad prefixes can accidentally scoop up unrelated environment variables from the surrounding execution environment. This feature introduces opt-in strict prefix filtering to ensure auto_envvar_prefix only considers environment variables matching specific allowed namespaces or exact structures.

## Required behaviour

1. When strict_envvar_prefix is enabled on Context or Command, environment variable lookup enforces strict prefix matching rules.
2. Existing auto_envvar_prefix behavior remains completely unchanged by default when strict_envvar_prefix is not enabled or set to False.
3. If strict_envvar_prefix is enabled, environment variables lacking the exact normalized prefix structure are ignored rather than raising unexpected parsing issues.
4. Works alongside ParameterSource tracking to properly record when a parameter value is sourced from an environment variable that satisfies the strict prefix constraint.

## Public API

- `click.Context(..., strict_envvar_prefix: bool = False)`
  Adds the strict_envvar_prefix boolean parameter to Context constructor, defaulting to False.
- `click.Command(..., strict_envvar_prefix: bool = False)`
  Adds the strict_envvar_prefix boolean parameter to Command constructor, defaulting to False, and forwards it when making a context.

## Errors

- No new user-facing errors are introduced; non-matching environment variables are silently ignored when strict prefix filtering is active.

## Examples

### Default behavior without strict prefix filtering

```python
import os
import click
from click.testing import CliRunner

os.environ['OTHER_VAR'] = 'val'
@click.command()
@click.option('--other-var', envvar='OTHER_VAR')
def cli(other_var):
    click.echo(other_var)

runner = CliRunner()
result = runner.invoke(cli, auto_envvar_prefix='MYCLI')
print(result.output)
```

Expected:

```
val
```

### Strict prefix filtering ignores unrelated environment variables

```python
import os
import click
from click.testing import CliRunner

os.environ['OTHER_VAR'] = 'val'
@click.command(strict_envvar_prefix=True)
@click.option('--other-var', envvar='OTHER_VAR')
def cli(other_var):
    click.echo(str(other_var))

runner = CliRunner()
result = runner.invoke(cli, auto_envvar_prefix='MYCLI')
print(result.output)
```

Expected:

```
None
```

## Acceptance criteria

- AC1: Context and Command accept the strict_envvar_prefix parameter defaulting to False.
- AC2: When strict_envvar_prefix is False, auto_envvar_prefix successfully loads environment variables defined directly via explicit envvar or auto prefix fallback.
- AC3: When strict_envvar_prefix is True, environment variables that do not match the exact expected prefix structure are ignored.
- AC4: ParameterSource tracking correctly identifies ENVIRONMENT source when a strictly-prefixed environment variable supplies the value.

## Backward compatibility

Fully backward compatible. The strict_envvar_prefix parameter defaults to False, ensuring all existing click applications retain their exact prior behavior.
All of click's existing tests must keep passing, and behaviour that this document does not mention must not change.

## Constraints

- The repository is click at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, checked out in `/app`.
- Make all changes inside `src/click/`. Changes anywhere else (including tests) are discarded before grading.
- Do not add third-party dependencies.
- Anything the Public API section names as `click.<name>` must be importable from the top-level `click` package.

## Out of scope

- Custom regex pattern matching for prefix filtering.
- Changes to how manually supplied envvar arguments on individual Option parameters behave.
