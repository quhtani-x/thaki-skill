#!/usr/bin/env python3
"""Style B · 3Blue1Brown-style, in Manim CE, timed to the shared narration.

    thaki-vid render <work> --style 3b1b [--scene s03]      (or: python scenes_3b1b.py <work> [s01 s02 ...])

One Scene class per narration scene; each starts at its scene's start on the track and is
padded/trimmed to the exact frame count, so the clips concat (-c copy) onto the voice with
no drift. Inside a scene, go(cue) waits until that cue's word, then the animation plays:
every visual starts on the word that introduces it. LaTeX typography (Computer Modern),
morphing transforms and smooth graph construction; HUMAIN dark palette.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import types
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

# manim-voiceover's plugin entry point crashes pydantic on import in this venv; this
# style never uses it, so it is stubbed before manim loads its plugins.
sys.modules.setdefault("manim_voiceover", types.ModuleType("manim_voiceover"))
from manim import *  # noqa: E402,F403

FPS = 30
BG, LIME, MINT, FG, SUB, RED, CARD, BORDER = "#0A0F0D", "#D0F94A", "#00D49C", "#E8EEEB", "#93A49C", "#F87171", "#141A17", "#2A3530"
ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high", "-r", str(FPS)]
WORK: Path = None
TL: dict = None
DRIFT: list = []


def T(s, size=40, color=FG, **kw):
    return Tex(s, font_size=size, color=color, **kw)


def M(*args, font_size=None, color=None, **kw):
    """MathTex(*parts): numbers are the size, '#rrggbb' strings the colour, the rest TeX parts."""
    parts = [x for x in args if isinstance(x, str) and not (x.startswith("#") and len(x) == 7)]
    size = font_size or next((x for x in args if isinstance(x, (int, float))), 48)
    col = color or next((x for x in args if isinstance(x, str) and x.startswith("#") and len(x) == 7), FG)
    return MathTex(*parts, font_size=size, color=col, **kw)


def chip(s, color=MINT, size=34):
    t = T(s, size)
    box = SurroundingRectangle(t, color=color, corner_radius=.12, buff=.14, stroke_width=2.5)
    box.set_fill(CARD, 1)
    return VGroup(box, t)


class Base(Scene):
    SID = ""

    def setup(self):
        self.camera.background_color = BG
        row = next(s for s in TL["scenes"] if s["id"] == self.SID)
        self.row = row
        self.T0 = 0.0 if self.SID == "s01" else row["start"]
        self.T1 = row["start"] + row["dur"]

    def q(self, n):
        return self.row["cues"][n] - self.T0

    def go(self, t):
        d = t - self.renderer.time
        if d > 1 / FPS:
            self.wait(d)
        elif d < -.15:
            DRIFT.append((self.SID, round(t, 2), round(-d, 2)))

    def kicker(self):
        n = [s["id"] for s in TL["scenes"]].index(self.SID) + 1
        k = VGroup(T(f"{n:02d}", 30, LIME), T(self.row["title"], 30, SUB)).arrange(RIGHT, buff=.3).to_corner(UL, buff=.5)
        self.add(k)
        return k

    def end(self):
        self.go(self.T1 - self.T0 - .55)
        if self.mobjects:
            self.play(*[FadeOut(m) for m in self.mobjects], run_time=.5)
        self.go(self.T1 - self.T0)


class S01(Base):
    SID = "s01"

    def construct(self):
        title = T(r"How a token is made", 84)
        sub = T(r"Learn Inference \textperiodcentered{} Chapters 0--2", 34, LIME).next_to(title, DOWN, buff=.35)
        self.play(Write(title), run_time=1.6)
        self.play(FadeIn(sub, shift=UP * .2), run_time=.6)
        self.go(self.q("prompt") + 1.2)
        self.play(VGroup(title, sub).animate.scale(.6).to_edge(UP, buff=.6), run_time=.8)
        prompt = chip(r"Why is the sky blue?", SUB, 38).shift(UP * 1)
        self.play(FadeIn(prompt, shift=UP * .2), run_time=.6)
        self.go(self.q("stream"))
        words = ["The", "sky", "looks", "blue", "because", "air", "scatters", "blue", "light", r"\dots"]
        toks = VGroup(*[chip(w, LIME if i % 2 == 0 else MINT, 34) for i, w in enumerate(words)]).arrange(RIGHT, buff=.14).shift(DOWN * .6)
        if toks.width > 13.4:
            toks.scale_to_fit_width(13.4)
        for i, tk in enumerate(toks):
            self.play(FadeIn(tk, shift=RIGHT * .2), run_time=.32)
        self.go(self.q("first"))
        self.play(Circumscribe(toks[0], color=LIME, time_width=.6), run_time=1.2)
        lab = T(r"the first one is slower", 30, LIME).next_to(toks[0], DOWN, buff=.5).align_to(toks[0], LEFT)
        self.play(FadeIn(lab, shift=UP * .15), run_time=.5)
        self.go(self.q("limit"))
        qs = VGroup(chip(r"compute?", MINT), chip(r"memory?", LIME)).arrange(RIGHT, buff=1).shift(DOWN * 2.6)
        self.play(LaggedStart(*[GrowFromCenter(x) for x in qs], lag_ratio=.4), run_time=1)
        self.end()


class S02(Base):
    SID = "s02"

    def construct(self):
        self.kicker()
        words = VGroup(*[T(w, 52) for w in ["The", "sky", "is"]]).arrange(RIGHT, buff=.4).move_to(UP * 2 + LEFT * 4.2)
        self.go(self.q("split"))
        self.play(Write(words), run_time=.9)
        self.play(LaggedStart(*[Create(SurroundingRectangle(w, color=MINT, buff=.1, corner_radius=.08)) for w in words], lag_ratio=.25), run_time=.8)
        self.go(self.q("ids"))
        ids = VGroup(*[M(n, 48, LIME) for n in ["791", "13050", "374"]]).arrange(DOWN, buff=.25).move_to(LEFT * 5.2 + DOWN * .2)
        brackets = VGroup(M(r"\left[\vphantom{\begin{matrix}1\\1\\1\end{matrix}}\right.", 90), M(r"\left.\vphantom{\begin{matrix}1\\1\\1\end{matrix}}\right]", 90))
        brackets[0].next_to(ids, LEFT, buff=.1); brackets[1].next_to(ids, RIGHT, buff=.1)
        rects = [m for m in self.mobjects if isinstance(m, SurroundingRectangle)]
        self.play(*[ReplacementTransform(w.copy(), n) for w, n in zip(words, ids)], FadeIn(brackets), *[FadeOut(r) for r in rects], run_time=.9)
        vec = VGroup(brackets, ids)
        # layers
        self.go(self.q("forward"))
        layers = VGroup(*[RoundedRectangle(width=.42, height=3.4, corner_radius=.08, stroke_color=BORDER, fill_color=CARD, fill_opacity=1) for _ in range(9)]).arrange(RIGHT, buff=.14).move_to(LEFT * .6 + DOWN * .2)
        a1 = Arrow(vec.get_right(), layers.get_left(), buff=.15, color=MINT, stroke_width=4)
        self.play(GrowArrow(a1), LaggedStart(*[FadeIn(l, shift=UP * .2) for l in layers], lag_ratio=.08), run_time=1.0)
        self.play(LaggedStart(*[l.animate(rate_func=there_and_back).set_fill(LIME, .85) for l in layers], lag_ratio=.15), run_time=1.2)
        self.go(self.q("layers"))
        cap = T(r"dozens of layers $\cdot$ mostly matrix multiplication", 28, SUB).next_to(layers, DOWN, buff=.35)
        self.play(FadeIn(cap, shift=UP * .15), run_time=.6)
        # scores -> probabilities
        self.go(self.q("scores"))
        vocab = ["blue", "clear", "grey", "dark", "red"]
        logits = [7.1, 5.9, 5.2, 4.8, 3.1]
        import math
        z = [math.exp(v) for v in logits]; Z = sum(z); probs = [v / Z for v in z]
        base = RIGHT * 3.3 + DOWN * 1.7
        bars = VGroup(*[Rectangle(width=.5, height=v / 7.1 * 3, stroke_width=0, fill_color=MINT, fill_opacity=.9) for v in logits]).arrange(RIGHT, buff=.22, aligned_edge=DOWN).move_to(base, aligned_edge=DOWN)
        labs = VGroup(*[T(v, 24, SUB) for v in vocab])
        for b, l in zip(bars, labs):
            l.next_to(bars, DOWN, buff=.2).set_x(b.get_x())
        a2 = Arrow(layers.get_right(), bars.get_left() + UP * .8, buff=.2, color=MINT, stroke_width=4)
        vals = VGroup(*[M(f"{v:.1f}", 26) .next_to(b, UP, buff=.1) for v, b in zip(logits, bars)])
        self.play(GrowArrow(a2), LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=.12), FadeIn(labs), run_time=1.2)
        self.play(FadeIn(vals), run_time=.4)
        self.go(self.q("probs"))
        soft = M(r"p_i=\frac{e^{z_i}}{\sum_j e^{z_j}}", 40, LIME).next_to(bars, UP, buff=1.0)
        newbars = VGroup(*[Rectangle(width=.5, height=max(.03, p / probs[0] * 3), stroke_width=0, fill_color=MINT, fill_opacity=.9) for p in probs]).arrange(RIGHT, buff=.22, aligned_edge=DOWN).move_to(base, aligned_edge=DOWN)
        newvals = VGroup(*[M(f"{p * 100:.0f}\\%", 26).next_to(b, UP, buff=.1) for p, b in zip(probs, newbars)])
        self.play(Write(soft), Transform(bars, newbars), Transform(vals, newvals), run_time=1.0)
        # pick + append
        self.go(self.q("pick"))
        self.play(bars[0].animate.set_fill(LIME, 1), Indicate(labs[0], color=LIME), run_time=.7)
        self.go(self.q("append"))
        seq = VGroup(*[T(w, 44) for w in ["The", "sky", "is"]]).arrange(RIGHT, buff=.25).to_edge(DOWN, buff=.7).shift(LEFT * 2.5)
        blue = T("blue", 44, LIME).next_to(seq, RIGHT, buff=.25)
        self.play(FadeOut(cap), TransformFromCopy(words, seq), TransformFromCopy(labs[0], blue, path_arc=-PI / 3), run_time=.9)
        self.go(self.q("again"))
        loop = CurvedArrow(blue.get_right() + RIGHT * .2, layers.get_bottom() + DOWN * .1 + RIGHT * .4, angle=PI / 2.2, color=LIME, stroke_width=4)
        self.play(Create(loop), run_time=.7)
        self.play(LaggedStart(*[l.animate(rate_func=there_and_back).set_fill(LIME, .85) for l in layers], lag_ratio=.12), run_time=.9)
        self.go(self.q("loop"))
        box = VGroup(T(r"autoregressive generation", 40, BG), T(r"one forward pass per new token", 28, BG)).arrange(DOWN, buff=.12)
        bg = RoundedRectangle(width=box.width + .6, height=box.height + .4, corner_radius=.15, fill_color=LIME, fill_opacity=1, stroke_width=0)
        tag = VGroup(bg, box.move_to(bg)).to_edge(UP, buff=1.1).shift(RIGHT * 3.2)
        self.play(FadeIn(tag, shift=DOWN * .2), FadeOut(soft), run_time=.7)
        more = ["because", "sunlight"]
        last = blue
        for w in more:
            nw = T(w, 44, LIME).next_to(last, RIGHT, buff=.25)
            self.play(LaggedStart(*[l.animate(rate_func=there_and_back).set_fill(LIME, .85) for l in layers], lag_ratio=.1), FadeIn(nw, shift=UP * .2), run_time=.8)
            last = nw
        self.end()


def token_column(words, size=30):
    return VGroup(*[T(w, size) for w in words]).arrange(DOWN, buff=.18, aligned_edge=RIGHT)


def grid(rows, cols, s=.32, color=MINT, op=0.0):
    return VGroup(*[VGroup(*[Square(s, stroke_color=color, stroke_width=1.6, fill_color=color, fill_opacity=op) for _ in range(cols)]).arrange(RIGHT, buff=.06) for _ in range(rows)]).arrange(DOWN, buff=.06)


class S03(Base):
    SID = "s03"

    def construct(self):
        self.kicker()
        self.go(self.q("two"))
        ph = VGroup(chip(r"prefill", MINT), chip(r"decode", BORDER)).arrange(RIGHT, buff=.5).to_corner(UR, buff=.5)
        self.play(FadeIn(ph, shift=DOWN * .2), run_time=.6)
        self.go(self.q("prefill"))
        self.play(Indicate(ph[0], color=LIME, scale_factor=1.15), run_time=.8)
        self.go(self.q("whole"))
        toks = ["What", "is", "the", "capital", "of", "France", "?", "Answer:"]
        col = token_column(toks).move_to(LEFT * 5.6 + DOWN * .3)
        self.play(LaggedStart(*[FadeIn(w, shift=RIGHT * .2) for w in col], lag_ratio=.1), run_time=1.0)
        X = grid(8, 6, .34, MINT, .15).next_to(col, RIGHT, buff=.4)
        bx = Brace(X, UP, color=SUB); bl = M(r"8\times d", 34, SUB).next_to(bx, UP, buff=.1)
        self.play(TransformFromCopy(col, X), run_time=1)
        self.play(GrowFromCenter(bx), FadeIn(bl), run_time=.5)
        # one big matmul
        self.go(self.q("parallel"))
        times = M(r"\times", 60).next_to(X, RIGHT, buff=.3)
        Wm = Square(2.8, stroke_color=FG, stroke_width=2.5, fill_color=CARD, fill_opacity=1).next_to(times, RIGHT, buff=.3)
        wl = M("W", 70).move_to(Wm)
        bw = Brace(Wm, UP, color=SUB); bwl = M(r"d\times d", 34, SUB).next_to(bw, UP, buff=.1)
        self.play(Write(times), DrawBorderThenFill(Wm), Write(wl), GrowFromCenter(bw), FadeIn(bwl), run_time=1.2)
        sweep = Rectangle(width=.12, height=X.height + .2, stroke_width=0, fill_color=LIME, fill_opacity=.9).move_to(X.get_left())
        self.play(sweep.animate.move_to(X.get_right()), *[r.animate.set_fill(LIME, .75) for r in X], run_time=1.6, rate_func=smooth)
        self.play(FadeOut(sweep), run_time=.2)
        # keys and values saved per layer
        self.go(self.q("saves"))
        kv = grid(8, 6, .3, MINT, .0).to_edge(RIGHT, buff=.8).shift(DOWN * .3)
        kvl = T(r"keys \& values", 30, SUB).next_to(kv, UP, buff=.25)
        self.play(FadeIn(kvl), LaggedStart(*[LaggedStart(*[sq.animate.set_fill(MINT, .9) for sq in row], lag_ratio=.15) for row in kv], lag_ratio=.12), run_time=2.0)
        self.add(kv)
        self.go(self.q("kv"))
        frame = SurroundingRectangle(kv, color=MINT, buff=.18, corner_radius=.12, stroke_width=3)
        kvname = T(r"KV cache", 46, MINT).next_to(kv, DOWN, buff=.6)
        self.play(Create(frame), Transform(kvl, kvname), run_time=.9)
        self.go(self.q("first"))
        out = chip(r"Paris", LIME, 44).next_to(Wm, DOWN, buff=.7)
        self.play(FadeIn(out, shift=DOWN * .3, scale=.8), Flash(out, color=LIME, flash_radius=1.1), run_time=1.0)
        lab = T(r"output token \#1", 28, LIME).next_to(out, RIGHT, buff=.3)
        self.play(FadeIn(lab), run_time=.4)
        self.end()


class S04(Base):
    SID = "s04"

    def construct(self):
        self.kicker()
        ph = VGroup(chip(r"prefill", BORDER), chip(r"decode", LIME)).arrange(RIGHT, buff=.5).to_corner(UR, buff=.5)
        self.add(ph)
        self.go(self.q("decode"))
        self.play(Indicate(ph[1], color=LIME, scale_factor=1.15), run_time=.8)
        Wm = Square(2.6, stroke_color=FG, stroke_width=2.5, fill_color=CARD, fill_opacity=1).move_to(LEFT * 1.2 + UP * .3)
        wl = M("W", 66).move_to(Wm)
        kv = grid(6, 8, .2, MINT, .55)
        kv.next_to(Wm, RIGHT, buff=1.1)   # 8 prompt columns + up to 11 new ones must stay on screen
        kvname = T(r"KV cache", 36, MINT).next_to(kv, UP, buff=.3)
        self.play(FadeIn(Wm), Write(wl), FadeIn(kv), FadeIn(kvname), run_time=.8)
        self.go(self.q("step"))
        x = grid(1, 6, .34, LIME, .75).next_to(Wm, LEFT, buff=1.0)
        xl = M(r"1\times d", 34, SUB).next_to(x, UP, buff=.25)
        tok = T("Paris", 38, LIME).next_to(x, LEFT, buff=.35)
        self.play(FadeIn(tok, shift=RIGHT * .2), FadeIn(x), FadeIn(xl), run_time=.7)
        self.go(self.q("newest"))
        self.play(Circumscribe(x, color=LIME), run_time=1)
        self.go(self.q("reuse"))
        links = VGroup(*[DashedLine(kv.get_left() + UP * (k - 2.5) * .32, Wm.get_right() + UP * (k - 2.5) * .3, color=MINT, stroke_width=2) for k in range(6)])
        self.play(LaggedStart(*[Create(l) for l in links], lag_ratio=.1), run_time=1)
        words = ["Paris", ".", "~It", "~is", "~also", "~the", "~largest", "~city", "~in", "~France", "."]
        # one LaTeX line, revealed part by part: LaTeX sets the baseline, not bounding boxes
        sentence = Tex(*words, font_size=40, color=LIME).to_edge(DOWN, buff=.9).to_edge(LEFT, buff=1.2)
        state = {"kv": kv, "last": None, "k": 0}

        def step(w, rt):
            col = VGroup(*[Square(.2, stroke_color=LIME, stroke_width=1.6, fill_color=LIME, fill_opacity=.9) for _ in range(6)]).arrange(DOWN, buff=.06)
            col.next_to(state["kv"], RIGHT, buff=.06)
            nw = sentence[state["k"]]; state["k"] += 1
            pulse = x.copy().set_fill(LIME, .9)
            self.play(pulse.animate.move_to(Wm).scale(.6).set_opacity(0), FadeIn(col, shift=LEFT * .2), FadeIn(nw, shift=UP * .2), run_time=rt)
            self.remove(pulse)
            state["kv"] = VGroup(state["kv"], col); state["last"] = nw

        self.go(self.q("grow"))
        step(words[0], .9)
        self.go(self.q("repeat"))
        for w in words[1:6]:
            step(w, .4)
        self.go(self.q("stop"))
        for w in words[6:]:
            step(w, .28)
        eos = chip(r"$\langle$eos$\rangle$", RED, 30).next_to(state["last"], RIGHT, buff=.3)
        self.play(FadeIn(eos, scale=.8), run_time=.4)
        self.go(self.q("once"))
        c1 = VGroup(T(r"prefill", 40, MINT), M(r"\times 1", 50, MINT)).arrange(RIGHT, buff=.25).move_to(LEFT * 4.2 + DOWN * 1.7)
        self.play(FadeIn(c1, shift=UP * .2), run_time=.5)
        self.go(self.q("hundreds"))
        n = ValueTracker(11)
        num = always_redraw(lambda: Integer(int(n.get_value()), font_size=50, color=LIME))
        c2 = VGroup(T(r"decode", 40, LIME), M(r"\times", 50, LIME)).arrange(RIGHT, buff=.25).next_to(c1, RIGHT, buff=1)
        num.add_updater(lambda m: m.next_to(c2, RIGHT, buff=.2))
        self.play(FadeIn(c2, shift=UP * .2), FadeIn(num), run_time=.4)
        self.play(n.animate.set_value(412), run_time=2.2, rate_func=smooth)
        self.end()


class S05(Base):
    SID = "s05"

    def construct(self):
        self.kicker()
        self.go(self.q("numbers"))
        line = NumberLine(x_range=[0, 600, 100], length=12, color=SUB, include_numbers=True, font_size=26,
                          label_direction=DOWN).shift(DOWN * .2)
        ms = T("ms", 26, SUB).next_to(line, RIGHT, buff=.2)
        self.play(Create(line), FadeIn(ms), run_time=.7)
        x0 = line.n2p(0)
        pre = Rectangle(width=line.n2p(200)[0] - x0[0], height=.6, stroke_width=0, fill_color=MINT, fill_opacity=.85).move_to(x0, aligned_edge=LEFT).shift(UP * .55)
        prel = T("prefill", 28, BG).move_to(pre)
        ticks = VGroup(*[Rectangle(width=.16, height=.6, stroke_width=0, fill_color=LIME, fill_opacity=.9).move_to(line.n2p(200 + 20 * k)).shift(UP * .55) for k in range(1, 20)])
        self.play(GrowFromEdge(pre, LEFT), FadeIn(prel), run_time=.6)
        self.play(LaggedStart(*[FadeIn(t, shift=UP * .15) for t in ticks], lag_ratio=.12), run_time=.9)
        self.go(self.q("ttft"))
        b1 = BraceBetweenPoints(x0 + UP * .9, line.n2p(220) + UP * .9, UP, color=MINT)
        l1 = VGroup(T(r"TTFT", 40, MINT), T(r"time to first token", 28, SUB)).arrange(DOWN, buff=.1).next_to(b1, UP, buff=.15)
        self.play(GrowFromCenter(b1), FadeIn(l1, shift=DOWN * .15), run_time=.9)
        self.go(self.q("grows"))
        longer = pre.copy().stretch_to_fit_width(pre.width * 1.6).move_to(x0, aligned_edge=LEFT).shift(UP * .55).set_fill(MINT, .35)
        self.play(TransformFromCopy(pre, longer), run_time=.9)
        self.play(FadeOut(longer), run_time=.6)
        self.go(self.q("tpot"))
        b2 = BraceBetweenPoints(line.n2p(300) + DOWN * .55, line.n2p(320) + DOWN * .55, DOWN, color=LIME)
        l2 = VGroup(T(r"TPOT", 40, LIME), T(r"time per output token", 28, SUB)).arrange(DOWN, buff=.1).next_to(line, DOWN, buff=.8).set_x(b2.get_x())
        self.play(GrowFromCenter(b2), FadeIn(l2, shift=UP * .15), run_time=.9)
        self.go(self.q("total"))
        grp = VGroup(line, ms, pre, prel, ticks, b1, l1, b2, l2)
        self.play(grp.animate.scale(.7).to_edge(UP, buff=1.2), run_time=.8)
        f1 = M(r"\text{latency}", r"\approx", r"\text{TTFT}", "+", r"\text{TPOT}", r"\times", "(N-1)", font_size=60).shift(DOWN * 1.4)
        self.play(Write(f1), run_time=1.4)
        self.go(self.q("example"))
        f2 = M(r"\text{latency}", r"\approx", r"0.2\,\text{s}", "+", r"0.02\,\text{s}", r"\times", "499", font_size=60).move_to(f1)
        self.play(TransformMatchingTex(f1, f2), run_time=1.3)
        self.go(self.q("ten"))
        f3 = M(r"\text{latency}", r"\approx", r"10.2\,\text{s}", font_size=72, color=LIME).move_to(f2)
        self.play(TransformMatchingTex(f2, f3), run_time=.9)
        self.play(Circumscribe(f3, color=LIME), run_time=.7)
        self.end()


class S06(Base):
    SID = "s06"

    def construct(self):
        self.kicker()
        self.go(self.q("gpu"))
        mem = RoundedRectangle(width=3.2, height=3.6, corner_radius=.2, stroke_color=MINT, fill_color=CARD, fill_opacity=1).shift(LEFT * 4.3 + DOWN * .2)
        cmp_ = RoundedRectangle(width=3.2, height=3.6, corner_radius=.2, stroke_color=LIME, fill_color=CARD, fill_opacity=1).shift(RIGHT * 2.3 + DOWN * .2)
        ml = T("memory", 36, MINT).next_to(mem, UP, buff=.25); cl = T("compute", 36, LIME).next_to(cmp_, UP, buff=.25)
        self.play(DrawBorderThenFill(mem), DrawBorderThenFill(cmp_), FadeIn(ml), FadeIn(cl), run_time=1.2)
        self.go(self.q("compute"))
        cores = VGroup(*[Square(.36, stroke_width=0, fill_color=LIME, fill_opacity=.25) for _ in range(36)]).arrange_in_grid(6, 6, buff=.08).move_to(cmp_)
        cval = M(r"\approx 10^{15}\ \tfrac{\text{ops}}{\text{s}}", 40, LIME).next_to(cmp_, DOWN, buff=.35)
        self.play(LaggedStart(*[FadeIn(c) for c in cores], lag_ratio=.02), run_time=.8)
        self.play(LaggedStart(*[c.animate(rate_func=there_and_back).set_fill(LIME, 1) for c in cores], lag_ratio=.03), Write(cval), run_time=1.6)
        self.go(self.q("bandwidth"))
        pipe = Line(mem.get_right(), cmp_.get_left(), color=MINT, stroke_width=14, stroke_opacity=.35)
        mval = M(r"\approx 3\times 10^{12}\ \tfrac{\text{bytes}}{\text{s}}", 40, MINT).next_to(pipe, DOWN, buff=1.6)
        self.play(Create(pipe), Write(mval), run_time=1.2)
        self.go(self.q("move"))
        t = ValueTracker(0)
        packets = VGroup(*[Square(.18, stroke_width=0, fill_color=MINT, fill_opacity=1) for _ in range(6)])

        def upd(g):
            for k, p in enumerate(g):
                f = (t.get_value() + k / 6) % 1
                p.move_to(pipe.point_from_proportion(f))
        packets.add_updater(upd)
        self.add(packets)
        self.play(t.animate.set_value(4), run_time=self.q("ratio") - self.q("move") - .3, rate_func=linear)
        packets.clear_updaters()
        self.go(self.q("ratio"))
        grp = VGroup(mem, cmp_, ml, cl, cores, cval, pipe, mval, packets)
        self.play(grp.animate.scale(.55).to_edge(UP, buff=1.1), run_time=.9)
        f = M(r"\text{arithmetic intensity} = \frac{\text{operations}}{\text{bytes moved}}", font_size=64).shift(DOWN * 1.8)
        self.play(Write(f), run_time=1.5)
        self.go(self.q("decides"))
        self.play(Circumscribe(f, color=FG), run_time=1.2)
        self.end()


class S07(Base):
    SID = "s07"

    def construct(self):
        self.kicker()
        self.go(self.q("weight"))
        w = Square(.6, stroke_width=0, fill_color=MINT, fill_opacity=1).shift(LEFT * 5.4)
        wl = T("one weight", 30, MINT).next_to(w, DOWN, buff=.3)
        self.play(FadeIn(w, scale=.5), FadeIn(wl), run_time=.7)
        self.go(self.q("once"))
        self.play(w.animate.shift(RIGHT * 2.2), wl.animate.shift(RIGHT * 2.2), run_time=.9)
        self.go(self.q("thousand"))
        dots = VGroup(*[Dot(radius=.045, color=LIME) for _ in range(1000)]).arrange_in_grid(25, 40, buff=.09).shift(RIGHT * 2.6 + DOWN * .8)
        lines = VGroup(*[Line(w.get_right(), dots[i].get_center(), stroke_width=1, color=LIME, stroke_opacity=.35) for i in range(0, 1000, 37)])
        self.play(LaggedStart(*[Create(l) for l in lines], lag_ratio=.03), LaggedStart(*[FadeIn(d) for d in dots], lag_ratio=.0015), run_time=1.6)
        lab = T(r"$\times\,1000$ tokens", 40, LIME).next_to(dots, DOWN, buff=.35)
        self.play(FadeIn(lab, shift=UP * .2), run_time=.5)
        self.go(self.q("lot"))
        f = M(r"\frac{\text{ops}}{\text{byte}}", r"\approx 1000", r"\gg 300", font_size=56).to_edge(UP, buff=1.3)
        self.play(Write(f[0:2]), run_time=.9)
        self.play(FadeIn(f[2], shift=LEFT * .2), run_time=.5)
        self.go(self.q("bound"))
        stamp = T(r"\textbf{compute-bound}", 64, LIME).to_edge(DOWN, buff=.5)
        self.play(FadeIn(stamp, scale=1.4), run_time=.6)
        self.end()


class S08(Base):
    SID = "s08"

    def construct(self):
        self.kicker()
        self.go(self.q("opposite"))
        hbm = Rectangle(width=2.0, height=4.4, stroke_color=MINT, fill_color=MINT, fill_opacity=.5).shift(LEFT * 5 + DOWN * .2)
        hl = T("all weights", 30, MINT).next_to(hbm, UP, buff=.25)
        tok = Dot(radius=.16, color=LIME).shift(RIGHT * .2 + DOWN * .2)
        tl = T("1 token", 30, LIME).next_to(tok, DOWN, buff=.3)
        self.play(FadeIn(hbm), FadeIn(hl), run_time=.7)
        self.go(self.q("read"))
        stream = VGroup(*[Square(.14, stroke_width=0, fill_color=MINT, fill_opacity=1) for _ in range(24)])
        tt = ValueTracker(0)
        path = Line(hbm.get_right(), tok.get_left())

        def upd(g):
            for k, p in enumerate(g):
                f = (tt.get_value() + k / 24) % 1
                p.move_to(path.point_from_proportion(f) + UP * .35 * np.sin(k * 2.3))
        stream.add_updater(upd); self.add(stream)
        self.play(FadeIn(tok), FadeIn(tl), tt.animate.set_value(1.2), run_time=1.6, rate_func=linear)
        self.go(self.q("cache"))
        kv = Rectangle(width=2.0, height=.6, stroke_color=LIME, fill_color=LIME, fill_opacity=.5).next_to(hbm, DOWN, buff=.15)
        kvl = T("+ KV cache", 26, LIME).next_to(kv, DOWN, buff=.15)
        self.play(FadeIn(kv), FadeIn(kvl), tt.animate.set_value(2.4), run_time=1.2, rate_func=linear)
        self.go(self.q("just"))
        self.play(Flash(tok, color=LIME), tt.animate.set_value(3.2), run_time=1, rate_func=linear)
        stream.clear_updaters()
        self.go(self.q("model"))
        a = M(r"8\times10^{9}", r"\times", r"2\ \text{bytes}", font_size=54).to_edge(RIGHT, buff=.8).shift(UP * 1.8)
        self.play(FadeOut(stream), Write(a), run_time=1.1)
        self.go(self.q("gb"))
        b = M(r"=16\ \text{GB}", font_size=60, color=MINT).next_to(a, DOWN, buff=.4).align_to(a, LEFT)
        self.play(Write(b), run_time=.8)
        self.go(self.q("bw"))
        c = M(r"\div\ 3\ \text{TB/s}", font_size=54).next_to(b, DOWN, buff=.4).align_to(a, LEFT)
        self.play(Write(c), run_time=.8)
        self.go(self.q("ms"))
        d = M(r"\approx 5.3\ \text{ms}", font_size=72, color=LIME).next_to(c, DOWN, buff=.5).align_to(a, LEFT)
        self.play(Write(d), run_time=.8)
        self.play(Circumscribe(d, color=LIME), run_time=.9)
        self.go(self.q("idle"))
        bar_bg = Rectangle(width=4, height=.3, stroke_color=BORDER, fill_color=CARD, fill_opacity=1).next_to(tl, DOWN, buff=.8)
        bar = Rectangle(width=4, height=.3, stroke_width=0, fill_color=RED, fill_opacity=.9).move_to(bar_bg, aligned_edge=LEFT)
        bl = T(r"compute busy", 26, SUB).next_to(bar_bg, UP, buff=.15)
        self.play(FadeIn(bar_bg), FadeIn(bl), FadeIn(bar), run_time=.4)
        self.play(bar.animate.stretch_to_fit_width(.16).align_to(bar_bg, LEFT), run_time=1.2)
        self.go(self.q("bound"))
        stamp = T(r"\textbf{memory-bound}", 64, MINT).to_edge(DOWN, buff=.4)
        self.play(FadeIn(stamp, scale=1.4), run_time=.6)
        self.end()


class S09(Base):
    SID = "s09"

    def construct(self):
        self.kicker()
        ax = Axes(x_range=[0, 10, 1], y_range=[0, 6, 1], x_length=10, y_length=5.4, tips=True,
                  axis_config={"color": SUB, "include_ticks": False}).shift(DOWN * .4 + LEFT * .3)
        self.go(self.q("chart"))
        self.play(Create(ax), run_time=1.2)
        self.go(self.q("x"))
        xl = T(r"arithmetic intensity (ops / byte)", 30, SUB).next_to(ax.x_axis, DOWN, buff=.3)
        self.play(Write(xl), run_time=.9)
        self.go(self.q("y"))
        yl = T(r"performance (ops / s)", 30, SUB).rotate(PI / 2).next_to(ax.y_axis, LEFT, buff=.3)
        self.play(Write(yl), run_time=.9)
        ridge = 4.4
        self.go(self.q("slope"))
        slope = ax.plot(lambda x: x * 5 / ridge, x_range=[0, ridge], color=MINT, stroke_width=6)
        self.play(Create(slope), run_time=1.6)
        self.go(self.q("memory"))
        area1 = ax.get_area(slope, x_range=[0, ridge], color=MINT, opacity=.18)
        ml = T(r"memory-bound", 34, MINT).move_to(ax.c2p(2.6, 1.3))
        self.play(FadeIn(area1), Write(ml), run_time=.9)
        self.go(self.q("roof"))
        roof = ax.plot(lambda x: 5, x_range=[ridge, 9.6], color=LIME, stroke_width=6)
        self.play(Create(roof), run_time=1.4)
        self.go(self.q("compute"))
        area2 = ax.get_area(roof, x_range=[ridge, 9.6], color=LIME, opacity=.12)
        cl = T(r"compute-bound", 34, LIME).move_to(ax.c2p(7, 2.6))
        self.play(FadeIn(area2), Write(cl), run_time=.9)
        self.go(self.q("decode"))
        xt = ValueTracker(.2)
        dd = always_redraw(lambda: Dot(ax.c2p(xt.get_value(), xt.get_value() * 5 / ridge), radius=.14, color=MINT))
        dl = always_redraw(lambda: T("decode", 32, FG).next_to(dd, UL, buff=.12))
        self.play(FadeIn(dd, scale=.4), FadeIn(dl), run_time=.5)
        self.play(xt.animate.set_value(.7), run_time=1, rate_func=there_and_back_with_pause)
        self.go(self.q("prefill"))
        pd = Dot(ax.c2p(8.2, 5), radius=.14, color=LIME)
        pl = T("prefill", 32, FG).next_to(pd, UP, buff=.18)
        self.play(FadeIn(pd, scale=.4), FadeIn(pl), run_time=.6)
        self.go(self.q("ridge"))
        rd = Dot(ax.c2p(ridge, 5), radius=.16, color=FG)
        dl2 = DashedLine(ax.c2p(ridge, 5), ax.c2p(ridge, 0), color=FG, stroke_width=2)
        rl = T(r"ridge point", 36, FG).next_to(rd, UP, buff=.25)
        self.play(GrowFromCenter(rd), Create(dl2), Write(rl), run_time=1.0)
        self.play(Flash(rd, color=FG), run_time=.8)
        self.end()


class S10(Base):
    SID = "s10"

    def construct(self):
        self.kicker()
        self.go(self.q("picture"))
        h1 = M(r"\downarrow\ \text{TTFT}", 64, MINT).move_to(LEFT * 3.6 + UP * 2)
        h2 = M(r"\downarrow\ \text{TPOT}", 64, LIME).move_to(RIGHT * 3.4 + UP * 2)
        self.go(self.q("ttft"))
        s1 = T(r"make prefill cheaper", 30, SUB).next_to(h1, DOWN, buff=.25)
        self.play(Write(h1), FadeIn(s1), run_time=.9)
        self.go(self.q("prefix"))
        c1 = chip(r"prefix caching", MINT, 38).next_to(s1, DOWN, buff=.5)
        self.play(FadeIn(c1, shift=UP * .2), run_time=.5)
        self.go(self.q("tpot"))
        s2 = T(r"fewer bytes, or more work per byte", 30, SUB).next_to(h2, DOWN, buff=.25)
        self.play(Write(h2), FadeIn(s2), run_time=.9)
        prev = s2
        for n, name in [("quant", "quantization"), ("batch", "batching"), ("spec", "speculative decoding")]:
            self.go(self.q(n))
            c = chip(name, LIME, 38).next_to(prev, DOWN, buff=.4)
            self.play(FadeIn(c, shift=UP * .2), run_time=.5)
            prev = c
        self.go(self.q("next"))
        nx = T(r"next: Chapter 5 \textperiodcentered{} making it fast", 30, SUB).to_edge(DOWN, buff=.6)
        self.play(FadeIn(nx), run_time=.6)
        self.go(self.q("remember"))
        keep = [m for m in self.mobjects]
        self.play(*[FadeOut(m) for m in keep], run_time=.6)
        self.go(self.q("r1"))
        r1 = VGroup(M(r"\text{prefill}", 72, MINT), M(r"\to", 60), T(r"compute-bound", 54), M(r"\to", 60), M(r"\text{TTFT}", 60, MINT)).arrange(RIGHT, buff=.35).shift(UP * .9)
        self.play(LaggedStart(*[FadeIn(x, shift=RIGHT * .2) for x in r1], lag_ratio=.25), run_time=1.4)
        self.go(self.q("r2"))
        r2 = VGroup(M(r"\text{decode}", 72, LIME), M(r"\to", 60), T(r"memory-bound", 54), M(r"\to", 60), M(r"\text{TPOT}", 60, LIME)).arrange(RIGHT, buff=.35).shift(DOWN * .9)
        self.play(LaggedStart(*[FadeIn(x, shift=RIGHT * .2) for x in r2], lag_ratio=.25), run_time=1.4)
        self.end()


CLASSES = {c.SID: c for c in [S01, S02, S03, S04, S05, S06, S07, S08, S09, S10]}


def render_one(args):
    sid, work = args
    global WORK, TL
    WORK = Path(work); TL = json.loads((WORK / "timeline.json").read_text())
    media = WORK / "manim_media" / sid      # per scene: parallel LaTeX runs must not share a tex dir
    # TinyTeX here has no babel-english, which manim's default template loads; this style needs none of it
    tpl = TexTemplate(preamble="\\usepackage{amsmath}\n\\usepackage{amssymb}\n")
    with tempconfig({"tex_template": tpl, "pixel_width": 1920, "pixel_height": 1080, "frame_rate": FPS, "media_dir": str(media),
                     "output_file": sid, "disable_caching": True, "verbosity": "WARNING", "progress_bar": "none"}):
        sc = CLASSES[sid](); sc.render()
        out = Path(sc.renderer.file_writer.movie_file_path)
    row = next(s for s in TL["scenes"] if s["id"] == sid)
    a = 0.0 if sid == "s01" else row["start"]; b = row["start"] + row["dur"]
    if sid == TL["scenes"][-1]["id"]:
        b = TL["total"]
    nframes = round(b * FPS) - round(a * FPS)
    clip = WORK / "manim_clips" / f"{sid}.mp4"; clip.parent.mkdir(exist_ok=True)
    # exact frame count: hold the last frame if short, cut if long; identical encoder params for concat -c copy
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-vf", "tpad=stop_mode=clone:stop_duration=2",
                    "-frames:v", str(nframes), *ENC, "-an", str(clip)], check=True)
    return sid, nframes, DRIFT


def main():
    work = Path(sys.argv[1]).resolve()
    tl = json.loads((work / "timeline.json").read_text())
    sids = sys.argv[2:] or [s["id"] for s in tl["scenes"]]
    with ProcessPoolExecutor(min(10, len(sids))) as ex:
        for sid, n, drift in ex.map(render_one, [(s, str(work)) for s in sids]):
            print(f"{sid}: {n} frames" + (f"  DRIFT {drift}" if drift else ""), file=sys.stderr)
    if all((work / "manim_clips" / f"{s['id']}.mp4").exists() for s in tl["scenes"]):
        lst = work / "manim_clips" / "list.txt"
        lst.write_text("".join(f"file '{s['id']}.mp4'\n" for s in tl["scenes"]))
        out = Path(os.getenv("THAKI_VID_OUT") or work / "3b1b.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(work / "narration.m4a"),
                        "-map", "0:v", "-map", "1:a", "-c", "copy", "-movflags", "+faststart", str(out)], check=True)
        print(f"-> {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
