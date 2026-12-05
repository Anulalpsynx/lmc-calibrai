"""Demo video: click-task-factory (Thattippu Team, Innodata AI Hackathon, Track 1).

Built with Muhsin's video-gen skill (video-gen-by-muhsin). About 2.5 minutes. External audience (judges).
Story: intro -> problem -> journey (pin, ideas, filter, build, prove) -> show it (real stills from the run)
-> proof (measured numbers) -> close (pillars) -> tagline end card.
Every number is measured; see facts.md beside this file. The stills in ./stills are rendered from real
factory outputs (filter log, a shipped task, the clean-clone `make validate` log, the evidence report).

Run (Windows, PowerPoint desktop, from this folder):
  python %USERPROFILE%/.claude/skills/video-gen-by-muhsin/scripts/make.py gen_click_demo.py --work work ^
         --out out/v1 --name click_task_factory_demo_v1 --variants music --quick
"""
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.environ.get("VIDEOGEN_SCRIPTS") or
                os.path.join(os.path.expanduser("~"), ".claude", "skills", "video-gen-by-muhsin", "scripts"))
from vk import *  # noqa: E402,F401,F403
from footage import Rec  # noqa: E402

TITLE = "click-task-factory"
KIT_DIR = os.path.dirname(os.path.abspath(__file__))   # after the vk import (vk exports HERE)
STILLS = os.path.join(KIT_DIR, "stills").replace("\\", "/")

# ------------------------------------------------------------------ narration (one item = one voiced sentence)
NARR = {
    "intro": ["Real coding tasks for AI agents, proven before they ship. This is click task factory."],
    "problem": ["To test an AI coding agent, you need realistic feature tasks.",
                "Each one needs a clear spec, a working solution, and tests that really check it.",
                "Written by hand, they are slow to make.",
                "And a weak task gives a wrong score."],
    "j1": ["Our factory starts from click, a popular Python library, pinned to one release.",
           "It scores which parts of the code can carry good tasks, and samples ideas across a grid of areas "
           "and change types."],
    "j2": ["Then it filters.",
           "Each idea is probed against the real code in Docker, and anything click already does is dropped.",
           "AI then writes the spec, the reference solution, and hidden tests, each in a separate context."],
    "j3": ["Finally, every task must prove itself with the judges' own commands."],
    "sfilter": ["Here is a real example from our run."],
    "szoom": ["One idea was to show required options in the help.",
              "The probe found that click already prints required, so the idea was rejected."],
    "stask": ["Each task ships as a Harbor package.",
              "The agent sees only the instruction. The tests stay hidden, in a separate verifier with no network."],
    "sval": ["Then the judges' commands, on a fresh copy of our repository.",
             "With no changes, the reward is zero. With the reference solution, it is one.",
             "And all 2,410 existing click tests must still pass."],
    "proof": ["From twelve ideas, five tasks shipped.",
              "Four were dropped because click already had them, and three failed a check, each with its reason "
              "logged.",
              "Every shipped task scored zero, then one, three runs in a row, with no manual fixes."],
    "proof2": ["A second run with a new seed shipped seven more.",
               "A replay rebuilt the first five byte for byte, with no model calls.",
               "And it all ran on free models, at zero model cost."],
    "close": ["Pinned to real code, proven by the judges' own tests, and repeatable on demand: tasks you can "
              "trust."],
}
SL = []


def headline(s, fx=None, fc=None):
    return text("!!h", 60, 40, 840, 52, s, fs=32, fc=fc or DARK, font=SEMI, fx=fx)


# journey: five stations on one track
SX = [130, 305, 480, 655, 830]
SY = 330
STN = [("Pin click", "pin", PRIMARY), ("Ideas", "lightbulb", PRIMARY), ("Filter", "search", RED),
       ("Build", "sparkle", TEAL), ("Prove", "shield", GREEN)]


