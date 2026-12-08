"""Review-hardening tests: extra hidden tests added after an independent review found a plausible
wrong implementation that the generated tests accepted (each file says which one).

They live in `hardening/<slug>.py` at the repository root, are appended to the generated test
module at packaging time, and are kept only if they fail on the base commit and pass on the
reference (classified in Docker like every other test). Tasks without such a file are unchanged."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "hardening"


def load(slug: str) -> str:
    p = ROOT / f"{slug}.py"
    return p.read_text().strip("\n") if p.exists() else ""


def merge(code: str, extra: str) -> str:
    """Append extra test functions; their imports go at the top of the generated module."""
    lines = extra.splitlines()
    imports = [ln for ln in lines if ln.startswith(("import ", "from "))]
    body = "\n".join(ln for ln in lines if not ln.startswith(("import ", "from "))).strip("\n")
    head = [ln for ln in imports if ln not in code.splitlines()]
    return ("\n".join(head) + "\n" if head else "") + code.rstrip("\n") + "\n\n\n" + body + "\n"
