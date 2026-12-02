---
name: explainer-neon
description: Make a narrated explainer video in the "Neon Circuit" style — HUMAIN dark mode, lime and mint glowing schematic diagrams on near-black, data drawn as flowing particles, stamps like COMPUTE-BOUND — on canvas, each animation starting on its spoken word. Use when asked for a neon / dark tech / glowing schematic explainer.
---

# explainer-neon

Read the thaki-vid README first (pipeline, palette, solved pitfalls).
Template: `<work>/neon.html` (created by `thaki-vid new`), a complete worked example.

## Steps

1. `thaki-vid new <work> --style neon` — creates `<work>/script.py` and `<work>/neon.html`.
2. Write `<work>/script.py` (title, scenes, narration, cue phrases copied verbatim from the narration).
   `thaki-vid narrate <work> --dry-run` checks every cue and prints the character count.
3. `thaki-vid narrate <work>` — voices it once with ElevenLabs (spends credits; cached, reruns are free)
   → `<work>/narration.m4a` + `<work>/timeline.json`. Several styles can share one narration.
4. Rewrite the content of `<work>/neon.html` for your topic (guide below); keep its helpers.
5. Preview: `thaki-vid stills <work> --style neon --at 12,40,66`
6. Render: `thaki-vid render <work> --style neon` → `<work>/neon.mp4`, verified automatically
   (1920×1080, 30 fps, frame count = narration length). Quick test: `--end 5`.
7. Look at a frame from every scene before calling it done.

## Writing a scene

```js
s03(c, t, S) {
  const q = id => cue("s03", id); kicker(c, S, t);          // "03 —— SCENE TITLE"
  const p = P(t, q("parallel"), .8, Ez.inOut);              // 0→1 from the cue over 0.8 s
  stack(c, 520, 260, 760, 470, 6, k => 0, p);               // layer slabs; the fn returns 0..1 glow per layer
  label(c, "every token, in parallel", 900, 236, P(t, q("parallel"), .5), { align: "center", color: PAL.fg });
},
```

- Pure function of `t`: no state, no `Date`, no randomness except `rnd(i)` (deterministic).
- Time helpers: `P(t, t0, dur, ease)`, `Ez.{out,inOut,back,elastic,lin}`, `cue(sid, name)`,
  `S.start/S.dur`. Scenes cross-fade automatically at every boundary.
- Drawing helpers: `txt`, `rr` (rounded rect path), `polyline/arrow(c, pts, p)` (partial
  stroke), `along(pts, f)` (point on a path, for particles), `hexA`, `mix`.
- Neon components: `kicker`, `pill`, `glowLine(c, pts, p, col, w, head)`, `stamp(text)`,
  `stack(...)` layer slabs, `kvGrid(...)` cell grids, `meters(...)` compute/bandwidth bars,
  `gpuSide`, `phaseTabs`, `recap` cards, `typed(s, t, t0, cps)` typing.
- Fonts: `HF(weight, size)` Space Grotesk, `MF(weight, size)` JetBrains Mono. A new size or
  weight must be added to `FONTS` or it renders in a fallback serif.
- Glow is `shadowBlur` — keep it on accents, not body text, or the frame turns to mush.
- Particles: `((t - t0) * speed + j / n) % 1` along a path gives endless deterministic flow.

## New topics
Every function in `SCENES` is example content. For a new topic write new scene functions from the helpers; `kicker`, `pill`, `glowLine`, `stamp`, `recap` are generic, `stack`/`kvGrid`/`meters`/`gpuSide` are inference-flavoured — reuse them only when they truly fit.
Draft with `thaki-vid narrate <work> --silent` (free, estimated timings) before voicing.