def station(k, state, fx=None):
    nm, code, col = STN[k]
    cx = SX[k]
    if state == "active":
        d, fill, ln, gc, gs, lc = 84, col, None, WHITE, 36, DARK
    elif state == "done":
        d, fill, ln, gc, gs, lc = 60, WHITE, col, col, 26, INK
    else:
        d, fill, ln, gc, gs, lc = 60, WHITE, RULE, MIDGREY, 26, GREY
    return [box(f"!!st{k}", cx - d / 2, SY - d / 2, d, d, shape=9, fill=fill, line=ln, lw=2.0 if ln else None,
                shadow=SH_SOFT, fx=fx),
            glyph(f"!!st{k}g", cx, SY, gs, code, gc, fx=fx),
            text(f"!!st{k}l", cx - 80, SY + d / 2 + 8, 160, 26, nm, fs=15 if state == "active" else 13.5, fc=lc,
                 align="c", font=REG if state == "active" else SEMI, bold=True if state == "active" else None,
                 fx=fx)]


def journey(states, fxs=None):
    els = [box("!!track", SX[0], SY - 3.5, SX[4] - SX[0], 7, fill=TRACK, r=3.5,
               fx=(fxs or {}).get("track"))]
    for k in range(5):
        els += station(k, states[k], fx=(fxs or {}).get(k))
    return els


def token(k, label="click 8.5.1", fx=None):
    return pill("!!token", SX[k], SY - 112, label, fs=14, fill=WHITE, fc=INK, line=PRIMARY, lw=1.75, h=36,
                icon="doc", icolor=PRIMARY, anchor="c", shadow=SH_SOFT, fx=fx)


# ------------------------------------------------------------------ scenes
def s_intro():
    els = background(0, dark=True)
    els[1]["fx"] = [glide(0.0, 6.0, dx=-50, decel=0.2)]
    els[2]["fx"] = [glide(0.0, 6.0, dx=40, dy=-14, decel=0.2)]
    els.append(pic("!!iglow", asset("glow_dark.png"), 300, -30, 360, 360, fx=[glide(0.0, 2.6, s0=80, decel=0.3)]))
    emb = emblem("emblem.png", "shield", TEAL, PRIMARY)
    els.append(pic("!!iemb", emb, 436, 70, 88, 88, fx=[pop(0.25, 0.7, s0=70)]))
    beats = [("Real tasks.", Wd(0, "real", -0.25)), ("Proven", Wd(0, "proven", -0.25)),
             ("before they ship.", Wd(0, "ship", -0.35))]
    fs, gapw = 42, 18
    ws = [tw(b, fs, REG, True) for b, _ in beats]
    x = 480 - (sum(ws) + gapw * 2) / 2
    for j, ((b, at), w_) in enumerate(zip(beats, ws)):
        els.append(text(f"!!ib{j}", x, 184, w_ + 8, 64, b, fs=fs, fc=WHITE if j < 2 else SKY, font=REG, bold=True,
                        fx=[rise(at, 0.55, dy=14)]))
        x += w_ + gapw
    els.append(text("!!ipromise", 80, 262, 800, 34, "click-task-factory: validated coding tasks for AI agents",
                    fs=20, fc=SKY, align="c", fx=[fade(Wd(0, "this", -0.1), 0.7)]))
    els.append(text("!!iteam", 80, 300, 800, 26, "Thattippu Team  ·  Innodata AI Hackathon, Track 1", fs=14,
                    fc=MIDGREY, align="c", fx=[fade(Wd(0, "factory", 0.2), 0.7)]))
    els.append(pic("isheen", asset("sheen.png"), 760, 20, 180, 500,
                   fx=[glide(1.2, 1.4, dx=-840, decel=0.0), out(2.6, 0.5, dx=330, accel=0.0)]))
    els.append(box("veil", -2, -2, 964, 544, fill="000000", fx=[out(0.0, 0.9)]))
    SL.append(slide("intro", sn("intro", 0), els, trans=None, lead=0.7, tail=0.8, bg=DARK))
    return els


