---
name: explainer-editorial
description: Make a narrated explainer video in the "Editorial" style — HUMAIN light mode magazine spread, the narration's key phrases set in big serif kinetic type on the left, a flat Swiss-grid infographic on the right, deep green and mint with no glow — on canvas, each element starting on its spoken word. Use when asked for an editorial / magazine / kinetic typography / clean light explainer.
---

# explainer-editorial

Read the thaki-vid README first (pipeline, palette, solved pitfalls).
Template: `<work>/editorial.html` (created by `thaki-vid new`), a complete worked example.

## Steps

1. `thaki-vid new <work> --style editorial` — creates `<work>/script.py` and `<work>/editorial.html`.
2. Write `<work>/script.py` (title, scenes, narration, cue phrases copied verbatim from the narration).
   `thaki-vid narrate <work> --dry-run` checks every cue and prints the character count.
3. `thaki-vid narrate <work>` — voices it once with ElevenLabs (spends credits; cached, reruns are free)
   → `<work>/narration.m4a` + `<work>/timeline.json`. Several styles can share one narration.
4. Rewrite the content of `<work>/editorial.html` for your topic (guide below); keep its helpers.
5. Preview: `thaki-vid stills <work> --style editorial --at 12,40,66`
6. Render: `thaki-vid render <work> --style editorial` → `<work>/editorial.mp4`, verified automatically
   (1920×1080, 30 fps, frame count = narration length). Quick test: `--end 5`.
7. Look at a frame from every scene before calling it done.

## Writing a scene

```js
s07(c, t, S) {
  const q = id => cue("s07", id); folio(c, S, t);           // running head + page number + rule
  kinetic(c, t, [[q("weight"), "In prefill, every weight…"], [q("once"), "…loaded once…"],
                 [q("thousand"), "…used a thousand times.", 1]]);   // 1 = green + mint underline
  const lp = P(t, q("lot"), .7);
  if (lp > 0) num(c, "1,000", RX, 880, 150, PAL.green, lp);         // giant serif numeral
},
```

- Layout: type column x 90–890, a hairline gutter at 950, figure column `RX=1010`, `RW=820`.
- `kinetic(c, t, [[time, phrase, highlight?], ...])` — the newest phrase is set huge (serif
  800), earlier ones shrink and grey out above it. Write short, punchy phrases (≤ 7 words),
  not the narration verbatim; a phrase per cue.
- Figure helpers: `num` (big serif numerals), `cap` (sans captions), `box` (flat card),
  `line(c, pts, p, col, w, head)`, `stampFlat(text)` (black bar, mint mono text),
  `tokenGrid(c, t, opts)` (token × layer grid for prefill/decode).
- Fonts: `SER(w,s)` Fraunces, `SANS(w,s)` Inter, `MONO(w,s)` JetBrains Mono — list any new
  weight/size in `FONTS`.
- The look depends on restraint: no glow, no gradients beyond the background wash, one
  accent colour per figure, generous whitespace. Big numbers carry the story.
- Light backgrounds show every overlap — check stills where the kinetic stack is tallest.

## New topics
Every function in `SCENES` is example content. `folio`, `kinetic`, `num`, `cap`, `box`, `line`, `stampFlat` are generic (the running head reads the project's SUBTITLE/TITLE); `tokenGrid` is inference-specific. Charts: map your domain to the figure column with small `x()`/`y()` helpers and draw with `line()`.
Draft with `thaki-vid narrate <work> --silent` (free, estimated timings) before voicing.
