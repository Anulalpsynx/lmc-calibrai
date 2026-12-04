# Parameter Envvar Name Resolution

## Context

Command-line tools often need to inspect or document which environment variables are bound to their options and arguments. Without a centralized lookup function, developers have to duplicate the internal rules for resolving environment variable names across different utility functions. This feature introduces a public function to inspect the bound environment variable names for any parameter under a given context.

## Required behaviour

1. Provide a public function get_envvar_name(param, ctx=None) that returns a list of environment variable names inspected for a parameter value.
2. If param.envvar is set as a single string, return a list containing that string.
3. If param.envvar is set as a sequence of strings, return a list containing all strings in that sequence.
4. If param.envvar is None and ctx is provided with a non-None auto_envvar_prefix and param.name is not None, return a list containing the string formed by joining auto_envvar_prefix and the upper case of param.name with an underscore.
5. If no explicit or automatic environment variable name applies, return an empty list.

## Public API

- `click.get_envvar_name(param: Parameter, ctx: Context | None = None) -> list[str]`
  Returns a list of environment variable names that Click inspects for the given parameter under the specified context.

## Examples

### Explicit string environment variable

```python
import click

@click.command()
@click.option("--count", envvar="MY_COUNT")
def cli(count):
    pass

param = cli.params[0]
print(click.get_envvar_name(param))
```

Expected:

```
['MY_COUNT']
```

### Automatic environment variable prefix from context

```python
import click

@click.command()
@click.option("--port")
def cli(port):
    pass

ctx = click.Context(cli, auto_envvar_prefix="MYAPP")
param = cli.params[0]
print(click.get_envvar_name(param, ctx))
```

Expected:

```
['MYAPP_PORT']
```

### Sequence of environment variables

```python
import click

@click.command()
@click.option("--mode", envvar=["MY_MODE_A", "MY_MODE_B"])
def cli(mode):
    pass

param = cli.params[0]
print(click.get_envvar_name(param))
```

Expected:

```
['MY_MODE_A', 'MY_MODE_B']
```

### No environment variable bound

```python
import click

@click.command()
@click.option("--debug")
def cli(debug):
    pass

param = cli.params[0]
print(click.get_envvar_name(param))
```

Expected:

```
[]
```

## Acceptance criteria

- AC1: Calling click.get_envvar_name with a parameter whose envvar attribute is a string returns a single-item list containing that string.
- AC2: Calling click.get_envvar_name with a parameter whose envvar attribute is a sequence of strings returns a list of all those strings in order.
- AC3: Calling click.get_envvar_name with a parameter whose envvar is None, in the presence of a context with auto_envvar_prefix and a parameter with a name, returns the constructed prefix combination string.
- AC4: Calling click.get_envvar_name with a parameter that has no explicit envvar and no context auto_envvar_prefix returns an empty list.
- AC5: Calling click.get_envvar_name with a parameter that has no explicit envvar and a context where auto_envvar_prefix is None returns an empty list.
- AC6: Calling click.get_envvar_name with a parameter whose name is None returns an empty list even if context auto_envvar_prefix is set.

## Backward compatibility

The feature is purely additive, introducing a new public function without modifying existing signatures, default behaviours, or return values of current functions.
All of click's existing tests must keep passing, and behaviour that this document does not mention must not change.

## Constraints

- The repository is click at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, checked out in `/app`.
- Make all changes inside `src/click/`. Changes anywhere else (including tests) are discarded before grading.
- Do not add third-party dependencies.
- Anything the Public API section names as `click.<name>` must be importable from the top-level `click` package.

## Out of scope

- Reading actual values from the operating system environment variables.
- Modifying how parameters parse command-line arguments or defaults.
