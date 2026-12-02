---
name: explainer-3b1b
description: Make a narrated 3Blue1Brown-style explainer video in Manim — LaTeX typography, words morphing into numbers, equations rewriting themselves (TransformMatchingTex), graphs and areas built on screen — in the HUMAIN dark palette, each animation starting on its spoken word. Use when asked for a 3b1b / Manim / mathematical-animation style explainer.
---

# explainer-3b1b

Read the thaki-vid README first (pipeline, palette, solved pitfalls —
especially the Manim ones). Template: `<work>/scenes_3b1b.py` (created by `thaki-vid new`), a complete worked example.

## Steps

1. `thaki-vid new <work> --style 3b1b` — creates `<work>/script.py` and `<work>/scenes_3b1b.py`.
2. Write `<work>/script.py` (title, scenes, narration, cue phrases copied verbatim from the narration).
   `thaki-vid narrate <work> --dry-run` checks every cue and prints the character count.
3. `thaki-vid narrate <work>` — voices it once with ElevenLabs (spends credits; cached, reruns are free)
   → `<work>/narration.m4a` + `<work>/timeline.json`. Several styles can share one narration.
4. Rewrite the content of `<work>/scenes_3b1b.py` for your topic (guide below); keep its helpers.
5. Preview: `thaki-vid render <work> --style 3b1b --scene s03     # one scene clip in <work>/manim_clips/`
6. Render: `thaki-vid render <work> --style 3b1b` → `<work>/3b1b.mp4`, verified automatically
   (1920×1080, 30 fps, frame count = narration length). Quick test: `--end 5`.
   Read the `DRIFT [...]` lines it prints: (scene, cue, seconds late). Shorten run_times before that cue.
7. Look at a frame from every scene before calling it done.

## Writing a scene

```python
class S05(Base):
    SID = "s05"
    def construct(self):
        self.kicker()                      # "05  Scene title" top-left
        self.go(self.q("total"))           # wait until the cue word (scene-local time)
        f1 = M(r"\text{latency}", r"\approx", r"\text{TTFT}", "+", r"\text{TPOT}", font_size=60)
        self.play(Write(f1), run_time=1.2)
        self.go(self.q("example"))
        f2 = M(r"\text{latency}", r"\approx", r"0.2\,\text{s}", "+", r"0.02\,\text{s}", font_size=60).move_to(f1)
        self.play(TransformMatchingTex(f1, f2), run_time=1.0)
        self.end()                         # fade out and pad to the exact scene length
```

- `T(tex, size, color)` = `Tex` (text, Computer Modern); `M(*parts, size, color)` = `MathTex`
  with numbers as size and `#rrggbb` as colour. Keep each part brace-balanced.
- `chip(text, color)` rounded label; `grid(rows, cols, size, color, opacity)` square grids;
  colours `BG LIME MINT FG SUB RED CARD BORDER`.
- 3b1b moves that read well: `ReplacementTransform(word.copy(), number)`,
  `TransformMatchingTex`, `TransformFromCopy(..., path_arc=-PI/3)`, `Circumscribe`, `Flash`,
  `LaggedStart(...)` waves across layers, `ValueTracker` + updaters for flowing particles,
  `Axes.plot` + `get_area` for charts, `always_redraw` dots sliding along a curve,
  `Integer` counters driven by a `ValueTracker`.
- Text revealed word by word: build ONE `Tex(*words)` (spaces as `~`) and fade parts in.
- Every `self.go(cue)` must be reachable: the sum of run_times since the previous cue must be
  shorter than the gap, or that animation starts late (DRIFT).
- Last scene: `end()` pads to the track total.

## New topics
The scene classes are example content: write new ones per topic. `T`, `M`, `chip`, `grid`, `Base.go/end/kicker` are generic; Manim's own Axes, NumberPlane, graphs and transforms cover most subjects.
Draft with `thaki-vid narrate <work> --silent` (free, estimated timings) before voicing.
