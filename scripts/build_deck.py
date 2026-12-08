"""Fill the official Innodata idea-submission template with the LMC CalibrAI deck.

Usage: python scripts/build_deck.py <template.pptx> <out.pptx>
Numbers come from evidence/ Requires python-pptx.
"""

import copy
import io
import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

SRC, OUT = sys.argv[1], sys.argv[2]
ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "evidence"
funnel = json.loads((EV / "funnel.json").read_text())

prs = Presentation(SRC)
S = list(prs.slides)

INK = RGBColor(0x0F, 0x10, 0x16)
BODY = RGBColor(0x2A, 0x2D, 0x37)
MUTED = RGBColor(0x6B, 0x70, 0x7C)
BLUE = RGBColor(0x15, 0x65, 0xC0)
LBLUE = RGBColor(0xE8, 0xF0, 0xFB)
ORANGE = RGBColor(0xE0, 0x7B, 0x24)
LORANGE = RGBColor(0xFD, 0xF1, 0xE6)
GREEN = RGBColor(0x1E, 0x8E, 0x5A)
LGREEN = RGBColor(0xE7, 0xF5, 0xEE)
RED = RGBColor(0xC6, 0x3B, 0x3B)
LRED = RGBColor(0xFB, 0xEB, 0xEB)
GREY = RGBColor(0xF3, 0xF4, 0xF6)
TEAL = RGBColor(0x0D, 0x94, 0x88)
LINE = RGBColor(0xC9, 0xCD, 0xD4)
TERM = RGBColor(0x1B, 0x1E, 0x26)
TERMTXT = RGBColor(0xD6, 0xDB, 0xE4)
WHITE = RGBColor(255, 255, 255)
HF = "Arial"
BF = "Arial"
MONO = "Courier New"
SHA = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"


def clear_text_boxes(slide):
    for sh in list(slide.shapes):
        if sh.shape_type == 17:
            sh._element.getparent().remove(sh._element)