def s_problem(prev):
    els = background(1)
    els += carry(prev, lambda n: n.startswith("!!dk") or n.startswith("!!i"), 0, -560)
    els.append(headline("Good tasks are hard to make", fx=[rise(S(0, 0.0), 0.5, dy=12)]))
    els.append(box("card", 70, 130, 330, 300, fill=WHITE, r=18, shadow=SH_CARD, text="A feature task", fs=18,
                   fc=DARK, font=REG, bold=True, valign="t", margin=[0, 18, 0, 0],
                   fx=[rise(Wd(0, "tasks", -0.2), 0.5, dy=14)]))
    parts = [("Clear spec", "doc", "spec"), ("Working solution", "wrench", "solution"),
             ("Tests that check it", "check", "tests")]
    for j, (lab, ic, wd) in enumerate(parts):
        els.append(pill(f"part{j}", 235, 196 + 66 * j, lab, fs=16, fill=SOFTBLUE, fc=DARK, h=42, icon=ic,
                        icolor=PRIMARY, anchor="c", sfx="click", fx=[pop(Wd(1, wd, -0.1), 0.4, s0=70)]))
    els += icon_tile("hand", 520, 230, 84, "person", ORANGE, SOFTAMBER, fx=[pop(Wd(2, "hand", -0.15), 0.5, s0=70)])
    els.append(text("handl", 430, 280, 180, 26, "slow by hand", fs=15, fc=ORANGED, align="c",
                    fx=[fade(Wd(2, "slow", 0.0), 0.4)]))
    bad = [("Tests miss the feature", 300), ("Feature already exists", 350)]
    for j, (lab, y) in enumerate(bad):
        els.append(pill(f"bad{j}", 640, y, lab, fs=15, fill=SOFTRED, fc=REDD, line=RED, lw=1.5, h=36,
                        icon="cancel", icolor=RED, sfx="pop" if j == 0 else "none",
                        fx=[pop(Wd(3, "wrong", -0.1 + 0.25 * j), 0.4, s0=60)]))
    els.append(text("badl", 640, 250, 280, 30, "wrong score", fs=20, fc=REDD, font=REG, bold=True,
                    fx=[fade(Wd(3, "score", 0.0), 0.4)]))
    SL.append(slide("problem", sn("problem", 0, 1, 2, 3), els, trans="morph", tdur=1.1, lead=0.4, tail=1.0))
    return els


