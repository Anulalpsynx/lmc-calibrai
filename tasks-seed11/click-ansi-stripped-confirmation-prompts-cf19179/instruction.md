# ANSI-Stripped Confirmation Prompts

## Context

CLI developers often style prompt messages with ANSI escape sequences to improve readability in supported terminal environments. However, when prompts are rendered in restricted environments or logs without color support, these escape codes remain visible as raw characters. This feature allows click.confirm() to automatically strip ANSI styling when requested.

## Required behaviour

1. The confirm function accepts a new keyword argument strip_color defaulting to False.
2. When strip_color is False, the prompt retains any ANSI styling codes present in the input text.
3. When strip_color is True, unstyle is applied to the prompt text prior to output, removing all ANSI escape codes.
4. The strip_color parameter does not affect user input parsing, valid answer values, or the boolean return value of confirm.

## Public API

- `def confirm(text: str, default: bool | None = False, abort: bool = False, prompt_suffix: str = ': ', show_default: bool = True, err: bool = False, strip_color: bool = False) -> bool`
  Prompts for confirmation with an optional strip_color flag to remove ANSI styling from the displayed message.

## Errors

- Raises click.Abort when the user aborts input by sending an interrupt signal or EOF.
- Outputs 'Error: invalid input' and re-prompts when the user provides unrecognized input and default is not None.

## Examples

### Default confirmation prompt preserves ANSI codes

```python
import click
styled = click.style('Continue?', fg='red')
result = click.confirm(styled, default=True)
print(result)
```

Expected:

```
\x1b[31mContinue?\x1b[0m [Y/n]: y\nTrue
```

### Confirmation prompt with strip_color=True removes ANSI codes

```python
import click
styled = click.style('Continue?', fg='red')
result = click.confirm(styled, default=True, strip_color=True)
print(result)
```

Expected:

```
Continue? [Y/n]: y\nTrue
```

## Acceptance criteria

- AC1: Calling click.confirm with strip_color=False preserves ANSI codes in the rendered prompt string.
- AC2: Calling click.confirm with strip_color=True strips all ANSI codes from the rendered prompt string using unstyle.
- AC3: Passing strip_color=True correctly parses valid user inputs such as 'y', 'yes', 'n', and 'no'.
- AC4: Passing strip_color=True honors the default value when the user presses Enter without input.
- AC5: Passing strip_color=True correctly raises click.Abort when abort=True and the user answers negatively.

## Backward compatibility

Existing calls to click.confirm without the strip_color parameter continue to operate with strip_color defaulting to False, retaining exact backward compatibility for ANSI-styled prompts.
All of click's existing tests must keep passing, and behaviour that this document does not mention must not change.

## Constraints

- The repository is click at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, checked out in `/app`.
- Make all changes inside `src/click/`. Changes anywhere else (including tests) are discarded before grading.
- Do not add third-party dependencies.
- Anything the Public API section names as `click.<name>` must be importable from the top-level `click` package.

## Out of scope

- Automatic terminal capability detection for color support inside confirm.
- Modifying prompt() or other input functions to include the strip_color parameter.
