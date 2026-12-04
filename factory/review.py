"""Optional human review (`--interactive`, off by default). After filtering, the user may approve,
reject or edit a candidate's user story before the build. Every manual touch is logged in evidence."""

from __future__ import annotations

import json
import time
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from .models import Candidate

console = Console()


def interactive_review(cands: list[Candidate], selected: list[int], flt: dict, rd: Path):
    t = Table(title="Selected candidates")
    for col in ("#", "cell", "title", "difficulty"):
        t.add_column(col)
    for i in selected:
        c = cands[i]
        t.add_row(str(i), f"{c.subsystem}/{c.change_kind}", c.title, c.difficulty)
    console.print(t)
    touches = []
    keep = []
    for i in selected:
        c = cands[i]
        console.print(f"\n[bold][{i}] {c.title}[/bold]\n{c.user_story}\n{c.behaviour_delta}")
        choice = typer.prompt("approve / reject / edit", default="approve")
        if choice.startswith("r"):
            touches.append({"index": i, "action": "reject", "ts": time.time()})
            continue
        if choice.startswith("e"):
            new = typer.prompt("new user story", default=c.user_story)
            touches.append({"index": i, "action": "edit_user_story", "old": c.user_story, "new": new, "ts": time.time()})
            c.user_story = new
        else:
            touches.append({"index": i, "action": "approve", "ts": time.time()})
        keep.append(i)
    log = rd / "manual_review.json"
    log.write_text(json.dumps(touches, indent=1))
    console.print(f"manual review logged to {log}")
    return keep, cands