def s_j1(prev):
    els = background(2, dx=-200)
    els += carry(prev, ("card", "part0", "part1", "part2", "hand", "handg", "handl"), -980, 0)
    els += carry(prev, ("bad0", "bad1", "badl"), 700, 0)
    els.append(headline("An automated task factory"))
    fx = {"track": [wipe(0.2, 0.9, "l")]}
    for k in range(1, 5):
        fx[k] = [pop(0.35 + 0.15 * k, 0.4, s0=60)]
    els += journey(["active", "idle", "idle", "idle", "idle"], fx)
    els.append(token(0, fx=[rise(Wd(0, "pinned", -0.1), 0.5, dy=12)]))
    els.append(text("pinl", SX[0] - 90, SY + 82, 180, 24, "release 8.5.1, fixed commit", fs=12.5, fc=GREY,
                    align="c", fx=[fade(Wd(0, "release", 0.0), 0.4)]))
    SL.append(slide("j1a", sn("j1", 0), els, trans="morph", tdur=1.1, lead=0.4, tail=0.5))
    # ideas: the token moves on (Morph); a small grid of idea cells fills in
    els2 = background(3, dx=-300)
    els2.append(headline("An automated task factory"))
    els2 += journey(["done", "active", "idle", "idle", "idle"])
    els2.append(token(1, "12 ideas"))
    for j in range(12):
        cx, cy = 236 + (j % 6) * 28, 118 + (j // 6) * 28
        els2.append(box(f"idea{j}", cx, cy, 20, 20, fill=SOFTBLUE, line=PRIMARY, lw=1.0, r=5,
                        fx=[pop(Wd(0, "samples", 0.05 * j), 0.3, s0=40)]))
    els2.append(text("ideal", 200, 176, 240, 24, "grid: areas × change types", fs=12.5, fc=GREY, align="c",
                     fx=[fade(Wd(0, "grid", 0.0), 0.4)]))
    els2.append(pill("score", SX[1], SY + 84, "readiness scores", fs=12.5, fill=SOFTBLUE, fc=DARK, h=26,
                     anchor="c", fx=[pop(Wd(0, "scores", -0.1), 0.4, s0=70)]))
    SL.append(slide("j1b", sn("j1", 1), els2, trans="morph", tdur=1.0, lead=0.2, tail=0.6))
    return els2


def s_j2(prev):
    els = background(4, dx=-400)
    els += carry(prev, lambda n: n.startswith("idea"), 0, -400)
    els.append(headline("Filter first, then build"))
    els += journey(["done", "done", "active", "idle", "idle"])
    els.append(token(2, "12 ideas"))
    els.append(pill("docker", SX[2], SY + 84, "probe in Docker", fs=12.5, fill=SOFTRED, fc=REDD, h=26, anchor="c",
                    icon="search", icolor=RED, fx=[pop(Wd(1, "probed", -0.1), 0.4, s0=70)]))
    for j in range(4):
        els.append(box(f"drop{j}", 380 + 26 * j, 120, 20, 20, fill=SOFTRED, line=RED, lw=1.0, r=5,
                       fx=[pop(Wd(1, "dropped", 0.08 * j), 0.3, s0=40), out(T(Wd(1, "dropped", 0.0), 1.1), 0.5,
                                                                          dy=40)]))
    SL.append(slide("j2a", sn("j2", 0, 1), els, trans="morph", tdur=1.0, lead=0.3, tail=0.4))
    els2 = background(5, dx=-500)
    els2.append(headline("Filter first, then build"))
    els2 += journey(["done", "done", "done", "active", "idle"])
    els2.append(token(3, "8 ideas"))
    roles = [("spec", "doc", "spec"), ("solution", "wrench", "solution"), ("hidden tests", "lock", "tests")]
    for j, (lab, ic, wd) in enumerate(roles):
        els2.append(pill(f"role{j}", 470 + 128 * j, 112, lab, fs=13.5, fill=SOFTTEAL, fc=TEALD, h=30, icon=ic,
                         icolor=TEAL, anchor="c", fx=[pop(Wd(0, wd, -0.1), 0.4, s0=60)]))
    els2.append(text("sep", 400, 150, 340, 24, "each in a separate context", fs=12.5, fc=TEALD, align="c",
                     fx=[fade(Wd(0, "separate", 0.0), 0.4)]))
    SL.append(slide("j2b", sn("j2", 2), els2, trans="morph", tdur=1.0, lead=0.2, tail=0.6))
    return els2


def s_j3(prev):
    els = background(6, dx=-600)
    els += carry(prev, ("role0", "role1", "role2", "sep"), 0, -300)
    els.append(headline("Every task must prove itself"))
    els += journey(["done", "done", "done", "done", "active"])
    els.append(token(4, "task package"))
    gates = [("lint clean", "prove"), ("nop = 0.0", "judges"), ("oracle = 1.0", "own"), ("× 3 runs", "commands")]
    for j, (lab, wd) in enumerate(gates):
        els.append(pill(f"gate{j}", 520 + 0 * j, 110 + 34 * j, lab, fs=13.5, fill=SOFTGREEN, fc=GREEND, h=28,
                        icon="check", icolor=GREEN, fx=[pop(Wd(0, wd, -0.1 + 0.12 * j), 0.35, s0=60)],
                        sfx="tick" if j == 3 else "none"))
    SL.append(slide("j3", sn("j3", 0), els, trans="morph", tdur=1.0, lead=0.3, tail=1.0))
    return els


def s_show(prev, rec):
    # 1) the filter log, wide; fades in over the journey
    wide = rec.window(0, 0, 1920)
    els = [box("!!showbg", 0, 0, 960, 540, fill="14171F"),
           rec.still("!!scr", "still_filter", wide, fx=[fade(0.0, 0.6)])]
    els.append(pill("realtag", 900, 492, "real output, seed 7 run", fs=12, fill=DARK, fc=SKY, h=26, anchor="r",
                    fx=[fade(Wd(0, "real", 0.0), 0.4)]))
    SL.append(slide("sfilter", sn("sfilter", 0), els, trans="fade", tdur=0.7, lead=0.5, tail=0.4, bg="14171F"))
    # 2) camera move into the rejected idea; rings on the words
    zoom = rec.window(0, 160, 1280)
    els = [box("!!showbg", 0, 0, 960, 540, fill="14171F"), rec.still("!!scr", "still_filter", zoom),
           rec.ring("r1", zoom, BOX["still_filter:rej"], Wd(1, "rejected", -0.2), color=RED, pad=6, sfx="pop"),
           rec.ring("r2", zoom, BOX["still_filter:req"], Wd(1, "prints", -0.1), color=ORANGE, pad=6)]
    SL.append(slide("szoom", sn("szoom", 0, 1), els, trans="morph", tdur=1.1, lead=0.4, tail=1.0, bg="14171F"))
    # 3) a task package
    els = [box("!!showbg", 0, 0, 960, 540, fill="14171F"),
           rec.still("!!scr2", "still_task", wide, fx=[fade(0.0, 0.5)]),
           rec.ring("r3", wide, BOX["still_task:instr"], Wd(1, "instruction", -0.15), color=GREEN, pad=6, sfx="pop"),
           rec.ring("r4", wide, BOX["still_task:tests"], Wd(1, "hidden", -0.1), color=ORANGE, pad=6)]
    SL.append(slide("stask", sn("stask", 0, 1), els, trans="fade", tdur=0.7, lead=0.4, tail=0.9, bg="14171F"))
    # 4) the judges' commands on a clean clone
    els = [box("!!showbg", 0, 0, 960, 540, fill="14171F"),
           rec.still("!!scr3", "still_validate", wide, fx=[fade(0.0, 0.5)]),
           rec.ring("r5", wide, BOX["still_validate:row"], Wd(1, "zero", -0.2), color=PRIMARY, pad=6),
           rec.ring("r6", wide, BOX["still_validate:all"], Wd(2, "existing", -0.2), color=GREEN, pad=6,
                    sfx="chime")]
    SL.append(slide("sval", sn("sval", 0, 1, 2), els, trans="fade", tdur=0.7, lead=0.4, tail=1.0, bg="14171F"))
    return els


def s_proof(prev):
    els = background(7)
    full, runs = runs_for([("5", None), (" of 12", dict(fs=60))])
    els.append(text("big", 70, 110, 420, 150, full, fs=120, fc=DARK, font=REG, bold=True, runs=runs, sfx="chime",
                    fx=[pop(Wd(0, "five", -0.2), 0.6, s0=80)]))
    els.append(text("bigl", 74, 258, 420, 32, "ideas shipped as validated tasks", fs=20, fc=INK,
                    fx=[rise(Wd(0, "shipped", -0.1), 0.5, dy=10)]))
    els.append(pill("meas", 74, 300, "measured, seed 7 run", fs=13, fill=SOFTGREEN, fc=GREEND, line=GREEN, lw=1.25,
                    h=28, fx=[pop(Wd(0, "shipped", 0.3), 0.4, s0=60)]))
    for j in range(12):
        cx, cy = 560 + (j % 4) * 74, 150 + (j // 4) * 78
        if j < 5:
            col, code, at = GREEN, "check", Wd(0, "five", 0.15 + 0.08 * j)
        elif j < 9:
            col, code, at = RED, "cancel", Wd(1, "four", 0.08 * (j - 5))
        else:
            col, code, at = ORANGE, "warning", Wd(1, "three", 0.08 * (j - 9))
        els += tick(f"d{j}", cx, cy, 46, col=col, code=code, fx=[pop(at, 0.35, s0=40)], sfx="none")
    els.append(text("dl", 520, 380, 380, 40, "5 shipped  ·  4 already in click  ·  3 failed a check", fs=13.5,
                    fc=GREY, align="c", fx=[fade(Wd(1, "logged", 0.0), 0.5)]))
    els.append(pill("runs", 74, 350, "0.0 / 1.0, three runs each  ·  0 manual fixes", fs=13.5, fill=WHITE, fc=DARK,
                    line=RULE, lw=1.0, h=30, fx=[rise(Wd(2, "three", -0.1), 0.45, dy=10)]))
    SL.append(slide("proof", sn("proof", 0, 1, 2), els, trans="fade", tdur=0.8, lead=0.45, tail=1.0))
    return els


def s_proof2(prev):
    els = background(8)
    els += carry(prev, lambda n: n.startswith("d"), 0, 460)
    els += carry(prev, ("big", "bigl", "meas", "runs"), 0, -460)
    cards = [("+7", "more tasks from a second seed", "second", GREEN, SOFTGREEN),
             ("identical", "replay rebuild, no model calls", "replay", PRIMARY, SOFTBLUE),
             ("$0", "model cost, free models only", "free", TEALD, SOFTTEAL)]
    for k, (big, small, wd, col, bgc) in enumerate(cards):
        x = 80 + k * 272
        fx = [rise(Wd(k, wd, -0.2), 0.55, dy=24)]
        els.append(box(f"pc{k}", x, 150, 248, 210, fill=bgc, r=20, shadow=SH_CARD, fx=fx))
        els.append(text(f"pc{k}b", x, 190, 248, 70, big, fs=46, fc=col, font=REG, bold=True, align="c", fx=fx,
                        sfx="chime" if k == 2 else None))
        els.append(text(f"pc{k}s", x + 16, 268, 216, 60, small, fs=16, fc=INK, align="c", fx=fx))
    els.append(pill("meas2", 480, 392, "measured", fs=13, fill=SOFTGREEN, fc=GREEND, line=GREEN, lw=1.25, h=28,
                    anchor="c", fx=[fade(Wd(2, "cost", 0.2), 0.4)]))
    SL.append(slide("proof2", sn("proof2", 0, 1, 2), els, trans="morph", tdur=1.0, lead=0.4, tail=1.1))
    return els


PILLARS = [("Pinned", DARK, "pin", "pinned"), ("Proven", TEALD, "shield", "proven"),
           ("Repeatable", GREEND, "sync", "repeatable")]


def s_close(prev):
    els = background(9)
    els += carry(prev, lambda n: n.startswith("pc") or n == "meas2", 0, -460)
    for k, (lab, col, code, wd) in enumerate(PILLARS):
        x = 90 + k * 270
        fx = [glide(Wd(0, wd, -0.2), 0.6, dy=46), pulse(Wd(0, wd, 0.45), 105, 0.3)]
        els.append(box(f"!!pc{k}", x, 150, 240, 200, fill=col, r=22, shadow=SH_CARD, fx=fx))
        els.append(glyph(f"!!pc{k}g", x + 120, 222, 46, code, WHITE, fx=fx))
        els.append(text(f"!!pc{k}t", x, 280, 240, 50, lab, fs=30, fc=WHITE, font=REG, bold=True, align="c", fx=fx))
    els += [dict(e, y=e["y"] - 560) for e in background(10, dark=True)[:1]]
    SL.append(slide("close", sn("close", 0), els, trans="morph", tdur=1.0, lead=0.35, tail=0.0,
                    split=Wd(0, "tasks", -0.12), span=2))
    return els


def s_end(prev):
    els = background(10, dark=True)
    for k in range(3):
        els.append(box(f"!!pc{k}", 150, 196, 660, 104, fill=PRIMARY, r=52, shadow=SH_DARK))
    els.append(text("!!end", 150, 196, 660, 104, "Tasks you can trust.", fs=42, fc=WHITE, font=REG, bold=True,
                    align="c"))
    els.append(pill("badge", 480, 330, "click-task-factory  ·  Thattippu Team", fs=15, fill=DARK, fc=SKY, line=SKY,
                    lw=1.25, h=34, icon="shield", icolor=TEAL, anchor="c", sfx="chime", fx=[rise(0.6, 0.5, dy=10)]))
    els.append(box("veil", -2, -2, 964, 544, fill="000000", fx=[fade(END(0.8), 0.7)]))
    SL.append(slide("end", [], els, trans="morph", tdur=1.0, lead=0.0, tail=0.9, hold=2.8, bg=DARK))
    return els


BOX = {}


def main():
    import json
    BOX.update(json.load(open(os.path.join(STILLS, "boxes.json"), encoding="utf8")))
    rec = Rec(None, 1920, 1080, stills=STILLS)
    p = s_intro()
    p = s_problem(p)
    p = s_j1(p)
    p = s_j2(p)
    p = s_j3(p)
    p = s_show(p, rec)
    p = s_proof(p)
    p = s_proof2(p)
    p = s_close(p)
    s_end(p)
    save(NARR, SL, title=TITLE)


if __name__ == "__main__":
    main()
