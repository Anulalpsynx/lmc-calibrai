# Case-insensitive Subcommand Resolution for Command Groups

## Context

CLI users frequently type subcommands with incorrect casing, resulting in command-not-found errors. Adding optional case-insensitive subcommand matching to command groups improves user experience by forgiving casing variations. Developers can opt into this behavior per command group while preserving exact case matching by default.

## Required behaviour

1. Group.__init__ accepts a case_sensitive boolean parameter defaulting to True, which is stored as the case_sensitive attribute on the Group instance.
2. The @click.group decorator accepts a case_sensitive boolean parameter defaulting to True, forwarding it to the Group constructor.
3. When case_sensitive is True (default), Group.get_command resolves subcommands using exact case matching only.
4. When case_sensitive is False, Group.get_command first attempts an exact case match for the subcommand name.
5. When case_sensitive is False and no exact case match exists, Group.get_command searches registered subcommands for any name matching cmd_name case-insensitively.
6. If exactly one registered subcommand matches case-insensitively, Group.get_command returns that Command instance.
7. If multiple registered subcommands match case-insensitively and no exact case match exists, Group.get_command raises a click.UsageError.
8. Group.list_commands returns registered subcommand names in their original registered casing regardless of case_sensitive setting.
9. Case sensitivity settings operate independently per Group instance in nested group hierarchies and subcommand chains.

## Public API

- `click.Group(..., case_sensitive: bool = True)`
  Group constructor accepts optional boolean parameter case_sensitive (default True).
- `click.group(..., case_sensitive: bool = True)`
  group decorator accepts optional boolean parameter case_sensitive (default True).
- `click.Group.case_sensitive: bool`
  Public instance attribute indicating whether subcommand matching is case-sensitive.

## Errors

- click.UsageError: Raised by Group.get_command when case_sensitive=False and multiple registered subcommands match cmd_name case-insensitively without an exact match. The exception message text is exact: "Subcommand '<cmd_name>' is ambiguous. Possible matches: <matches>", where matches are the registered subcommand names sorted alphabetically and joined by ', '. When run via CliRunner or CLI entry point, this displays as "Error: Subcommand '<cmd_name>' is ambiguous. Possible matches: <matches>" with exit code 2.

## Examples

### Basic Case-Insensitive Subcommand Invocation

```python
import click
from click.testing import CliRunner

@click.group(case_sensitive=False)
def cli():
    pass

@cli.command()
def status():
    click.echo("System status ok")

runner = CliRunner()
result = runner.invoke(cli, ["STATUS"])
print(result.output.strip())
print(f"Exit code: {result.exit_code}")
```

Expected:

```
System status ok
Exit code: 0
```

### Exact Match Priority and Ambiguous Match Error

```python
import click
from click.testing import CliRunner

grp = click.Group(case_sensitive=False)

@click.command()
def build_lower():
    click.echo("lower build")

@click.command()
def build_upper():
    click.echo("upper build")

grp.add_command(build_lower, name="build")
grp.add_command(build_upper, name="BUILD")

runner = CliRunner()

# Exact match invokes exact subcommand
res1 = runner.invoke(grp, ["build"])
print(f"Exact: {res1.output.strip()}")

# Mixed case match causes ambiguous error because 'Build' matches both 'BUILD' and 'build'
res2 = runner.invoke(grp, ["Build"])
print(f"Ambiguous output: {res2.output.strip()}")
print(f"Ambiguous exit: {res2.exit_code}")
```

Expected:

```
Exact: lower build
Ambiguous output: Usage: root [OPTIONS] COMMAND [ARGS]...
Try 'root --help' for help.

Error: Subcommand 'Build' is ambiguous. Possible matches: BUILD, build
Ambiguous exit: 2
```

### Nested Groups with Independent Case Sensitivity

```python
import click
from click.testing import CliRunner

@click.group(case_sensitive=False)
def parent():
    pass

@parent.group(case_sensitive=True)
def child():
    pass

@child.command()
def test():
    click.echo("Test passed")

runner = CliRunner()
# Parent group matches 'CHILD' case-insensitively, but child group requires exact 'test'
res1 = runner.invoke(parent, ["CHILD", "test"])
res2 = runner.invoke(parent, ["CHILD", "TEST"])

print(f"res1: {res1.output.strip()}")
print(f"res2: {res2.output.strip()}")
```

Expected:

```
res1: Test passed
res2: Usage: parent CHILD [OPTIONS] COMMAND [ARGS]...
Try 'parent CHILD --help' for help.

Error: No such command 'TEST'.
```

## Acceptance criteria

- AC1: Group(case_sensitive=False) sets group.case_sensitive to False; Group() or group() without case_sensitive parameter sets group.case_sensitive to True.
- AC2: When case_sensitive=True, Group.get_command(ctx, 'STATUS') returns None if registered subcommand is named 'status'.
- AC3: When case_sensitive=False, Group.get_command(ctx, 'STATUS') returns the Command instance registered as 'status'.
- AC4: When case_sensitive=False, if both 'status' and 'STATUS' subcommands exist and Group.get_command(ctx, 'status') is called, the exact match ('status') is returned without error.
- AC5: When case_sensitive=False, if subcommands 'status' and 'STATUS' exist and Group.get_command(ctx, 'Status') is called, click.UsageError is raised with message "Subcommand 'Status' is ambiguous. Possible matches: STATUS, status".
- AC6: Group.list_commands(ctx) returns subcommand names preserving original casing regardless of case_sensitive setting.
- AC7: Subcommand chaining (chain=True) resolves all chained subcommands case-insensitively when case_sensitive=False.
- AC8: In a nested group hierarchy, setting case_sensitive on a parent group does not alter the case_sensitive attribute of child groups.

## Backward compatibility

Fully backward compatible. Default behavior of Group remains case_sensitive=True. Existing CLI applications and subcommand resolution logic are unchanged unless case_sensitive=False is explicitly passed.
All of click's existing tests must keep passing, and behaviour that this document does not mention must not change.

## Constraints

- The repository is click at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, checked out in `/app`.
- Make all changes inside `src/click/`. Changes anywhere else (including tests) are discarded before grading.
- Do not add third-party dependencies.
- Anything the Public API section names as `click.<name>` must be importable from the top-level `click` package.

## Out of scope

- Case-insensitive option or argument parsing.
- Case-insensitive command completion in shell completion scripts.
- Automatic alias generation or fuzzy distance string matching.
