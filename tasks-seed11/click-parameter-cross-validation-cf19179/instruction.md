# Parameter Cross-Validation Constraint

## Context

CLI developers frequently need to enforce complex dependency rules and validation constraints between multiple parameters, such as ensuring mutually exclusive options or conditionally required parameters. Implementing these checks manually inside command callbacks or individual parameter custom types leads to repetitive boilerplate code and delayed error feedback. This feature allows developers to declare parameter dependencies and exclusion rules directly on parameters, providing precise validation errors before any command callback execution occurs.

## Required behaviour

1. Parameters accept a mutually_exclusive_with sequence parameter containing names of other parameters that cannot be provided simultaneously.
2. Parameters accept a required_with sequence parameter containing names of other parameters that must also be provided when the primary parameter is present.
3. Cross-validation constraints are evaluated after all individual parameters have successfully finished parsing, converting, and populating their values from command line arguments, environment variables, or defaults.
4. If a parameter is provided and violates a mutually_exclusive_with constraint, a click.BadParameter exception is raised.
5. If a parameter is provided and violates a required_with constraint, a click.MissingParameter or click.BadParameter exception is raised indicating the missing dependency.
6. Constraints inspect parameter sources using ParameterSource to correctly distinguish between explicitly provided user values and default fallbacks.

## Public API

- `click.Parameter(..., mutually_exclusive_with: cabc.Sequence[str] | None = None, required_with: cabc.Sequence[str] | None = None)`
  Add mutually_exclusive_with and required_with sequence parameters to the base Parameter constructor.
- `click.Option(..., mutually_exclusive_with: cabc.Sequence[str] | None = None, required_with: cabc.Sequence[str] | None = None)`
  Accept mutually_exclusive_with and required_with on Option parameters.
- `click.Argument(..., mutually_exclusive_with: cabc.Sequence[str] | None = None, required_with: cabc.Sequence[str] | None = None)`
  Accept mutually_exclusive_with and required_with on Argument parameters.

## Errors

- click.BadParameter is raised when mutually exclusive parameters are provided together, with an error message indicating mutual exclusivity.
- click.MissingParameter or click.BadParameter is raised when a required_with dependency is absent when the parent parameter is provided.

## Examples

### Mutually Exclusive Options

```python
import click

@click.command()
@click.option('--foo', mutually_exclusive_with=['bar'])
@click.option('--bar')
def cli(foo, bar):
    pass

if __name__ == '__main__':
    cli(['--foo', '1', '--bar', '2'], standalone_mode=False)
```

Expected:

```
click.exceptions.BadParameter: Error: Parameter '--foo' is mutually exclusive with '--bar'.
```

### Conditionally Required Options

```python
import click

@click.command()
@click.option('--username', required_with=['password'])
@click.option('--password')
def cli(username, password):
    pass

if __name__ == '__main__':
    cli(['--username', 'admin'], standalone_mode=False)
```

Expected:

```
click.exceptions.MissingParameter: Error: Parameter '--username' requires '--password' to be provided.
```

## Acceptance criteria

- AC1: Passing both options configured in a mutually_exclusive_with relationship raises a click.BadParameter exception.
- AC2: Passing only one of the mutually exclusive options parses successfully without raising an error.
- AC3: Passing the primary option without its required_with dependency raises a missing parameter or bad parameter exception.
- AC4: Passing both the primary option and its required_with dependency parses successfully.
- AC5: Unprovided parameters with constraints that are not active do not trigger validation errors.
- AC6: Validation correctly respects parameter sources, ignoring fallback default values unless explicitly provided.

## Backward compatibility

Fully backward-compatible. Existing parameters without mutually_exclusive_with or required_with constraints retain their exact default behavior.
All of click's existing tests must keep passing, and behaviour that this document does not mention must not change.

## Constraints

- The repository is click at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, checked out in `/app`.
- Make all changes inside `src/click/`. Changes anywhere else (including tests) are discarded before grading.
- Do not add third-party dependencies.
- Anything the Public API section names as `click.<name>` must be importable from the top-level `click` package.

## Out of scope

- Complex boolean logic expressions or conditional expressions for dependencies beyond simple lists.
- Cross-command validation constraints.