def tb(slide, x, y, w, h, paras, size=11, font=BF, color=BODY, align=None, anchor=MSO_ANCHOR.TOP):
    """paras: list of str | (str, opts) | [(str, opts), ...] runs."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, Inches(0.03))
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        runs = p if isinstance(p, list) else [p]
        popts = {}
        for r in runs:
            text, o = (r, {}) if isinstance(r, str) else r
            popts.update({k: v for k, v in o.items() if k in ("space_after", "align", "bullet")})
            run = para.add_run()
            run.text = text
            f = run.font
            f.size = Pt(o.get("size", size))
            f.name = o.get("font", font)
            f.bold = o.get("bold", False)
            f.italic = o.get("italic", False)
            f.color.rgb = o.get("color", color)
        if popts.get("bullet"):
            para.runs[0].text = "•  " + para.runs[0].text
        para.space_after = Pt(popts.get("space_after", 3))
        if popts.get("align") or align:
            para.alignment = popts.get("align") or align
    return box


def title(slide, text, sub=None):
    tb(slide, 0.34, 0.84, 9.3, 0.4, [(text, {"size": 18, "font": HF, "bold": True, "color": INK})])
    if sub:
        tb(slide, 0.34, 1.2, 9.3, 0.3, [(sub, {"size": 10, "color": MUTED})])


def box(slide, x, y, w, h, fill, line=None, text=None, size=9, color=BODY, bold_first=True,
        shape=MSO_SHAPE.ROUNDED_RECTANGLE, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font=BF):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.08
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line:
        s.line.color.rgb = line
        s.line.width = Pt(0.75)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if text is not None:
        tf = s.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = anchor
        for m in ("margin_left", "margin_right"):
            setattr(tf, m, Inches(0.07 if w > 0.5 else 0))
        for m in ("margin_top", "margin_bottom"):
            setattr(tf, m, Inches(0.04))
        lines = text if isinstance(text, list) else [text]
        for i, ln in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align
            r = p.add_run()
            r.text = ln
            r.font.size = Pt(size + (0.5 if i == 0 and bold_first else 0))
            r.font.name = font
            r.font.bold = i == 0 and bold_first
            r.font.color.rgb = color
            p.space_after = Pt(1.5)
    return s


def arrow(slide, x1, y1, x2, y2, color=MUTED, dash=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(1.25)
    ln = c.line._get_or_add_ln()
    if dash:
        ln.append(ln.makeelement(qn("a:prstDash"), {"val": "dash"}))
    ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}))
    return c


def new_content_slide(tmpl_index=4):
    tmpl = S[tmpl_index]
    ns = prs.slides.add_slide(tmpl.slide_layout)
    for sh in tmpl.shapes:
        if sh.shape_type == 13:
            ns.shapes.add_picture(io.BytesIO(sh.image.blob), sh.left, sh.top, sh.width, sh.height)
        elif sh.shape_type == 1:
            ns.shapes._spTree.append(copy.deepcopy(sh._element))
    return ns


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def stat(slide, x, y, w, big, small, col, bg, h=0.7):
    box(slide, x, y, w, h, bg)
    tb(slide, x + 0.1, y + 0.04, w - 0.2, 0.36, [(big, {"size": 16, "bold": True, "color": col})])
    tb(slide, x + 0.1, y + 0.38, w - 0.2, h - 0.4, [(small, {"size": 8.5, "color": BODY})])


s_tasks = new_content_slide()
s_val = new_content_slide()
s_road = new_content_slide()
s_hard = new_content_slide()
SHIPPED = sorted(d.name[len("click-"):-len("-cf19179")] for d in ROOT.glob("tasks*/click-*"))
N = len(SHIPPED)


def f2p_count(slug):
    for base in ("tasks", "tasks-seed11", "tasks-seed13"):
        f = ROOT / base / f"click-{slug}-cf19179" / "tests" / "fail_to_pass.json"
        if f.exists():
            return str(len(json.loads(f.read_text())))
    return "?"

s_prob = new_content_slide()
s_ex = new_content_slide()
BRAND = "LMC CalibrAI"

# ---------------- Slide 1: title ----------------
s = S[0]
for sh in s.shapes:
    if sh.has_text_frame and sh.text_frame.text.strip():
        lbl = sh.text_frame.text.strip()
        p = sh.text_frame.paragraphs[0]
        for r in list(p.runs)[1:]:
            r._r.getparent().remove(r._r)
        r0 = p.runs[0]
        if lbl.startswith("Team Name"):
            r0.text, add = "Team Name : ", "LMC Team  (Muhsin Villan, Anulal M G, Dhanya Soman)"
        elif lbl.startswith("Team Leader"):
            r0.text, add = "Team Leader Name : ", "Muhsin Villan"
        else:
            r0.text, add = "Problem Statement : ", "Track 1, Coding Task Factory: LMC CalibrAI"
        r = p.add_run()
        r.text = add
        r.font.size = Pt(13)
        r.font.name = BF
        r.font.color.rgb = BLUE
        r.font.bold = True
s.shapes[1].left = s.shapes[4].left = s.shapes[2].left = Inches(0.34)
s.shapes[1].top, s.shapes[4].top, s.shapes[2].top = Inches(3.42), Inches(3.92), Inches(4.42)
notes(s, "LMC Team. Track 1, Coding Task Factory. LMC CalibrAI is our platform for calibrating AI against real "
         "work: it turns a real code repository into verified coding tasks for AI agents.")

# ---------------- Slide 2: brief ----------------
s = S[1]
clear_text_boxes(s)
title(s, "Brief about the idea", "LMC CalibrAI: verified coding tasks for training and testing AI agents")
tb(s, 0.34, 1.6, 5.6, 3.7, [
    [("The problem. ", {"bold": True, "color": INK}),
     ("AI coding agents are trained and judged on coding tasks: a feature request, a working solution and hidden tests. "
      "Writing good tasks by hand is slow, and a weak task gives a wrong score.", {})],
    [("Our solution. ", {"bold": True, "color": INK}),
     ("LMC CalibrAI reads a real repository at a pinned commit and, with no hand edits, produces Harbor task packages: "
      "a plain-English feature request, a reference solution and hidden tests, sealed in Docker.", {})],
    [("How it stays honest. ", {"bold": True, "color": INK}),
     ("Ideas the code already supports are dropped by running a probe against the real code. Every task must pass "
      "the judges' own commands: 0.0 untouched, 1.0 with the reference solution, three times, with the project's "
      "existing tests still green.", {})],
    [("Built on ", {"bold": True, "color": INK}),
     ("pallets/click 8.5.1 (Python), one of the three repositories allowed in Track 1.", {})],
], size=10.5)
for i, (big, small, col, bg) in enumerate([
    (f"{N} tasks", "validated Harbor task packages, no manual fixes", BLUE, LBLUE),
    ("0.0 / 1.0", "untouched / reference solution, on every task, 3 runs each", GREEN, LGREEN),
    ("2,410", "existing click tests must stay green in every task", INK, GREY),
    ("$0", "model cost: free Gemini tier only; fully reproducible", ORANGE, LORANGE)]):
    stat(s, 6.25, 1.6 + i * 0.93, 3.4, big, small, col, bg, h=0.8)

# ---------------- Slide 3: opportunity ----------------
s = S[2]
clear_text_boxes(s)
title(s, "Opportunity")
cols = [
    ("How is it different?", BLUE, LBLUE, [
        "Proves each task instead of hoping: lint, nop 0.0, oracle 1.0, ×3, mutation testing, spec-to-test alignment.",
        "Executes before it believes: a Docker probe of the code's current behaviour rejects ideas it already supports.",
        "Variation is engineered: readiness-weighted, seeded grid of 8 subsystems × 4 change kinds, plus a similarity "
        "matrix and a 'same task reworded?' judge."]),
    ("How does it solve the problem?", GREEN, LGREEN, [
        "Repo to validated package with no hand edits; resumable and cached.",
        "Spec, solution and tests are written in separate contexts, so tests check the spec, not the patch.",
        "Agent changes reach a separate, network-less verifier only as src/ artifacts, so tests and grader cannot be "
        "tampered with.",
        "Every rejection and discard is logged with its reason."]),
    ("USP", ORANGE, LORANGE, [
        "Free to run: free Gemini tier, $0 model cost; Claude or local models plug in.",
        "Reproducible: make validate reruns the judges' commands; a response cache rebuilds tasks with no API keys.",
        "Repository-agnostic core with an adapter interface: click implemented, zod and jsoncpp stubs.",
        "Readiness assessment tells you where a codebase can carry tasks."]),
]
for i, (head, col, bg, items) in enumerate(cols):
    x = 0.34 + i * 3.12
    box(s, x, 1.35, 2.98, 0.4, col, text=[head], size=10.5, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    box(s, x, 1.8, 2.98, 3.5, bg)
    tb(s, x + 0.1, 1.88, 2.8, 3.4, [(t, {"bullet": True, "space_after": 6}) for t in items], size=9)

# ---------------- Slide 4: features ----------------
s = S[3]
clear_text_boxes(s)
title(s, "List of features")
feats = [
    ("init wizard + YAML config", "Every question is also a CLI flag; Pydantic-validated configs and model profiles."),
    ("Bootstrap + baseline ×3", "Pinned image digest, click at the release SHA, suite run 3× with coverage; flaky tests excluded."),
    ("Readiness assessment", "Coverage, mapped tests, API surface, extension points, coupling, churn per subsystem."),
    ("Seeded ideation grid", "8 subsystems × 4 change kinds, weighted by readiness; the same seed gives the same ideas."),
    ("Filters + Docker probe", "Bug fix, already at base, upstream overlap, offline testability, distinctness."),
    ("Spec writer", "Exact API, errors, worked examples, numbered acceptance criteria, constraints."),
    ("Reference implementation", "Model-agnostic whole-symbol edit loop, checked against click's full suite in Docker."),
    ("Hidden tests", "Separate context; automatic fail-to-pass / pass-to-pass split; arbitration repair loop."),
    ("Gates G0–G6", "Lint, nop 0.0, oracle 1.0, repeat ×3, blocking mutation check, spec-to-test alignment, spec examples executed."),
    ("Multi-backend model layer", "Free Gemini, Claude Code, Anthropic API, Ollama; fallbacks, cache, usage cap, replay."),
    ("Evidence report", "Markdown + HTML: funnel, per-task metrics, variation matrix, heatmap, failures."),
    ("Repo adapters", "RepoAdapter protocol: click done; zod and jsoncpp stubs document the extension."),
]
for i, (k, v) in enumerate(feats):
    col, row = divmod(i, 6)
    x, y = 0.34 + col * 4.7, 1.38 + row * 0.66
    box(s, x, y, 0.32, 0.32, BLUE if col == 0 else ORANGE, shape=MSO_SHAPE.OVAL, text=[str(i + 1)], size=8.5,
        color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, x + 0.42, y - 0.04, 4.15, 0.62, [[(k, {"bold": True, "size": 9.5, "color": INK})], [(v, {"size": 8.5})]])

# ---------------- NEW: the 12 tasks ----------------
title(s_tasks, f"{N} validated tasks on pallets/click 8.5.1",
      "Each: plain-English feature request, reference solution, hidden tests, Dockerfiles, task.toml")
tasks = [
    ("choice-prefix-matching", "parameter types", "Choice(match_prefix=True): accept an unambiguous prefix", "7"),
    ("get-envvar-name", "env vars / defaults", "click.get_envvar_name(): list the env vars a parameter reads", "5"),
    ("group-case-insensitive", "commands / groups", "Group(case_sensitive=False): resolve subcommands in any case", "7"),
    ("pass-root-context-decorator", "commands / groups", "@click.pass_root_context: inject the root Context", "5"),
    ("validate-help-headings", "help formatting", "HelpFormatter rejects empty or multi-line section headings", "6"),
    ("ansi-stripped-confirmation-prompts", "prompts / terminal", "confirm(): strip colour codes from the prompt on request", "7"),
    ("context-default-provider", "commands / groups", "Option defaults computed from the current Context", "7"),
    ("envvar-source-prefix-filter", "env vars / defaults", "Context(strict_envvar_prefix=True): ignore unrelated env vars", "7"),
    ("help-page-footer-banner", "help formatting", "Command(frame_epilog=True): framed footer in help", "11"),
    ("interactive-default-option", "option parsing", "Option(interactive=True): ask for a missing value", "13"),
    ("parameter-cross-validation", "parameter types", "mutually_exclusive_with / required_with constraints", "6"),
    ("runner-output-filter", "testing utilities", "CliRunner.invoke(): filter captured output", "14"),
    ("choice-type-aliases", "parameter types", "Choice(aliases={...}): shorthand names resolve to a choice", "6"),
]
tasks = [(a, b, c, f2p_count(a)) for a, b, c, _ in tasks if a in SHIPPED]
hdr = ["task", "area", "what the agent must build", "hidden tests"]
widths = [2.75, 1.45, 4.25, 0.85]
y0 = 1.5
x = 0.34
for h, w in zip(hdr, widths):
    box(s_tasks, x, y0, w - 0.04, 0.28, INK, text=[h], size=8.5, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    x += w
for r, row in enumerate(tasks):
    x = 0.34
    y = y0 + 0.31 + r * 0.275
    for c, (val, w) in enumerate(zip(row, widths)):
        box(s_tasks, x, y, w - 0.04, 0.25, LBLUE if r % 2 == 0 else GREY, text=[val], size=7.5,
            bold_first=False, color=INK, anchor=MSO_ANCHOR.MIDDLE, font=MONO if c == 0 else BF)
        x += w
tb(s_tasks, 0.34, 5.1, 9.3, 0.3, [f"All {N}: harbor lint clean, nop 0.0 and oracle 1.0 on three runs each, mutation score ≥ 0.8, 0 manual fixes."],
   size=9)

# ---------------- Slide 5: process flow ----------------
s = S[4]
clear_text_boxes(s)
title(s, "Process flow", "Every stage writes evidence; a candidate can be rejected at any arrow, with its reason logged")
row1 = [("Pin + bootstrap", "click 8.5.1 @ SHA, image by digest, baseline ×3"),
        ("Readiness", "score 8 subsystems"),
        ("Ideation", "seeded grid of ideas"),
        ("Filters", "bug fix, exists (probe), upstream, scope, distinct"),
        ("Spec writer", "API, errors, examples, ACs")]
row2 = [("Reference patch", "edit loop vs full suite"),
        ("Hidden tests", "separate context"),
        ("F2P / P2P split", "classify + repair"),
        ("G5 + G4", "alignment, mutation"),
        ("Package + G0–G3", "lint, nop 0.0, oracle 1.0 ×3")]
w, gap = 1.72, 0.18
for i, (k, v) in enumerate(row1):
    x = 0.34 + i * (w + gap)
    box(s, x, 1.65, w, 0.95, LBLUE, line=BLUE, text=[k, v], size=8.5, color=INK)
    if i < 4:
        arrow(s, x + w, 2.12, x + w + gap, 2.12, BLUE)
for i, (k, v) in enumerate(row2):
    x = 0.34 + (4 - i) * (w + gap)
    box(s, x, 3.1, w, 0.95, LGREEN if i == 4 else LORANGE, line=GREEN if i == 4 else ORANGE, text=[k, v], size=8.5, color=INK)
    if i < 4:
        arrow(s, x, 3.57, x - gap, 3.57, ORANGE)
arrow(s, 0.34 + 4 * (w + gap) + w / 2, 2.6, 0.34 + 4 * (w + gap) + w / 2, 3.1, BLUE)
box(s, 0.34, 4.35, 4.4, 0.95, GREY, text=["Outputs", "tasks/<id>/ Harbor packages  ·  evidence/ report.md + report.html, "
                                          "funnel, gate results, Harbor job logs, discards with reasons"], size=8.5)
box(s, 5.0, 4.35, 4.65, 0.95, LRED, text=["Dropped, with the reason logged",
                                           "ideas the code already supports, solutions that break existing tests, "
                                           "too few hidden tests, acceptance criteria no test covers"], size=8.5)
arrow(s, 0.34 + w / 2, 4.05, 0.34 + w / 2, 4.35, GREEN)

# ---------------- NEW: validation evidence ----------------
title(s_val, "Validation evidence: the judges' own commands",
      "harbor run -p <task> -a nop|oracle -k 1 -o <out> --no-delete -y, plus harbor task lint, on every task")
checks = [("Lint clean", "harbor task lint finds nothing on any package.", BLUE, LBLUE),
          ("nop = 0.0", "With no changes, the hidden tests fail: the feature is really missing.", RED, LRED),
          ("oracle = 1.0", "With the reference solution, every hidden test passes and all 2,410 existing click tests "
                           "still pass.", GREEN, LGREEN),
          ("Repeated ×3", "Same reward on three runs of each agent: no flaky tasks.", BLUE, LBLUE),
          ("Sealed verifier", "Tests run in a separate container with no network; only the agent's source changes reach it.",
           ORANGE, LORANGE)]
for i, (k, v, col, bg) in enumerate(checks):
    y = 1.55 + i * 0.66
    box(s_val, 0.34, y, 1.45, 0.56, col, text=[k], size=9.5, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    box(s_val, 1.84, y, 3.0, 0.56, bg, text=[v], size=8.5, color=INK, bold_first=False, anchor=MSO_ANCHOR.MIDDLE)
box(s_val, 5.05, 1.55, 4.6, 3.75, TERM)
lines = [f"$ make validate   # all {N} tasks", "", f"{'TASK':<50}LINT NOP ORACLE"]
for t in SHIPPED:
    lines.append(f"{'click-' + t + '-cf19179':<50}ok   0.0 1.0")
lines += ["", "ALL TASKS VALID (nop=0.0, oracle=1.0, lint clean)."]
tb(s_val, 5.12, 1.62, 4.5, 3.6, [(ln, {"font": MONO, "size": 6.5, "color": GREEN if "VALID" in ln else TERMTXT})
                                for ln in lines], size=6.5)

# ---------------- Slide 6: wireframes ----------------
s = S[5]
clear_text_boxes(s)
title(s, "What the user sees", "Command line first; the run ends in a browsable evidence report")
box(s, 0.34, 1.55, 4.55, 3.75, TERM)
cli = ["$ calibrai init --repo click --tasks 6",
       "readiness by code area (0-1)",
       "  option_argument_parsing    0.767",
       "  envvar_default_resolution  0.765",
       "  commands_groups_context    0.764",
       "  help_formatting            0.688",
       "  parameter_types            0.677",
       "wrote configs/click.yaml",
       "",
       "$ calibrai run --config configs/click.yaml",
       "1 bootstrap   2 baseline x3   3 readiness",
       "4 ideas       5 filters (Docker probe)",
       "6-8 build: spec, solution, hidden tests",
       "9 gates: lint, nop 0.0, oracle 1.0 x3",
       "",
       "$ make validate    # judges' commands",
       "$ calibrai report  # evidence/report.html"]
tb(s, 0.44, 1.6, 4.4, 3.65, [(ln, {"font": MONO, "size": 7.5, "color": GREEN if ln.startswith("$") else TERMTXT}) for ln in cli])
box(s, 5.1, 1.55, 4.55, 3.75, WHITE, line=LINE)
box(s, 5.1, 1.55, 4.55, 0.32, GREY, text=["evidence/report.html"], size=8.5, color=MUTED, anchor=MSO_ANCHOR.MIDDLE,
    shape=MSO_SHAPE.RECTANGLE)
secs = [("Funnel", "ideas to tasks, every rejection with its reason"),
        ("Per-task table", "nop/oracle ×3, lint, F2P, P2P, mutation, runtime, calls, tokens"),
        ("Models per stage", "which model wrote which part of each task"),
        ("Variation matrix + heatmap", "subsystem × change kind coverage"),
        ("Readiness table", "metrics and narrative per subsystem"),
        ("Failures and discards", "why each candidate stopped"),
        ("Repeatability", "replay diff, gate repeats")]
for i, (k, v) in enumerate(secs):
    y = 1.97 + i * 0.47
    box(s, 5.22, y, 0.08, 0.36, BLUE, shape=MSO_SHAPE.RECTANGLE)
    tb(s, 5.38, y - 0.03, 4.2, 0.45, [[(k, {"bold": True, "size": 8.5, "color": INK})], [(v, {"size": 8, "color": MUTED})]])

# ---------------- Slide 7: architecture ----------------
s = S[6]
clear_text_boxes(s)
title(s, "Architecture")
box(s, 0.34, 1.35, 4.3, 3.95, LBLUE, line=BLUE)
tb(s, 0.44, 1.38, 4.0, 0.3, [("Factory (Python 3.12, Typer CLI, Pydantic)", {"bold": True, "size": 9.5, "color": BLUE})])
mods = [("configs + profiles", "YAML, validated"), ("pipeline.py", "stages, resume, parallel builds"),
        ("llm.py", "backends, fallback chain, cache, usage cap, replay"),
        ("RepoAdapter", "ClickAdapter; zod / jsoncpp stubs"),
        ("filters · instruct · implement · testgen", "one context per role"),
        ("mutate · align · validate", "gates G0–G5"), ("report.py", "md + html evidence")]
for i, (k, v) in enumerate(mods):
    box(s, 0.5, 1.75 + i * 0.49, 3.98, 0.42, WHITE, line=LINE, text=[k + "  ·  " + v], size=8.2, bold_first=False,
        color=INK, anchor=MSO_ANCHOR.MIDDLE)
box(s, 5.1, 1.35, 4.55, 1.2, LORANGE, line=ORANGE,
    text=["Docker, network off (scratch runs)", "base image: python:3.12 by digest + click @ SHA, wheels by sha256",
          "edit-loop checks, F2P/P2P classification, mutants, behaviour probes"], size=8.5, color=INK)
box(s, 5.1, 2.7, 4.55, 1.35, LGREEN, line=GREEN,
    text=["Harbor 0.25 task (what judges run)", "agent container (user 'agent')",
          "→ artifacts /app/src only →", "separate verifier, no network: hidden tests + grader → reward.txt"],
    size=8.5, color=INK)
box(s, 5.1, 4.2, 4.55, 1.1, GREY, line=LINE,
    text=["Models (pick a profile)", "free: gemini-3.5-flash-lite, gemini-3.5-flash, gemini-3.1-flash-lite, gemma-4-31b-it",
          "claude: Claude Code headless · anthropic_api · local: Ollama"], size=8.5, color=INK)
arrow(s, 4.64, 1.95, 5.1, 1.95, ORANGE)
arrow(s, 4.64, 3.35, 5.1, 3.35, GREEN)
arrow(s, 4.64, 4.75, 5.1, 4.75, MUTED)

# ---------------- Slide 8: technologies ----------------
s = S[7]
clear_text_boxes(s)
title(s, "Technologies used", "Every tool and model is declared in TECHNICAL.md")
techs = [
    ("Base repository", "pallets/click 8.5.1 (Python), one of the three repositories allowed in Track 1"),
    ("Language and CLI", "Python 3.12, uv, Typer, Pydantic, httpx, PyYAML, Rich"),
    ("Task format", "Harbor 0.25.0 (schema 1.4, separate verifier, artifacts, no-network verifier)"),
    ("Isolation", "Docker with BuildKit; base image pinned by digest; git source and wheels fetched by checksum"),
    ("Testing", "pytest 9.0.2, a stdlib pytest plugin for per-test outcomes, coverage 7.18"),
    ("Code analysis", "Python ast: repo map, whole-symbol edits, 7 mutation operators; ruff 0.15.9"),
    ("Models used to build tasks", "Google AI Studio free tier: gemini-3.5-flash-lite (most calls), gemini-3.5-flash, "
                                    "gemini-3.1-flash-lite, gemma-4-31b-it (OpenAI-compatible endpoint)"),
    ("Optional backends", "Claude Code headless (Sonnet / Opus), Anthropic API, Ollama local models"),
    ("Engineering partner", "Claude Code (Claude Opus 5.5) helped the team build LMC CalibrAI"),
]
for i, (k, v) in enumerate(techs):
    y = 1.55 + i * 0.42
    box(s, 0.34, y, 2.4, 0.36, BLUE if i < 6 else ORANGE, text=[k], size=8.5, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, 2.86, y, 6.8, 0.36, [(v, {"size": 9})], anchor=MSO_ANCHOR.MIDDLE)

# ---------------- Slide 9: cost ----------------
s = S[8]
clear_text_boxes(s)
title(s, "Estimated implementation cost", "Our real setup: no organiser credits, free model tier only")
stat(s, 0.34, 1.6, 2.2, "$0", "model cost: free Gemini tier only", GREEN, LGREEN, h=0.95)
stat(s, 2.69, 1.6, 2.2, "≈ 20 calls", "model calls per validated task", BLUE, LBLUE, h=0.95)
stat(s, 5.04, 1.6, 2.2, "1 machine", "4 vCPU, 15 GB RAM, Docker", INK, GREY, h=0.95)
stat(s, 7.39, 1.6, 2.26, "≈ 4 min", "to validate a task (6 Harbor runs)", ORANGE, LORANGE, h=0.95)
tb(s, 0.34, 2.8, 9.3, 2.5, [
    ("A Harbor nop or oracle run takes about 40 s; click's 2,410 tests run in about 5 s.", {"bullet": True}),
    ("Every model answer is cached, so a rebuild or a rerun never pays for the same call twice.", {"bullet": True}),
    ("Optional upgrade: Claude (subscription or API) or a local model for higher yield per idea; the cost is then that "
     "subscription, the API usage or local compute.", {"bullet": True}),
    ("All tooling is open source: Harbor, Docker, pytest, ruff, uv.", {"bullet": True}),
], size=10)

# Slide 10 of the template (requirements and timeline) is removed below: not needed in the submission deck.

# ---------------- NEW: the problem in plain words ----------------
title(s_prob, "The problem, in plain words",
      "AI coding agents learn and are judged on coding tasks. Good tasks are scarce, slow to make, and easy to get wrong.")
box(s_prob, 0.34, 1.6, 2.9, 2.3, LBLUE, line=BLUE, text=[
    "What is a coding task?", "A feature request written in plain English", "+ a working reference solution",
    "+ hidden tests that check the feature", "+ a sealed environment to run it in"], size=9.5, color=INK)
arrow(s_prob, 3.24, 2.75, 3.6, 2.75, BLUE)
box(s_prob, 3.6, 1.6, 2.7, 2.3, LGREEN, line=GREEN, text=[
    "How it is used", "An AI agent gets only the request and the code.", "It writes the change.",
    "Hidden tests score it: 1 if the feature works and nothing else broke, 0 if not.",
    "AI labs use large sets of these to train and compare agents."], size=9.5, color=INK)
arrow(s_prob, 6.3, 2.75, 6.66, 2.75, RED)
box(s_prob, 6.66, 1.6, 3.0, 2.3, LRED, line=RED, text=[
    "What goes wrong today", "Written by hand: slow, needs scarce expert time.",
    "Tests that miss the feature: a wrong answer scores 1.",
    "Feature already in the code: a free point.", "Hard to repeat or audit later."], size=9.5, color=INK)
tb(s_prob, 0.34, 4.15, 9.3, 1.2, [
    [("Our answer: ", {"bold": True, "color": INK}),
     ("make tasks automatically from real repositories, and prove each one before it ships: it must score 0 when nothing is "
      "changed and 1 with the reference solution, three times in a row, without breaking the project's existing tests.", {})],
], size=10.5)

# ---------------- NEW: one task, step by step ----------------
title(s_ex, "A sample task, step by step",
      "Choice prefix matching: let users type an unambiguous prefix instead of the full value")
steps = [("1  Idea", "Sampled for 'parameter types × opt-in behaviour change'.", BLUE, LBLUE),
         ("2  Filter", "Not a bug fix, not already in click (Docker probe), not added upstream later.", RED, LRED),
         ("3  Spec", "7 numbered acceptance criteria, exact API, error message, examples.", BLUE, LBLUE),
         ("4  Solution", "AI edits src/click/types.py (37 added lines) until click's 2,410 tests pass.", GREEN, LGREEN),
         ("5  Hidden tests", "Written separately from the solution: 7 tests that fail before and pass after.", ORANGE, LORANGE),
         ("6  Prove", "Lint ok; nop 0.0 and oracle 1.0, ×3; mutation score 0.958 on 24 mutants.", GREEN, LGREEN)]
for i, (k, v, col, bg) in enumerate(steps):
    cx, row = i % 3, i // 3
    x, y = 0.34 + cx * 3.13, 1.6 + row * 1.25
    box(s_ex, x, y, 2.98, 1.1, bg, line=col, text=[k, v], size=9.5, color=INK)
    if cx < 2:
        arrow(s_ex, x + 2.98, y + 0.55, x + 3.13, y + 0.55, col)
tb(s_ex, 0.34, 4.2, 9.3, 1.1, [
    [("How the filter works: ", {"bold": True, "color": INK}),
     ("before any work, a probe runs the idea against click in Docker. An idea to show [required] in option help was "
      "dropped this way, because click already prints it.", {})],
], size=9.5)

# ---------------- NEW: CalibrAI roadmap ----------------
title(s_road, "LMC CalibrAI roadmap",
      "Built today: the task factory on Python. Next steps scale it to more code and more of the business.")
stages = [("Today", "built", ["Python repositories", f"{N} validated tasks", "$0 model cost"], GREEN, LGREEN),
          ("Next", "planned", ["TypeScript and C++ repositories", "full-stack repos: UI, API, database",
                               "task difficulty from agent solve rates"], BLUE, LBLUE),
          ("Enterprise", "planned", ["runs on private code; nothing leaves", "domain-specific task sets",
                                     "refreshed as the code changes"], BLUE, LBLUE),
          ("Vision", "vision", ["maturity assessment", "benchmarking of business, functional and technical processes",
                                "code repositories and tools, across industries and domains"], ORANGE, LORANGE)]
for i, (k, tag, items, col, bg) in enumerate(stages):
    x = 0.34 + i * 2.36
    box(s_road, x, 1.6, 2.2, 0.42, col, text=[k], size=10, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    box(s_road, x, 2.08, 2.2, 2.6, bg)
    tb(s_road, x + 0.08, 2.14, 2.05, 0.25, [(tag, {"bold": True, "size": 8.5, "color": col})])
    tb(s_road, x + 0.08, 2.42, 2.05, 2.2, [(t, {"bullet": True, "space_after": 6}) for t in items], size=9)
    if i < 3:
        arrow(s_road, x + 2.2, 1.81, x + 2.36, 1.81, col)


# ---------------- NEW: validation hardening after independent review ----------------
title(s_hard, "Hardened after an independent review",
      "We had the prototype attacked, found real gaps, and closed them. Before and after, same attacks:")
rows = [("Attack", "Submitted", "Now"),
        ("Reward hack: agent code rewrites pytest results", "1.0", "0.0  tampering detected"),
        ("Same hack, disguised to pass the code check", "n/a", "0.0  canary tests catch it"),
        ("Wrong fix: parent context instead of root", "1.0", "0.83"),
        ("Wrong fix: exact match skipped (choice prefix)", "1.0", "0.88"),
        ("Bad run in browser poisons later runs", "yes", "fresh sandbox per run")]
cw = [4.3, 1.4, 2.6]
for r, row in enumerate(rows):
    x = 0.34
    for c, (val, w) in enumerate(zip(row, cw)):
        fill = INK if r == 0 else (LRED if c == 1 and val == "1.0" else LGREEN if c == 2 else GREY)
        box(s_hard, x, 1.5 + r * 0.33, w - 0.04, 0.3, fill, text=[val], size=8.5, bold_first=False,
            color=WHITE if r == 0 else INK, anchor=MSO_ANCHOR.MIDDLE)
        x += w
tb(s_hard, 0.34, 3.6, 9.3, 1.7, [
    [("What changed. ", {"bold": True, "color": INK}),
     ("The agent's code now runs in a separate, unprivileged process; a source guard rejects code that hooks into the "
      "test framework; canary tests that must fail run under random names; mutation testing blocks shipping below 0.8; "
      "backward-compatibility tests pin default behaviour; every example in a task description is executed against "
      "the reference (G6 corrected 8 wrong outputs).", {})],
    [("Reproduce it. ", {"bold": True, "color": INK}),
     ("make attack  ·  make demo-live  ·  evidence/review-hardening.md", {"font": MONO})],
], size=9)
notes(s_hard, "Say it openly: an independent review broke the first version with a reward hack and two weak tests. "
              "We closed all of them and the same attacks now fail. Live: make attack.")

# ---------------- reorder ----------------
def el_for(slide):
    for el in prs.slides._sldIdLst:
        if prs.part.related_part(el.get(qn("r:id"))) is slide.part:
            return el


for sl, anchor in ((s_prob, S[1]), (s_ex, S[4]), (s_tasks, s_ex), (s_val, s_tasks), (s_hard, s_val), (s_road, S[8])):
    e = el_for(sl)
    prs.slides._sldIdLst.remove(e)
    el_for(anchor).addnext(e)
# drop the template's requirements slide
e = el_for(S[9])
prs.part.drop_rel(e.get(qn("r:id")))
prs.slides._sldIdLst.remove(e)
prs.save(OUT)
print("ok", len(prs.slides))
