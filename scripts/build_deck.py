"""Fill the official Innodata idea-submission template with the LMC CalibrAI · TaskForge deck.

Usage: python scripts/build_deck.py <template.pptx> <out.pptx>
Numbers come from evidence/ (definitive run, seed 7). Requires python-pptx.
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
s_prob = new_content_slide()
s_what = new_content_slide()
s_why = new_content_slide()
s_ex = new_content_slide()
s_seed = new_content_slide()
s_biz = new_content_slide()
BRAND = "LMC CalibrAI · TaskForge"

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
            r0.text, add = "Team Name : ", "Thattippu Team  (Muhsin Villan, Anulal M G, Dhanya Soman)"
        elif lbl.startswith("Team Leader"):
            r0.text, add = "Team Leader Name : ", "Muhsin Villan"
        else:
            r0.text, add = "Problem Statement : ", "Track 1, Coding Task Factory: LMC CalibrAI · TaskForge"
        r = p.add_run()
        r.text = add
        r.font.size = Pt(13)
        r.font.name = BF
        r.font.color.rgb = BLUE
        r.font.bold = True
s.shapes[1].left = s.shapes[4].left = s.shapes[2].left = Inches(0.34)
s.shapes[1].top, s.shapes[4].top, s.shapes[2].top = Inches(3.42), Inches(3.92), Inches(4.42)
notes(s, "Thattippu Team. Track 1, Coding Task Factory. LMC CalibrAI is our platform for calibrating AI against real "
         "work; TaskForge, its first module, turns a real code repository into verified coding tasks for AI agents.")

# ---------------- Slide 2: brief ----------------
s = S[1]
clear_text_boxes(s)
title(s, "Brief about the idea",
      "LMC CalibrAI · TaskForge: verified coding tasks for training and testing AI agents")
tb(s, 0.34, 1.6, 5.6, 3.7, [
    [("The problem. ", {"bold": True, "color": INK}),
     ("Benchmarks for AI coding agents need many realistic feature tasks, each with a clear spec, a working reference "
      "solution and tests that really check the feature. Writing them by hand is slow and error-prone.", {})],
    [("What we built. ", {"bold": True, "color": INK}),
     ("A pipeline that pins click 8.5.1, measures which parts of the codebase can carry good tasks, samples ideas over a "
      "subsystem × change-kind grid, rejects bug fixes and anything click already does (it runs a Docker probe to check), "
      "then writes the spec, the reference patch and hidden tests in separate model contexts.", {})],
    [("How it stays honest. ", {"bold": True, "color": INK}),
     ("Every shipped task passes the judges' exact Harbor commands: nop 0.0 and oracle 1.0, three times each, lint clean. "
      "Mutation testing and an instruction-to-test alignment check run before packaging. Discards are kept as evidence.", {})],
    [("Where it goes. ", {"bold": True, "color": INK}),
     ("TaskForge is the first module of LMC CalibrAI, our platform for calibrating and benchmarking AI against real "
      "work. Proven on Python today; more languages, full-stack repositories and assessment modules are next.", {})],
], size=10)
for i, (big, small, col, bg) in enumerate([
    (f"{funnel['shipped']} tasks", f"shipped from {funnel['candidates']} sampled ideas, 0 manual fixes", BLUE, LBLUE),
    ("0.0 / 1.0  ×3", "nop / oracle reward on every task, every repeat", GREEN, LGREEN),
    ("2,410", "existing click tests kept green as pass_to_pass", INK, GREY),
    ("identical", "--replay rebuilds every package byte for byte, no keys", ORANGE, LORANGE)]):
    stat(s, 6.25, 1.6 + i * 0.93, 3.4, big, small, col, bg, h=0.8)

# ---------------- Slide 3: opportunity ----------------
s = S[2]
clear_text_boxes(s)
title(s, "Opportunity")
cols = [
    ("How is it different?", BLUE, LBLUE, [
        "Proves each task instead of hoping: lint, nop 0.0, oracle 1.0, ×3, mutation testing, spec-to-test alignment.",
        "Executes before it believes: a Docker probe of click's current behaviour rejects ideas click already supports. "
        "A model-only judge missed these in our runs.",
        "Variation is engineered: readiness-weighted, seeded grid of 8 subsystems × 4 change kinds, plus a similarity "
        "matrix and a 'same task reworded?' judge."]),
    ("How does it solve the problem?", GREEN, LGREEN, [
        "Repo to validated package with no hand edits; resumable and cached.",
        "Spec, solution and tests are written in separate contexts, so tests check the spec, not the patch.",
        "Agent changes reach a separate, network-less verifier only as src/ artifacts, so tests and grader cannot be "
        "tampered with.",
        "Every rejection and discard is logged with its reason."]),
    ("USP", ORANGE, LORANGE, [
        "Free to run: the definitive run used only the free Gemini tier, $0.",
        "Judges can rerun everything: make validate, or --replay with no API keys.",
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
    ("Gates G0–G5", "Lint, nop 0.0, oracle 1.0, repeat ×3, mutation testing, spec-to-test alignment."),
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

# ---------------- NEW: shipped tasks ----------------
title(s_tasks, "Five tasks TaskForge shipped (definitive run, seed 7)",
      f"Base: click 8.5.1 = {SHA[:12]}. Each task: instruction.md, task.toml, environment/, solution/, hidden tests/")
tasks = [
    ("choice-prefix-matching", "parameter_types", "opt-in behaviour", "Choice(match_prefix=True) accepts an unambiguous prefix", "7", "0.958"),
    ("get-envvar-name", "envvar / defaults", "new capability", "click.get_envvar_name(param, ctx) lists the env vars a param reads", "5", "0.929"),
    ("group-case-insensitive", "commands / groups", "opt-in behaviour", "Group(case_sensitive=False) resolves subcommands in any case", "7", "1.0"),
    ("pass-root-context-decorator", "commands / groups", "new capability", "@click.pass_root_context injects the root Context", "5", "0.667*"),
    ("validate-help-headings", "help formatting", "new rule", "HelpFormatter rejects empty or multi-line section headings", "6", "1.0"),
]
hdr = ["task", "subsystem", "change kind", "what the agent must build", "F2P", "mutation"]
widths = [2.05, 1.25, 1.1, 3.45, 0.5, 0.75]
y0 = 1.6
x = 0.34
for h, w in zip(hdr, widths):
    box(s_tasks, x, y0, w - 0.04, 0.32, INK, text=[h], size=8.5, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    x += w
for r, row in enumerate(tasks):
    x = 0.34
    y = y0 + 0.38 + r * 0.5
    for c, (val, w) in enumerate(zip(row, widths)):
        box(s_tasks, x, y, w - 0.04, 0.44, LBLUE if r % 2 == 0 else GREY, text=[val], size=8.5 if c != 0 else 8,
            bold_first=c == 0, color=INK, anchor=MSO_ANCHOR.MIDDLE, font=MONO if c == 0 else BF)
        x += w
tb(s_tasks, 0.34, 4.55, 9.3, 0.8, [
    "All five: nop [0.0, 0.0, 0.0], oracle [1.0, 1.0, 1.0], harbor task lint clean, 2,410–2,411 pass_to_pass tests, 0 manual fixes.",
    ("* pass-root-context has only 3 mutable lines, so one surviving mutant gives 0.667. Reported, not hidden.",
     {"size": 8.5, "color": MUTED}),
], size=9.5)

# ---------------- Slide 5: process flow ----------------
s = S[4]
clear_text_boxes(s)
title(s, "Process flow", "Every stage writes evidence; a candidate can be rejected at any arrow, with its reason logged")
row1 = [("Pin + bootstrap", "click 8.5.1 @ SHA, image by digest, baseline ×3"),
        ("Readiness", "score 8 subsystems"),
        ("Ideation", "seeded grid, 12 ideas"),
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
box(s, 5.0, 4.35, 4.65, 0.95, LRED, text=["Rejected or discarded (kept as evidence)",
                                           f"Seed 7: {funnel['rejected_by_filter'].get('b', 0)} ideas click already supported, "
                                           f"{funnel['build_attempted'] - funnel['packaged']} builds failed a gate (suite regression, "
                                           "too few F2P tests, uncovered acceptance criteria)"], size=8.5)
arrow(s, 0.34 + w / 2, 4.05, 0.34 + w / 2, 4.35, GREEN)

# ---------------- NEW: validation evidence ----------------
title(s_val, "Validation evidence: the judges' commands, run by the factory",
      "harbor run -p <task> -a nop|oracle -k 1 -o <out> --no-delete -y, three times per agent, plus harbor task lint")
fl = [("candidates sampled", funnel["candidates"]), ("rejected: already in click", funnel["rejected_by_filter"].get("b", 0)),
      ("selected for build", funnel["selected_for_build"]), ("packaged", funnel["packaged"]),
      ("G0 lint", funnel["G0_lint"]), ("G1 nop = 0.0", funnel["G1_nop"]), ("G2 oracle = 1.0", funnel["G2_oracle"]),
      ("G3 repeat ×3", funnel["G3_repeat"]), ("shipped", funnel["shipped"])]
tb(s_val, 0.34, 1.55, 4.3, 0.3, [("Funnel (seed 7)", {"bold": True, "size": 10, "color": INK})])
mx = max(v for _, v in fl)
for i, (k, v) in enumerate(fl):
    y = 1.88 + i * 0.37
    tb(s_val, 0.34, y, 1.85, 0.3, [(k, {"size": 8.5})], anchor=MSO_ANCHOR.MIDDLE)
    col = RED if "rejected" in k else GREEN if k == "shipped" else BLUE
    box(s_val, 2.2, y + 0.03, max(0.2, 2.2 * v / mx), 0.26, col, shape=MSO_SHAPE.RECTANGLE)
    tb(s_val, 2.25 + 2.2 * v / mx, y, 0.4, 0.3, [(str(v), {"size": 8.5, "bold": True, "color": INK})], anchor=MSO_ANCHOR.MIDDLE)
term = box(s_val, 5.0, 1.55, 4.65, 2.6, TERM)
lines = ["$ make validate   # scripts/validate_all.sh tasks", "",
         f"{'TASK':<42} LINT NOP ORACLE"]
for t in ("choice-prefix-matching", "get-envvar-name", "group-case-insensitive", "pass-root-context-decorator",
          "validate-help-headings"):
    lines.append(f"{'click-' + t + '-cf19179':<42} ok   0.0 1.0")
lines += ["", "ALL TASKS VALID (nop=0.0, oracle=1.0,", "lint clean). Job outputs: jobs/validate-..."]
tb(s_val, 5.1, 1.62, 4.5, 2.5, [(ln, {"font": MONO, "size": 7, "color": GREEN if "VALID" in ln or "lint clean" in ln else TERMTXT})
                               for ln in lines], size=7.5)
tb(s_val, 5.0, 4.25, 4.65, 1.1, [
    ("Also recorded", {"bold": True, "size": 9.5, "color": INK}),
    ("Reward rule: any pass_to_pass failure → 0.0, else passed F2P / total F2P; a shell trap means it is never null.", {"bullet": True, "size": 8.5}),
    ("Mutation: 7 operators on changed lines; scores 0.958, 0.929, 1.0, 0.667, 1.0.", {"bullet": True, "size": 8.5}),
    ("Replay: rebuild with no model calls is byte-identical to tasks/.", {"bullet": True, "size": 8.5}),
], size=8.5)

# ---------------- Slide 6: wireframes ----------------
s = S[5]
clear_text_boxes(s)
title(s, "What the user sees", "Command line first; the run ends in a browsable evidence report")
box(s, 0.34, 1.55, 4.55, 3.75, TERM)
cli = ["$ factory init --repo click --tasks 6 \\",
       "    --profile profiles/free.yaml --seed 7",
       "readiness (top 5 of 8 subsystems)",
       "  option_argument_parsing    0.767",
       "  envvar_default_resolution  0.765",
       "  commands_groups_context    0.764",
       "  help_formatting            0.688",
       "  parameter_types            0.677",
       "wrote configs/click.yaml",
       "",
       "$ factory run --config configs/click.yaml",
       "1 bootstrap  2 baseline x3  3 readiness",
       "4 ideation  12 candidates",
       "5 filters   8 pass, 4 already in click",
       "6-8 build   5 packaged, 3 discarded",
       "9 gates     5/5 nop 0.0, oracle 1.0 x3",
       "", "$ factory run --replay   # no keys needed"]
tb(s, 0.44, 1.6, 4.4, 3.65, [(ln, {"font": MONO, "size": 7.5, "color": GREEN if ln.startswith("$") else TERMTXT}) for ln in cli])
box(s, 5.1, 1.55, 4.55, 3.75, WHITE, line=LINE)
box(s, 5.1, 1.55, 4.55, 0.32, GREY, text=["evidence/report.html"], size=8.5, color=MUTED, anchor=MSO_ANCHOR.MIDDLE,
    shape=MSO_SHAPE.RECTANGLE)
secs = [("Funnel", "12 → 8 → 5, every rejection with its reason"),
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
    ("Language and CLI", "Python 3.12, uv, Typer, Pydantic, httpx, PyYAML, Rich"),
    ("Task format", "Harbor 0.25.0 (schema 1.4, separate verifier, artifacts, no-network verifier)"),
    ("Isolation", "Docker with BuildKit; base image pinned by digest; git source and wheels fetched by checksum"),
    ("Testing", "pytest 9.0.2, a stdlib pytest plugin for per-test outcomes, coverage 7.18"),
    ("Code analysis", "Python ast: repo map, whole-symbol edits, 7 mutation operators; ruff 0.15.9"),
    ("Models used to build tasks", "Google AI Studio free tier: gemini-3.5-flash-lite (most calls), gemini-3.5-flash, "
                                    "gemini-3.1-flash-lite, gemma-4-31b-it (OpenAI-compatible endpoint)"),
    ("Optional backends", "Claude Code headless (Sonnet / Opus), Anthropic API, Ollama local models"),
    ("Engineering partner", "Claude Code (Claude Opus 5.5) helped the team write the factory itself"),
]
for i, (k, v) in enumerate(techs):
    y = 1.6 + i * 0.47
    box(s, 0.34, y, 2.4, 0.4, BLUE if i < 5 else ORANGE, text=[k], size=8.5, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, 2.86, y, 6.8, 0.4, [(v, {"size": 9})], anchor=MSO_ANCHOR.MIDDLE)

# ---------------- Slide 9: cost ----------------
s = S[8]
clear_text_boxes(s)
title(s, "Estimated implementation cost", "Our real setup: no organiser credits, free model tier only")
stat(s, 0.34, 1.6, 2.2, "$0", "model spend for the definitive run", GREEN, LGREEN, h=0.95)
stat(s, 2.69, 1.6, 2.2, "131 calls", "≈ 2.0 M input / 66 k output tokens", BLUE, LBLUE, h=0.95)
stat(s, 5.04, 1.6, 2.2, "≈ 26 calls", "per shipped task, 12 ideas → 5 tasks", INK, GREY, h=0.95)
stat(s, 7.39, 1.6, 2.26, "≈ 4 min", "per task for the full gate set (6 Harbor runs)", ORANGE, LORANGE, h=0.95)
tb(s, 0.34, 2.8, 9.3, 2.5, [
    ("Compute: one 4-vCPU, 15 GB machine with Docker. A Harbor nop or oracle run takes about 40 s; click's suite runs in about 5 s.",
     {"bullet": True}),
    ("Free-tier limits shape the run: gemini-3.5-flash allows only a few requests per day, so the fallback chain moved almost "
     "every call to gemini-3.5-flash-lite. The cache and resume mean no call is ever paid for twice.", {"bullet": True}),
    ("Rebuilding the shipped tasks costs nothing: --replay serves every model answer from the cache.", {"bullet": True}),
    ("Optional upgrade: a Claude Code subscription or an Anthropic API key via profiles/claude.yaml for higher yield per "
     "idea; the cost is then that subscription or the API usage.", {"bullet": True}),
    ("Tooling is open source: Harbor, Docker, pytest, ruff, uv.", {"bullet": True}),
], size=9.5)

# ---------------- Slide 10: requirements ----------------
s = S[9]
clear_text_boxes(s)
title(s, "Hackathon requirements and how we meet them")
req = [("Runnable source code", "public GitHub repo; README with Windows (WSL2) steps; make setup, make generate, make validate"),
       ("Sample outputs", f"tasks/ (5) and tasks-seed11/ (7): 12 Harbor packages tied to click commit {SHA[:12]}"),
       ("Validation evidence", "evidence/: Harbor job outputs, gate results, mutation results, funnel, discards, usage logs, report.html"),
       ("Technical explanation", "TECHNICAL.md: design, assumptions, reused parts, every tool and model, variation strategy, limits"),
       ("Walkthrough demo", "video of an end-to-end run following docs/demo-script.md")]
for i, (k, v) in enumerate(req):
    y = 1.4 + i * 0.66
    box(s, 0.34, y, 0.28, 0.28, GREEN, shape=MSO_SHAPE.OVAL, text=["✓"], size=8, color=WHITE, align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE, bold_first=False)
    tb(s, 0.72, y - 0.04, 4.55, 0.64, [[(k, {"bold": True, "size": 9.5, "color": INK})], [(v, {"size": 8.5})]])
tb(s, 5.55, 1.36, 4.1, 0.3, [("Timeline", {"bold": True, "size": 10, "color": INK})])
plan = [("4–5 Dec", "TaskForge built; definitive run; replay check; second seed"),
        ("6 Dec", "Submit by 10 PM IST: public repo, tasks, evidence, video, this deck"),
        ("7–14 Dec", "Judging window"),
        ("15–19 Dec", "Mentor feedback; more repos via adapters"),
        ("20 Dec", "Live finalist presentation and demo")]
for i, (d, t) in enumerate(plan):
    y = 1.7 + i * 0.62
    hi = i in (1, 4)
    box(s, 5.55, y, 1.05, 0.5, LORANGE if hi else LBLUE, text=[d], size=8.5, color=ORANGE if hi else BLUE,
        anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)
    tb(s, 6.7, y, 2.95, 0.55, [(t, {"size": 8.5})], anchor=MSO_ANCHOR.MIDDLE)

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

# ---------------- NEW: what TaskForge is / is not ----------------
title(s_what, "What TaskForge is, and what it is not", "It makes coding tasks; it is not limited to user-interface work")
box(s_what, 0.34, 1.55, 4.55, 0.4, GREEN, text=["TaskForge is"], size=10.5, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
box(s_what, 5.1, 1.55, 4.55, 0.4, RED, text=["TaskForge is not"], size=10.5, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
is_ = ["A factory that turns a real code repository into verified feature tasks for AI coding agents.",
       "Any kind of code change a test can check: new options, rules, APIs, error handling, behaviour changes.",
       "Language-agnostic by design: one adapter per repository supplies the build, test runner and code map.",
       "Proven today on Python (pallets/click), with 12 tasks that pass the judges' checks.",
       "Self-auditing: every task, rejection and model call is recorded as evidence."]
isnt = ["Not about UI or mouse 'clicks': click is the name of the Python library we build tasks on.",
        "Not a coding agent: it creates the exams that coding agents are trained and tested on.",
        "Not hand-written: no task file was edited by a person (0 manual fixes).",
        "Not Python-only in principle: TypeScript (zod) and C++ (jsoncpp) adapters are stubbed, not built yet.",
        "Not a black box: the same seed and cache rebuild the same tasks byte for byte."]
for col, items, bg in ((0, is_, LGREEN), (1, isnt, LRED)):
    x = 0.34 + col * 4.76
    box(s_what, x, 2.0, 4.55, 3.3, bg)
    tb(s_what, x + 0.12, 2.1, 4.3, 3.15, [(t, {"bullet": True, "space_after": 7}) for t in items], size=9.5)

# ---------------- NEW: why pallets/click ----------------
title(s_why, "Why we built on pallets/click", "The hackathon allows three repositories; we chose the one that gave the most reliable proof")
opts = [("pallets/click (chosen)", "Python library for building command-line tools, used by many Python projects. "
         "2,410 tests run in about 5 seconds, so every task can be checked many times.", GREEN, LGREEN),
        ("colinhacks/zod", "TypeScript schema validation. Strong candidate; heavier build (about 100 s cold image, 36 s suite). "
         "Adapter stubbed: next on the roadmap.", BLUE, LBLUE),
        ("open-source-parsers/jsoncpp", "C++ JSON library. Needs a compiler toolchain and CMake per test run. "
         "Adapter stubbed.", BLUE, LBLUE)]
for i, (k, v, col, bg) in enumerate(opts):
    y = 1.6 + i * 0.82
    box(s_why, 0.34, y, 2.6, 0.7, col, text=[k], size=10, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    box(s_why, 3.0, y, 6.65, 0.7, bg, text=[v], size=9, color=INK, bold_first=False, anchor=MSO_ANCHOR.MIDDLE)
tb(s_why, 0.34, 4.15, 9.3, 1.2, [
    ("Why click works well for proof: fast, stable test suite (2,410 tests passing 3 runs out of 3), clear public API, "
     "many extension points (types, decorators, help formatting), and a pinned release (8.5.1) that never changes.",
     {"bullet": True}),
    ("The name is the library's, not the feature type: tasks add real behaviour such as prefix matching for choices, "
     "case-insensitive commands or new decorators.", {"bullet": True}),
], size=9.5)

# ---------------- NEW: one task, step by step ----------------
title(s_ex, "One task, step by step (real example from the definitive run)",
      "Choice prefix matching: let users type an unambiguous prefix instead of the full value")
steps = [("1  Idea", "Sampled for 'parameter types × opt-in behaviour change'.", BLUE, LBLUE),
         ("2  Filter", "Not a bug fix, not already in click (Docker probe), not added upstream later.", RED, LRED),
         ("3  Spec", "7 numbered acceptance criteria, exact API, error message, examples.", BLUE, LBLUE),
         ("4  Solution", "AI edits src/click/types.py (37 added lines) until click's full suite passes.", GREEN, LGREEN),
         ("5  Hidden tests", "Written separately from the solution: 7 tests that fail before and pass after.", ORANGE, LORANGE),
         ("6  Prove", "Lint ok; nop 0.0 and oracle 1.0, ×3; mutation score 0.958 on 24 mutants.", GREEN, LGREEN)]
for i, (k, v, col, bg) in enumerate(steps):
    cx, row = i % 3, i // 3
    x, y = 0.34 + cx * 3.13, 1.6 + row * 1.25
    box(s_ex, x, y, 2.98, 1.1, bg, line=col, text=[k, v], size=9.5, color=INK)
    if cx < 2:
        arrow(s_ex, x + 2.98, y + 0.55, x + 3.13, y + 0.55, col)
tb(s_ex, 0.34, 4.2, 9.3, 1.1, [
    [("Also rejected in the same run: ", {"bold": True, "color": INK}),
     ("'show [required] in option help'. The Docker probe ran click 8.5.1 and the help already printed [required], so the "
      "idea was dropped before any work was spent on it.", {})],
], size=9.5)

# ---------------- NEW: second seed ----------------
title(s_seed, "Seven more tasks from a second run (seed 11)", "Same settings, a different seed: new ideas, same checks")
seed = [("ansi-stripped-confirmation-prompts", "prompts / terminal", "7", "0.50 (2 mutants)"),
        ("context-default-provider", "commands / groups", "7", "0.29"),
        ("envvar-source-prefix-filter", "env vars / defaults", "7", "0.81"),
        ("help-page-footer-banner", "help formatting", "11", "0.79"),
        ("interactive-default-option", "option parsing", "13", "0.79"),
        ("parameter-cross-validation", "parameter types", "6", "0.83"),
        ("runner-output-filter", "testing utilities", "14", "0.78")]
widths = [3.6, 2.3, 0.8, 1.6]
x = 0.34
for h, w in zip(["task", "area", "F2P tests", "mutation score"], widths):
    box(s_seed, x, 1.55, w - 0.04, 0.3, INK, text=[h], size=8.5, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    x += w
for r, row in enumerate(seed):
    x = 0.34
    for c, (val, w) in enumerate(zip(row, widths)):
        box(s_seed, x, 1.9 + r * 0.36, w - 0.04, 0.32, LBLUE if r % 2 == 0 else GREY, text=[val], size=8.5,
            bold_first=False, color=INK, anchor=MSO_ANCHOR.MIDDLE, font=MONO if c == 0 else BF)
        x += w
tb(s_seed, 0.34, 4.5, 9.3, 0.9, [
    "All seven: lint clean, nop [0.0, 0.0, 0.0], oracle [1.0, 1.0, 1.0], also re-run on a fresh clone. 12 tasks in total.",
    ("Mutation scores are lower here and reported as-is: stronger test generation is a roadmap item.",
     {"size": 8.5, "color": MUTED}),
], size=9.5)

# ---------------- NEW: CalibrAI roadmap ----------------
title(s_road, "Roadmap: from TaskForge to LMC CalibrAI", "Only the first box is built and proven today; the rest is our plan")
stages = [("Today: TaskForge", "Built", ["Python repositories", "12 verified tasks", "free models, $0", "replayable evidence"], GREEN, LGREEN),
          ("Next: more stacks", "Planned", ["TypeScript (zod), C++ (jsoncpp)", "full-stack repos: UI, API, database",
                                            "difficulty per task from agent solve rates"], BLUE, LBLUE),
          ("Then: Enterprise mode", "Planned", ["runs on private code, nothing leaves", "industry and business-process intake "
                                                "(e.g. lead-to-cash)", "domain-tagged task sets, regenerated as code changes"], BLUE, LBLUE),
          ("CalibrAI modules", "Vision", ["maturity assessment", "benchmarking of business, functional and technical processes",
                                          "code repos and tools, across industries and domains"], ORANGE, LORANGE)]
for i, (k, tag, items, col, bg) in enumerate(stages):
    x = 0.34 + i * 2.36
    box(s_road, x, 1.6, 2.2, 0.42, col, text=[k], size=9.5, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    box(s_road, x, 2.08, 2.2, 2.25, bg)
    tb(s_road, x + 0.08, 2.14, 2.05, 0.25, [(tag, {"bold": True, "size": 8.5, "color": col})])
    tb(s_road, x + 0.08, 2.42, 2.05, 1.9, [(t, {"bullet": True, "space_after": 5}) for t in items], size=8.5)
    if i < 3:
        arrow(s_road, x + 2.2, 1.81, x + 2.36, 1.81, col)
tb(s_road, 0.34, 4.5, 9.3, 0.85, [
    ("Why the pieces carry over: today's readiness scoring is the start of a maturity assessment, the gated validation "
     "is how any benchmark proves itself, and the evidence report is the benchmark output.", {"size": 9.5}),
])

# ---------------- NEW: business angle ----------------
title(s_biz, "LMC CalibrAI as an LMC IT services product", "Who would buy it and why (our proposal, not yet tested with customers)")
buyers = [("AI labs", "Need a steady supply of fresh, verified coding tasks to train and evaluate agents; public benchmarks "
           "can leak into training data and go stale.", BLUE, LBLUE),
          ("AI data vendors", "Deliver task sets at scale with proof attached: each task ships with its validation evidence, "
           "so quality review is a check, not a rewrite.", TEAL, RGBColor(0xE0, 0xF5, 0xF2)),
          ("Enterprises", "Measure how ready AI coding agents are for their own code and processes, on private repositories, "
           "before rolling agents out.", ORANGE, LORANGE)]
for i, (k, v, col, bg) in enumerate(buyers):
    x = 0.34 + i * 3.13
    box(s_biz, x, 1.6, 2.98, 0.42, col, text=[k], size=10.5, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    box(s_biz, x, 2.08, 2.98, 1.35, bg, text=[v], size=9, color=INK, bold_first=False)
tb(s_biz, 0.34, 3.6, 9.3, 0.3, [("What we would offer", {"bold": True, "size": 10, "color": INK})])
offer = ["Managed service: task sets delivered per repository and domain, with evidence.",
         "Platform licence: run CalibrAI on your own infrastructure and models (local profile).",
         "Assessment engagements: readiness and maturity reports that lead into task generation."]
tb(s_biz, 0.34, 3.92, 9.3, 1.4, [(t, {"bullet": True, "space_after": 5}) for t in offer], size=9.5)

# ---------------- reorder ----------------
def el_for(slide):
    for el in prs.slides._sldIdLst:
        if prs.part.related_part(el.get(qn("r:id"))) is slide.part:
            return el


for sl, anchor in ((s_prob, S[1]), (s_what, s_prob), (s_why, S[2]), (s_ex, S[4]), (s_tasks, s_ex), (s_seed, s_tasks),
                   (s_val, s_seed), (s_road, S[8]), (s_biz, s_road)):
    e = el_for(sl)
    prs.slides._sldIdLst.remove(e)
    el_for(anchor).addnext(e)
prs.save(OUT)
print("ok", len(prs.slides))
