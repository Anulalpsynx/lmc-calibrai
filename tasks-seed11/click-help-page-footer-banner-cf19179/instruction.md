# Help Page Footer Banner via Epilog Formatting Flag

## Context

Command-line interface developers often want to highlight copyright notices, company branding, or important warnings at the bottom of generated help pages. Without automatic framing, developers must manually construct ASCII borders or leave notices unformatted, which reduces visual clarity. This feature provides an opt-in command flag to automatically enclose help epilogs in a clean decorative box.

## Required behaviour

1. Command accepts an optional boolean attribute frame_epilog defaulting to False.
2. When frame_epilog is False, Command.format_epilog leaves the epilog unbordered and preserves all existing help formatting behaviour.
3. When frame_epilog is True and an epilog is present, Command.format_epilog wraps the epilog text inside an ASCII box border consisting of top and bottom horizontal bars and vertical side pipes.
4. Indentation, paragraph structure, and wrapping of the epilog text are fully preserved within the interior of the decorative frame.
5. An empty or absent epilog produces no decorative frame even when frame_epilog is set to True.

## Public API

- `click.Command(..., frame_epilog: bool = False)`
  Initializes a command with an option to frame its help epilog with an ASCII border when enabled.

## Examples

### Unbordered Epilog Default

```python
import click

@click.command(epilog="Copyright 2026 ACME Corp.")
def cli():
    pass

from click.testing import CliRunner
result = CliRunner().invoke(cli, ["--help"])
print(result.output)
```

Expected:

```
Usage: cli [OPTIONS]

Options:
  --help  Show this message and exit.

Copyright 2026 ACME Corp.
```

### Framed Epilog

```python
import click

@click.command(epilog="Copyright 2026 ACME Corp.", frame_epilog=True)
def cli():
    pass

from click.testing import CliRunner
result = CliRunner().invoke(cli, ["--help"])
print(result.output)
```

Expected:

```
Usage: cli [OPTIONS]

Options:
  --help  Show this message and exit.

+----------------------------+
| Copyright 2026 ACME Corp.  |
+----------------------------+
```

## Acceptance criteria

- AC1: Instantiating click.Command with frame_epilog=False renders help output with an unbordered epilog matching previous versions.
- AC2: Instantiating click.Command with frame_epilog=True renders help output with an epilog enclosed in a top bar, bottom bar, and side pipes.
- AC3: When frame_epilog=True and the epilog spans multiple wrapped lines, each line is padded and enclosed within the side pipes of the decorative box.
- AC4: When frame_epilog=True and the command has no epilog defined, no box border or empty frame is rendered in the help output.
- AC5: Subclasses and decorators such as @click.command(frame_epilog=True) correctly forward the attribute to the underlying Command instance.

## Backward compatibility

Fully backward compatible. The new parameter frame_epilog defaults to False, ensuring all existing commands retain their current help output structure unless explicitly opted in.
All of click's existing tests must keep passing, and behaviour that this document does not mention must not change.

## Constraints

- The repository is click at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, checked out in `/app`.
- Make all changes inside `src/click/`. Changes anywhere else (including tests) are discarded before grading.
- Do not add third-party dependencies.
- Anything the Public API section names as `click.<name>` must be importable from the top-level `click` package.

## Out of scope

- Customizable border character themes or unicode box-drawing characters.
- Interactive terminal resizing or dynamic border colorization.
