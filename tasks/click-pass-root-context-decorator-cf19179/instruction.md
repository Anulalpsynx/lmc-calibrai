# Pass Root Context Decorator

## Context

CLI developers using click often build deeply nested command groups where subcommands need to inspect or modify top-level application state stored on the root context. Currently, developers must manually traverse parent contexts or pass state down explicitly through intermediate callbacks, adding unnecessary boilerplate. The @pass_root_context decorator solves this by directly injecting the root Context object into any command callback.

## Required behaviour

1. Provide a new decorator @click.pass_root_context that wraps a function and injects the root Context object, retrieved via Context.find_root(), as the first positional argument when invoked.
2. Retrieve the active context using click.get_current_context() internally, identical to @pass_context.
3. Raise a RuntimeError if invoked outside of an active Click context stack, matching the behavior of @pass_context.
4. Support composition with other parameter decorators such as @click.option and @click.argument across arbitrary command nesting depth.

## Public API

- `def pass_root_context(f: t.Callable[te.Concatenate[Context, P], R]) -> t.Callable[P, R]`
  Marks a callback as wanting to receive the root context object (retrieved via Context.find_root()) as its first argument.

## Errors

- Raises RuntimeError with the message matching click.get_current_context() behavior if called outside of an active Click context stack.

## Examples

### Accessing root context in a deeply nested subcommand

```python
import click.testing
import click

@click.group()
@click.option('--debug/--no-debug', default=False)
@click.pass_context
def cli(ctx, debug):
    ctx.ensure_object(dict)
    ctx.obj['debug'] = debug

@cli.group()
def sub():
    pass

@sub.command()
@click.pass_root_context
def deep(root_ctx):
    click.echo(f"Debug is {root_ctx.obj['debug']}")

runner = click.testing.CliRunner()
result = runner.invoke(cli, ['--debug', 'sub', 'deep'])
print(result.output)
```

Expected:

```
Debug is True
```

### Combining pass_root_context with options

```python
import click.testing
import click

@click.group()
@click.option('--env', default='production')
@click.pass_context
def cli(ctx, env):
    ctx.ensure_object(dict)
    ctx.obj['env'] = env

@cli.command()
@click.option('--name', required=True)
@click.pass_root_context
def deploy(root_ctx, name):
    click.echo(f"Deploying {name} to {root_ctx.obj['env']}")

runner = click.testing.CliRunner()
result = runner.invoke(cli, ['--env', 'staging', 'deploy', '--name', 'api'])
print(result.output)
```

Expected:

```
Deploying api to staging
```

### Invoking pass_root_context outside context raises RuntimeError

```python
import click

@click.pass_root_context
def standalone(ctx):
    pass

try:
    standalone()
except RuntimeError as e:
    print(type(e).__name__)
```

Expected:

```
RuntimeError
```

## Acceptance criteria

- AC1: @click.pass_root_context injects the root Context object as the first positional argument to the decorated callback.
- AC2: The injected context is identical to calling ctx.find_root() on the current active context.
- AC3: Calling a function decorated with @click.pass_root_context outside of any active click context raises a RuntimeError.
- AC4: @click.pass_root_context can be combined freely with @click.option and @click.argument decorators without altering parameter evaluation order or injection positions.
- AC5: @click.pass_root_context works identically across single-level commands and arbitrarily nested command groups.

## Backward compatibility

The feature is purely additive, introducing a new decorator @click.pass_root_context and leaving all existing decorators, behaviors, and APIs completely unchanged.
All of click's existing tests must keep passing, and behaviour that this document does not mention must not change.

## Constraints

- The repository is click at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, checked out in `/app`.
- Make all changes inside `src/click/`. Changes anywhere else (including tests) are discarded before grading.
- Do not add third-party dependencies.
- Anything the Public API section names as `click.<name>` must be importable from the top-level `click` package.

## Out of scope

- Automatic creation or persistence of context objects beyond existing click framework capabilities.
- Modifications to Context.find_root() or other core context traversal methods.
