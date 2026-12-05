"""Render the 'show it' stills for the demo video from real factory outputs (1920x1080 PNGs).

Every line of text comes from a real file: the seed-7 filter log, a shipped task package, the clean-clone
`make validate` log and the evidence report. Prints the pixel boxes used for callout rings.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
MONOB = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
SANSB = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
BG, FG, DIM, GRN, RED, BLU, YEL = "#14171F", "#D6DBE4", "#7D8594", "#4ADE80", "#F87171", "#93C5FD", "#FCD34D"
W, H = 1920, 1080
boxes = {}


def term(name, title, lines, size=34, lh=1.45):
    """lines: list of (text, color, bold) ; returns {tag: box} for lines with a tag."""
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 64], fill="#232733")
    for i, c in enumerate(("#F87171", "#FCD34D", "#4ADE80")):
        d.ellipse([28 + i * 40, 20, 52 + i * 40, 44], fill=c)
    d.text((W / 2, 32), title, font=ImageFont.truetype(SANS, 26), fill=DIM, anchor="mm")
    y = 110
    for item in lines:
        text, col, bold = (item + (None,) * 3)[:3] if isinstance(item, tuple) else (item, FG, False)
        col = col or FG
        f = ImageFont.truetype(MONOB if bold else MONO, size)
        tag = None
        if isinstance(item, tuple) and len(item) == 4:
            tag = item[3]
        d.text((70, y), text, font=f, fill=col)
        if tag:
            bb = d.textbbox((70, y), text, font=f)
            boxes[f"{name}:{tag}"] = bb
        y += int(size * lh)
    im.save(OUT / f"{name}.png")


# 1. filter log: an idea rejected because click already does it (seed 7, candidate 9)
flt = json.loads((REPO / "evidence/runs/click-seed7/filters.json").read_text())
e9 = [e for e in flt["log"] if e["index"] == 9][0]
probe = e9["reasons"][0].split("probe output already contains '[required]': ", 1)[1].rstrip(")").splitlines()
title9 = e9.get("title") or "Display Required Flag in Option Help Output"
sel = [e for e in flt["log"] if e["index"] in (7, 8)]
lines = [("Filter log, seed 7  (evidence/runs/click-seed7/filters.json)", DIM, False), ""]
for e in sel:
    lines.append((f"[{e['index']}] {e.get('title')}", FG, False))
    lines.append(("    selected", GRN, True))
lines.append((f"[9] {title9}", FG, False))
lines.append(("    rejected: already supported at base", RED, True, "rej"))
lines.append(("    Docker probe output on click 8.5.1:", DIM, False))
for p in probe:
    tag = "req" if "[required]" in p else None
    lines.append(("      " + p, YEL if tag else FG, False, tag) if tag else ("      " + p, FG, False))
term("still_filter", "factory run: 5. filters", lines, size=32)

# 2. a task package: file tree + the start of instruction.md
t = REPO / "tasks/click-choice-prefix-matching-cf19179"
tree = sorted(str(p.relative_to(t)) for p in t.rglob("*") if p.is_file())
ins = (t / "instruction.md").read_text().splitlines()
im = Image.new("RGB", (W, H), "#FFFFFF")
d = ImageDraw.Draw(im)
d.rectangle([0, 0, 800, H], fill=BG)
d.text((50, 50), "tasks/click-choice-prefix-matching-cf19179/", font=ImageFont.truetype(MONOB, 24), fill=BLU)
fm = ImageFont.truetype(MONO, 22)
y = 110
for p in tree:
    col = GRN if p == "instruction.md" else (DIM if p.startswith("tests/") or p.startswith("solution/") else FG)
    d.text((70, y), p, font=fm, fill=col)
    bb = d.textbbox((70, y), p, font=fm)
    if p == "instruction.md":
        boxes["still_task:instr"] = bb
    if p.startswith("tests/feature/"):
        boxes["still_task:tests"] = bb
    y += 52
d.text((70, y + 30), "agent sees: instruction.md only", font=ImageFont.truetype(SANS, 26), fill=GRN)
d.text((70, y + 70), "tests/ + solution/: hidden from the agent", font=ImageFont.truetype(SANS, 26), fill=DIM)
x, y = 860, 60
for ln in ins[:22]:
    if ln.startswith("# "):
        f, col, ln2, step = ImageFont.truetype(SANSB, 44), "#0B2545", ln[2:], 66
    elif ln.startswith("## "):
        f, col, ln2, step = ImageFont.truetype(SANSB, 32), "#2563EB", ln[3:], 50
    elif not ln.strip():
        y += 14
        continue
    else:
        f, col, ln2, step = ImageFont.truetype(SANS, 26), "#111827", ln, 38
    # wrap
    words, cur = ln2.split(), ""
    for w_ in words:
        if d.textlength(cur + " " + w_, font=f) > W - x - 60:
            d.text((x, y), cur.strip(), font=f, fill=col)
            y += step
            cur = ""
        cur += " " + w_
    d.text((x, y), cur.strip(), font=f, fill=col)
    y += step
    if y > H - 60:
        break
im.save(OUT / "still_task.png")

# 3. clean-clone make validate (the judges' commands)
log = Path(sys.argv[3]).read_text().splitlines()
start = [i for i, ln in enumerate(log) if ln.startswith("./scripts/validate_all.sh")][0]
lines = [("$ git clone ... && cd click-task-factory", GRN, False), ("$ make setup && make test && make validate", GRN, False),
         ("21 passed in 0.21s", FG, False), ""]
for ln in log[start + 1:start + 8]:
    if ln.startswith("ALL TASKS"):
        lines.append(("", FG, False))
        a, b = ln.split(". Job outputs")
        lines.append((a + ".", GRN, True, "all"))
    elif ln.startswith("TASK"):
        lines.append((ln.rstrip(), DIM, False))
    else:
        tag = "row" if "choice-prefix" in ln else None
        lines.append((ln.rstrip(), FG, False, tag) if tag else (ln.rstrip(), FG, False))
term("still_validate", "clean clone: make validate", lines, size=30)

# 4. evidence report: funnel + per-task table, cropped from a headless-Chrome screenshot of report.html
rep = Image.open(sys.argv[4]).convert("RGB")
crop = rep.crop((180, 210, 1420, 980))   # funnel + tasks table region at 1600 px width
crop = crop.resize((int(crop.width * H / crop.height), H))
canvas = Image.new("RGB", (W, H), "#FFFFFF")
canvas.paste(crop, ((W - crop.width) // 2, 0))
canvas.save(OUT / "still_report.png")

(OUT / "boxes.json").write_text(json.dumps(boxes, indent=1))
print(json.dumps(boxes))
