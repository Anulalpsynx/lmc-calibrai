# Contextual Default Providers

## Context

CLI developers often need option defaults that depend on runtime context, such as environment objects, user configurations, or nested command states. Allowing option defaults to be callables receiving the Context object eliminates the need for hardcoded values or awkward post-parsing overrides.

## Required behaviour

1. Accept a callable for the default parameter of an Option which receives the current Context object as its sole argument.
2. Evaluate the default provider callable during parameter parsing only when no value is provided via command-line arguments or environment variables.
3. Allow the default provider callable to access context state including Context.obj, Context.meta, and parent contexts.
4. Ensure default_map takes precedence over the contextual default provider, so the callable is not invoked if default_map specifies a value for the parameter.
5. Treat exceptions raised by the default provider callable as parameter parsing errors, propagating them as BadParameter errors.

## Public API

- `click.Option(..., default: t.Any | t.Callable[[Context], t.Any] = None)`
  Updated Option constructor accepting a callable that takes a Context object to compute a dynamic default value.

## Errors

- If the default provider callable raises an exception, it is caught and raised as a click.BadParameter or wrapped appropriately, resulting in 'Error: <message>' with exit code 2 when run via CliRunner.

## Examples

### Using Context Object to Provide Default

```python
import click.testing
import click

@click.command()
@click.option('--user', default=lambda ctx: ctx.obj.get('default_user', 'guest'))
@click.pass_context
def cli(ctx, user):
    click.echo(f'User: {user}')

runner = click.testing.CliRunner()
result = runner.invoke(cli, obj={'default_user': 'admin'})
print(result.output)
```

Expected:

```
User: admin
```

### Default Map Precedence over Contextual Default

```python
import click.testing
import click

@click.command()
@click.option('--port', default=lambda ctx: 8080)
@click.pass_context
def cli(ctx, port):
    click.echo(f'Port: {port}')

runner = click.testing.CliRunner()
result = runner.invoke(cli, default_map={'port': 9000})
print(result.output)
```

Expected:

```
Port: 9000
```

## Acceptance criteria

- AC1: An option with a callable default correctly invokes the callable passing the current Context object and uses its return value when no CLI argument or envvar is present.
- AC2: If a CLI argument is explicitly provided, the default provider callable is not invoked.
- AC3: If an environment variable provides a value, the default provider callable is not invoked.
- AC4: If default_map specifies a value for the option, it takes precedence and the default provider callable is not invoked.
- AC5: If the default provider callable raises an exception, click catches it and exits with error code 2, outputting the error message.

## Backward compatibility

Fully backward compatible. Static default values and existing option behaviors remain completely unchanged.
All of click's existing tests must keep passing, and behaviour that this document does not mention must not change.

## Constraints

- The repository is click at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, checked out in `/app`.
- Make all changes inside `src/click/`. Changes anywhere else (including tests) are discarded before grading.
- Do not add third-party dependencies.
- Anything the Public API section names as `click.<name>` must be importable from the top-level `click` package.

## Out of scope

- Supporting contextual defaults for arguments.
- Async default provider callables.
