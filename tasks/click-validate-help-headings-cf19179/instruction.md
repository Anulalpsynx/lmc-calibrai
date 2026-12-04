# Validate Single-Line Non-Empty Section Headings in HelpFormatter

## Context

When developing command-line interfaces with click, custom help formatters and commands often organize output into distinct sections using headings. Malformed section headings such as empty strings, whitespace-only titles, or multi-line titles previously corrupted help layout silently or produced malformed text. This feature adds robust validation to HelpFormatter to fail fast with clear error messages.

## Required behaviour

1. HelpFormatter.write_heading validates that the provided heading string is not empty or composed solely of whitespace.
2. HelpFormatter.write_heading validates that the heading does not contain any newline or carriage return characters.
3. HelpFormatter.write_heading validates that the heading does not have any leading or trailing whitespace.
4. HelpFormatter.section validates its name argument using the exact same constraints prior to entering the section context.

## Public API

- `HelpFormatter.write_heading(heading: str) -> None`
  Writes a validated heading into the buffer.
- `HelpFormatter.section(name: str) -> cabc.Generator[None]`
  Context manager that validates the section name, writes a paragraph and heading, and indents.

## Errors

- Raising a ValueError with message 'Help section heading cannot be empty or whitespace-only.' if heading is empty or whitespace-only.
- Raising a ValueError with message 'Help section heading cannot contain newline characters.' if heading contains '\n' or '\r'.
- Raising a ValueError with message 'Help section heading cannot have leading or trailing whitespace.' if heading has leading or trailing whitespace.

## Examples

### Valid heading writing

```python
from click.formatting import HelpFormatter
formatter = HelpFormatter()
formatter.write_heading('Options')
print(formatter.getvalue())
```

Expected:

```
  Options:
```

### Empty heading raises ValueError

```python
from click.formatting import HelpFormatter
formatter = HelpFormatter()
try:
    formatter.write_heading('   ')
except ValueError as e:
    print(e)
```

Expected:

```
Help section heading cannot be empty or whitespace-only.
```

### Newline in heading raises ValueError

```python
from click.formatting import HelpFormatter
formatter = HelpFormatter()
try:
    formatter.write_heading('Commands\nSubcommands')
except ValueError as e:
    print(e)
```

Expected:

```
Help section heading cannot contain newline characters.
```

### Leading or trailing whitespace raises ValueError

```python
from click.formatting import HelpFormatter
formatter = HelpFormatter()
try:
    formatter.section(' Options ')
except ValueError as e:
    print(e)
```

Expected:

```
Help section heading cannot have leading or trailing whitespace.
```

## Acceptance criteria

- AC1: Calling HelpFormatter.write_heading('') or HelpFormatter.write_heading('   ') raises ValueError with message 'Help section heading cannot be empty or whitespace-only.'
- AC2: Calling HelpFormatter.write_heading('Line1\nLine2') or HelpFormatter.write_heading('Line1\rLine2') raises ValueError with message 'Help section heading cannot contain newline characters.'
- AC3: Calling HelpFormatter.write_heading(' Options') or HelpFormatter.write_heading('Options ') or HelpFormatter.write_heading(' Options ') raises ValueError with message 'Help section heading cannot have leading or trailing whitespace.'
- AC4: Calling HelpFormatter.section('') or HelpFormatter.section('\t') raises ValueError with message 'Help section heading cannot be empty or whitespace-only.'
- AC5: Calling HelpFormatter.section('Options\n') raises ValueError with message 'Help section heading cannot contain newline characters.'
- AC6: Calling HelpFormatter.section(' Options') raises ValueError with message 'Help section heading cannot have leading or trailing whitespace.'
- AC7: Valid headings passed to HelpFormatter.write_heading or HelpFormatter.section succeed without raising exceptions and format correctly.

## Backward compatibility

Fully backward compatible for all valid, single-line, non-empty section headings without leading or trailing whitespace. Only malformed headings that previously caused corrupted formatting now raise ValueError.
All of click's existing tests must keep passing, and behaviour that this document does not mention must not change.

## Constraints

- The repository is click at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, checked out in `/app`.
- Make all changes inside `src/click/`. Changes anywhere else (including tests) are discarded before grading.
- Do not add third-party dependencies.
- Anything the Public API section names as `click.<name>` must be importable from the top-level `click` package.

## Out of scope

- Automatic stripping or sanitization of malformed headings.
- Validation of normal body text or definition list terms.
