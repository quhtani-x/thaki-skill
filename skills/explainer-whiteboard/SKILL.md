---
name: explainer-whiteboard
description: Make a narrated explainer video in the whiteboard style — the board blocks (title, bullets, solve, graph) used free-form, with diagrams drawn stroke by stroke, handwritten notes and KaTeX, in HUMAIN light colours, every element starting on its spoken word. Use when asked for a whiteboard / hand-drawn style explainer, or to restyle an existing explainer narration as a whiteboard.
---

# explainer-whiteboard

Read the thaki-vid README first: the shared script → narrate → render →
verify pipeline, the palette, and the pitfalls already solved. Template: `<work>/build_board.py`
(created by `thaki-vid new`), a complete worked example ("How a token is made").

## Steps

1. `thaki-vid new <work> --style whiteboard` — creates `<work>/script.py` and `<work>/build_board.py`.
2. Write `<work>/script.py` (title, scenes, narration, cue phrases copied verbatim from the narration).
   `thaki-vid narrate <work> --dry-run` checks every cue and prints the character count.
3. `thaki-vid narrate <work>` — voices it once with ElevenLabs (spends credits; cached, reruns are free)
   → `<work>/narration.m4a` + `<work>/timeline.json`. Several styles can share one narration.
4. Rewrite the content of `<work>/build_board.py` for your topic (guide below); keep its helpers.
5. Preview: `thaki-vid stills <work> --style whiteboard --at 12,40,66`
6. Render: `thaki-vid render <work> --style whiteboard` → `<work>/whiteboard.mp4`, verified automatically
   (1920×1080, 30 fps, frame count = narration length). Quick test: `--end 5`.
7. Look at a frame from every scene before calling it done.

## Authoring sections

`add(id, start_abs, scene)` appends a board section; it runs until the next section's start.
The first section starts at 0.0. You may split one narration scene into several sections at
a cue (e.g. `s01a` title, `s01b` bullets from `C("s01","stream") - .3`). `C(sid, cue)` is the
absolute cue time; `SC[sid]["start"]` the scene start.

- **title**: `dict(visual_type="title", heading=..., course=...)`
- **bullets**: `dict(visual_type="bullets", slideTitle=..., _items=[(text, abs_time), ...])`
  — "Label: rest" renders the label bold.
- **solve** (equations written left to right): `dict(visual_type="solve", slideTitle=...,
  _eqs=[(latex, abs_time), ...])`. `\hl{...}` sweeps a mint highlight after writing.
  Half-width: two solve sections sit side by side.
- **graph = the free-form canvas**: `graph(sid, title, stages, items, start)`.
  - Coordinates: x 0–100, y 0–56, **y up**. Axes are off; draw your own.
  - `stages`: `(note_title, abs_time, latex_or_None[, dur])` — each writes a note in the right
    column at its cue; `dur` (default 2.4 s) is how long its items take to draw.
  - Items name a stage by index and draw over the fraction `a=(start, end)` of that stage:
    `P(pts, s, a, tone, w, heads=True|dash=True)` path/arrow, `rect(x,y,w,h)` gives a box
    path, `T(x, y, text, s, a, size, tone, bold, anchor)` text, `D(x, y, s, a, r, tone)` dot.
  - Tones: `ink`, `muted`, `green` (deep green), `blue` (mint-green), `red`.
  - Stagger many small items with increasing `a` (e.g. a grid drawn column by column).

Good diagram vocabulary (see the reference): boxes + arrows for flows, thin rect stacks for
layers, small square grids for caches/matrices, brackets made from 4-point paths, a ring of
11 points for a circled highlight, dashed paths for "reads from".

## Checks that catch real problems
- Labels too small: `T()` scales sizes ×1.3 for video; keep sizes ≥ 15.
- Text colliding with drawings: check stills at every section's busiest moment.
- Sections taller than a page are scaled down by the board; prefer splitting at a cue.

## New topics
The sections in the template are example content: replace all of them. The graph block is a blank 100×56 canvas, so curves (sample a function into points), cycles, flows, apparatus and maps are all paths + text. Bullets and solve blocks carry any text or LaTeX.
Draft with `thaki-vid narrate <work> --silent` (free, estimated timings) before voicing.
