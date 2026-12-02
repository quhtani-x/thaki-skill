#!/usr/bin/env python3
"""Whiteboard style: the board blocks (title, bullets, solve, graph) used free-form.

    thaki-vid render <work> --style whiteboard      (runs this file, then renders <work>/wb_job)

Writes <work>/wb_job (scene_plan.timed.json, scene_clock.json, scenes/lesson_audio.m4a).
The graph block is the free-form canvas: axes off, its items (paths with arrow heads,
rectangles, dots, text) draw the diagrams stroke by stroke, each stage starting on its
spoken cue. Sections may split one narration scene at a cue; their clock still sums to
the narration exactly. Replace the section code (from the s01 marker comment down to the
"write the job dir" marker comment) with your own; the worked example is "How a token is made".
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

work = Path(sys.argv[1]).resolve()
TL = json.loads((work / "timeline.json").read_text())
SC = {s["id"]: s for s in TL["scenes"]}


def C(sid, name):
    return SC[sid]["cues"][name]


def end(sid):
    return SC[sid]["start"] + SC[sid]["dur"]


def rect(x, y, w, h):
    return [[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y]]


def P(pts, s, a=(0, 1), tone="ink", w=2, **kw):
    return dict(t="path", pts=pts, s=s, a=list(a), tone=tone, w=w, **kw)


def T(x, y, text, s, a=(0, .3), size=20, tone="ink", bold=False, anchor="start"):
    # the graph block sizes text for chart labels; diagram labels need to read at video size
    return dict(t="text", x=x, y=y, text=text, s=s, a=list(a), size=round(size * 1.3), tone=tone, bold=bold, anchor=anchor)


def D(x, y, s, a=(0, .3), r=9, tone="ink"):
    return dict(t="dot", x=x, y=y, s=s, a=list(a), r=r, tone=tone)


def graph(sid, title, stages, items, start):
    """stages: (title, abs_time, tex|None[, dur]) — `at` is made section-relative here."""
    st = []
    for g in stages:
        d = {"title": g[0], "at": round(g[1] - start, 3), "dur": g[3] if len(g) > 3 else 2.4}
        if g[2]:
            d["tex"] = g[2]
        st.append(d)
    return dict(visual_type="graph", slideTitle=title,
                plot={"calc": {"v": 2, "name": "free", "bounds": [0, 100, 0, 56], "axes": False, "grid": False,
                               "stages": st, "items": items}})


sections = []   # (id, start_abs, scene)


def add(id_, start, scene):
    scene["id"] = id_
    sections.append((id_, start, scene))


# ---- s01 · title, then the four questions -------------------------------------------------
add("s01a", 0.0, dict(visual_type="title", heading=TL["title"], course=TL["subtitle"]))
b0 = C("s01", "stream") - .3
add("s01b", b0, dict(visual_type="bullets", slideTitle="One request, start to finish",
                     _items=[("A reply streams back one token at a time", C("s01", "stream")),
                             ("We follow a single request through the engine", C("s01", "follow")),
                             ("Why is the first token slower than the rest?", C("s01", "first")),
                             ("What really limits the speed?", C("s01", "limit"))]))

# ---- s02 · the generation loop, drawn ------------------------------------------------------
s = SC["s02"]["start"]; q = lambda n: C("s02", n)
items = [P(rect(2, 30, 20, 12), 0), T(12, 34.5, "The sky is", 0, (.3, .6), 22, anchor="middle"),
         T(12, 25.5, "791 · 13050 · 374", 1, size=16, tone="green", anchor="middle"),
         P([[22, 36], [28, 36]], 2, (0, .2), heads=True)]
items += [P(rect(29 + k * 5, 24, 3.5, 24), 2, (.15 + k * .1, .45 + k * .1), tone="green") for k in range(6)]
items += [T(43, 51, "forward pass", 2, (.6, .9), 18, anchor="middle"),
          T(43, 19, "dozens of layers · matrix multiplies", 3, size=15, tone="muted", anchor="middle"),
          P([[59, 36], [65, 36]], 4, (0, .2), heads=True)]
for k, (hgt, lab) in enumerate([(16, "blue"), (12, "clear"), (10, "grey"), (8, "dark"), (4, "red")]):
    items += [P(rect(67 + k * 6, 24, 4, hgt), 4, (.15 + k * .08, .4 + k * .08), tone="blue"),
              T(69 + k * 6, 20.5, lab, 4, (.5, .8), 13, tone="muted", anchor="middle")]
ring = [[69 + 4.2 * __import__("math").cos(a / 10 * 6.283), 33 + 9.5 * __import__("math").sin(a / 10 * 6.283)] for a in range(11)]
items += [P(ring, 6, (0, .35), tone="red", w=2.5), P([[69, 22.5], [52, 11]], 6, (.35, .6), heads=True, tone="green"),
          T(18, 7, "The sky is", 6, (.6, .8), 22), T(38, 7, "blue", 6, (.8, 1), 22, tone="green", bold=True),
          P([[17, 8.5], [8, 8.5], [8, 29]], 7, (0, .5), heads=True, tone="green", w=2.5),
          T(3, 18, "again", 7, (.4, .7), 15, tone="green")]
add("s02", s, graph("s02", "The generation loop", [
    ("Text → tokens", q("split"), None), ("each token → an ID", q("ids"), None), ("Forward pass", q("forward"), None),
    ("dozens of layers, mostly matmul", q("layers"), None), ("A score for every token", q("scores"), None),
    ("Scores → probabilities", q("probs"), r"p_i=\frac{e^{z_i}}{\sum_j e^{z_j}}"),
    ("Pick one, append it", q("pick"), None), ("Run again", q("again"), None),
    ("Autoregressive generation", q("loop"), r"\text{1 forward pass} = \text{1 new token}")], items, s))

# ---- s03 · prefill ---------------------------------------------------------------------------
s = SC["s03"]["start"]; q = lambda n: C("s03", n)
toks = ["What", "is", "the", "capital", "of", "France", "?", "Answer:"]
ys = [50 - 5 * i for i in range(8)]
items = [T(11, y - 1, w, 1, (i * .05, .3 + i * .05), 16, anchor="end") for i, (w, y) in enumerate(zip(toks, ys))]
items += [P(rect(15, 12, 32, 41), 2, (0, .4)), T(31, 30, "W", 2, (.3, .5), 34, bold=True, anchor="middle")]
items += [P([[11.5, y], [15, y]], 2, (.4, .6), heads=True, tone="green") for y in ys]
items += [P([[47, y], [51, y]], 2, (.6, .8), heads=True, tone="green") for y in ys]
items += [T(31, 7, "all 8 tokens · one matmul", 2, (.7, 1), 16, tone="muted", anchor="middle")]
for c_ in range(6):
    items += [P(rect(55 + c_ * 4.3, ys[r] - 1.8, 3.3, 3.6), 3, (c_ * .1, c_ * .1 + .25), tone="blue", w=1.5) for r in range(8)]
items += [P([[54, 53], [54, 55], [81.5, 55], [81.5, 53]], 4, (0, .4), tone="green", w=2.5),
          T(68, 6, "KV cache", 4, (.3, .6), 20, tone="green", bold=True, anchor="middle"),
          P([[83, 30], [88, 30]], 5, (0, .3), heads=True), T(89, 29, "Paris", 5, (.3, .6), 22, tone="green", bold=True)]
add("s03", s, graph("s03", "Phase 1: prefill", [
    ("Prefill: the first phase", q("prefill"), None), ("The whole prompt at once", q("whole"), None),
    ("Every token, every layer, in parallel", q("parallel"), r"[\,8\times d\,]\cdot[\,d\times d\,]"),
    ("Each layer saves keys & values", q("saves"), None, 3.0), ("= the KV cache", q("kv"), None),
    ("→ the first output token", q("first"), None)], items, s))

# ---- s04 · decode ----------------------------------------------------------------------------
s = SC["s04"]["start"]; q = lambda n: C("s04", n)
items = [T(9, 39, "Paris", 0, (0, .3), 20, tone="green", bold=True, anchor="middle"),
         P([[14, 40], [18, 40]], 0, (.3, .5), heads=True), P(rect(19, 37, 26, 6), 0, (.4, .7)),
         T(32, 46, "W  (only the newest token)", 1, (0, .4), 15, tone="muted", anchor="middle"),
         P([[45, 40], [49, 40]], 1, (.4, .6), heads=True), T(51, 39, ".", 1, (.6, .8), 22, tone="green", bold=True)]
kvx = lambda k: 56 + k * 2.6
for k in range(8):
    items += [P(rect(kvx(k), 14 + r * 3.6, 2.0, 3.0), 2, (0, .3), tone="muted", w=1.2) for r in range(6)]
items += [T(66, 9, "KV cache: the prompt, kept", 2, (.3, .6), 14, tone="muted", anchor="middle"),
          P([[60, 36], [45, 41]], 2, (.4, .7), tone="green", dash=True, w=1.5)]
items += [P(rect(kvx(8), 14 + r * 3.6, 2.0, 3.0), 3, (0, .3), tone="green", w=1.5) for r in range(6)]
for j in range(1, 7):
    items += [P(rect(kvx(8 + j), 14 + r * 3.6, 2.0, 3.0), 4, ((j - 1) / 6, (j - .4) / 6), tone="green", w=1.5) for r in range(6)]
items += [T(56, 39, "→ <eos>: stop", 5, (0, .3), 16, tone="red", bold=True),
          T(4, 12, "prefill × 1", 6, (0, .3), 22, bold=True), T(4, 5, "decode × hundreds", 7, (0, .3), 22, tone="green", bold=True)]
add("s04", s, graph("s04", "Phase 2: decode", [
    ("Decode: one token per step", q("step"), None), ("Only the newest token runs", q("newest"), None),
    ("Reuse the KV cache, don't recompute", q("reuse"), None), ("Its keys & values join the cache", q("grow"), None),
    ("Repeat…", q("repeat"), None, max(2.4, q("stop") - q("repeat"))), ("…until a stop token", q("stop"), None),
    ("Prefill: once", q("once"), None), ("Decode: hundreds of times", q("hundreds"), None)], items, s))

# ---- s05 · TTFT / TPOT -------------------------------------------------------------------------
s = SC["s05"]["start"]; q = lambda n: C("s05", n)
items = [P([[2, 22], [98, 22]], 0, (0, .4), heads=True), T(97, 17, "time", 0, (.3, .5), 15, tone="muted", anchor="end"),
         D(4, 22, 0, (.1, .3), 7), P(rect(4, 25, 30, 8), 0, (.3, .6), tone="green", w=2.5),
         T(19, 27.5, "prefill", 0, (.5, .7), 16, tone="green", anchor="middle")]
items += [P(rect(35 + 4 * k, 25, 2.6, 8), 0, (.55 + k * .03, .65 + k * .03), tone="blue", w=2) for k in range(15)]
items += [P([[4, 37], [4, 39], [36.3, 39], [36.3, 37]], 1, (0, .5), w=2.5), T(20, 42, "TTFT", 1, (.4, .7), 22, bold=True, anchor="middle"),
          P(rect(4, 25, 46, 8), 2, (0, .5), tone="muted", dash=True, w=1.5), T(28, 49, "longer prompt → longer prefill", 2, (.4, .7), 15, tone="muted", anchor="middle"),
          P([[47, 21], [47, 19], [51, 19], [51, 21]], 3, (0, .5), tone="green", w=2.5), T(49, 14, "TPOT", 3, (.4, .7), 22, tone="green", bold=True, anchor="middle")]
add("s05", s, graph("s05", "TTFT and TPOT", [
    ("The two numbers users feel", q("numbers"), None), ("TTFT: time to first token", q("ttft"), None),
    ("mostly prefill → grows with the prompt", q("grows"), None), ("TPOT: time per output token (decode)", q("tpot"), None),
    ("Total latency", q("total"), r"\text{TTFT}+\text{TPOT}\times(N-1)"),
    ("Example: 200 ms, then 20 ms", q("example"), None),
    ("500 tokens", q("ten"), r"0.2+0.02\times 499\approx \hl{10\ \text{s}}")], items, s))

# ---- s06–s08 · the two resources, then each phase --------------------------------------------
s = SC["s06"]["start"]; q = lambda n: C("s06", n)
add("s06", s, dict(visual_type="solve", slideTitle="A GPU's two resources", _eqs=[
    (r"\text{compute} \approx 10^{15}\ \text{ops/s}", q("compute")),
    (r"\text{bandwidth} \approx 3\times10^{12}\ \text{bytes/s}", q("bandwidth")),
    (r"\text{arithmetic intensity}=\dfrac{\text{ops}}{\text{bytes moved}}", q("ratio")),
    (r"\text{ridge} \approx \dfrac{10^{15}}{3\times10^{12}} \approx \hl{300\ \text{ops/byte}}", q("decides"))]))
s = SC["s07"]["start"]; q = lambda n: C("s07", n)
add("s07", s, dict(visual_type="solve", slideTitle="Prefill is compute-bound", _eqs=[
    (r"\text{1 weight load} \to \times\,1000\ \text{tokens}", q("once")),
    (r"\text{intensity} \approx 1000 \gg 300", q("lot")),
    (r"\Rightarrow\ \hl{\text{compute-bound}}", q("bound"))]))
s = SC["s08"]["start"]; q = lambda n: C("s08", n)
add("s08", s, dict(visual_type="solve", slideTitle="Decode is memory-bound", _eqs=[
    (r"8\times10^{9}\ \text{params}\times 2\ \text{bytes}=16\ \text{GB}", q("model")),
    (r"\dfrac{16\ \text{GB}}{3\ \text{TB/s}} \approx 5.3\ \text{ms per token}", q("ms")),
    (r"\text{intensity} \approx 1 \ll 300 \ \ (\text{math idle})", q("idle")),
    (r"\Rightarrow\ \hl{\text{memory-bound}}", q("bound"))]))

# ---- s09 · the roofline, drawn ---------------------------------------------------------------
s = SC["s09"]["start"]; q = lambda n: C("s09", n)
items = [P([[6, 4], [96, 4]], 0, (0, .5), heads=True), T(51, 0, "arithmetic intensity (ops / byte)", 0, (.4, .7), 15, tone="muted", anchor="middle"),
         P([[6, 4], [6, 53]], 1, (0, .5), heads=True), T(8, 51, "performance (ops / s)", 1, (.4, .7), 15, tone="muted"),
         P([[6, 4], [50, 42]], 2, (0, .6), tone="blue", w=3.5), T(22, 26, "memory-bound", 3, (0, .3), 17, tone="blue", bold=True, anchor="middle"),
         P([[50, 42], [94, 42]], 4, (0, .6), tone="green", w=3.5), T(72, 46, "compute-bound", 5, (0, .3), 17, tone="green", bold=True, anchor="middle"),
         D(14, 10.9, 6, (0, .3), 10, tone="blue"), T(16, 8.5, "decode", 6, (.2, .5), 18, bold=True),
         D(82, 42, 7, (0, .3), 10, tone="green"), T(82, 36, "prefill", 7, (.2, .5), 18, bold=True, anchor="middle"),
         D(50, 42, 8, (0, .3), 12, tone="red"), P([[50, 41], [50, 5]], 8, (.2, .6), tone="red", dash=True, w=1.5),
         T(50, 48, "ridge point", 8, (.3, .6), 18, tone="red", bold=True, anchor="middle")]
add("s09", s, graph("s09", "The roofline", [
    ("x: arithmetic intensity", q("x"), None), ("y: reachable performance", q("y"), None),
    ("Left: climbs with intensity", q("slope"), None), ("…limited by memory", q("memory"), None),
    ("Right: a flat ceiling", q("roof"), None), ("…limited by compute", q("compute"), None),
    ("Decode: low on the slope", q("decode"), None), ("Prefill: on the roof", q("prefill"), None),
    ("Ridge point", q("ridge"), r"\approx 300\ \text{ops/byte}")], items, s))

# ---- s10 · what this means -----------------------------------------------------------------
s = SC["s10"]["start"]; q = lambda n: C("s10", n)
add("s10", s, dict(visual_type="bullets", slideTitle="What this means", _items=[
    ("Cut TTFT: cheaper prefill, or skip it with prefix caching", q("ttft")),
    ("Cut TPOT: quantization, batching, speculative decoding", q("tpot")),
    ("Prefill: compute-bound, sets TTFT", q("r1")),
    ("Decode: memory-bound, sets TPOT", q("r2"))]))

# ---- write the job dir -----------------------------------------------------------------------
job = work / "wb_job"; (job / "scenes").mkdir(parents=True, exist_ok=True)
scenes, clock = [], {}
for k, (id_, start, sc) in enumerate(sections):
    nxt = sections[k + 1][1] if k + 1 < len(sections) else TL["total"]
    clock[id_] = round(nxt - start, 3)
    if "_items" in sc:
        its = sc.pop("_items")
        sc["bullets"] = {"items": [{"t": t} for t, _ in its]}
        sc["elements"] = [{"at": round(a - start, 3)} for _, a in its]
    if "_eqs" in sc:
        sc["elements"] = [{"tex": tx, "at": round(a - start, 3)} for tx, a in sc.pop("_eqs")]
    scenes.append(sc)
assert abs(sum(clock.values()) - TL["total"]) < 0.01, (sum(clock.values()), TL["total"])
(job / "scene_plan.timed.json").write_text(json.dumps({"scenes": scenes}, indent=1))
(job / "scene_clock.json").write_text(json.dumps({"durations": clock}))
shutil.copy(work / "narration.m4a", job / "scenes" / "lesson_audio.m4a")
print(f"{len(scenes)} sections, {sum(clock.values()):.2f}s -> {job}", file=sys.stderr)
