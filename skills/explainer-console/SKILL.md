---
name: explainer-console
description: Make a narrated explainer video in the "Live Console" style — one continuous simulated product dashboard (HUMAIN dark app UI) whose panels (chat stream, request timeline, metric cards, live telemetry charts, roofline) all read one simulation synced to the narration, guided by a gliding spotlight, lime callouts and overlay cards. Use when asked for a dashboard / product-demo / "show it running" / systems simulation explainer.
---

# explainer-console

Read the thaki-vid README first (pipeline, palette, solved pitfalls).
Template: `<work>/console.html` (created by `thaki-vid new`), a complete worked example.

## Steps

1. `thaki-vid new <work> --style console` — creates `<work>/script.py` and `<work>/console.html`.
2. Write `<work>/script.py` (title, scenes, narration, cue phrases copied verbatim from the narration).
   `thaki-vid narrate <work> --dry-run` checks every cue and prints the character count.
3. `thaki-vid narrate <work>` — voices it once with ElevenLabs (spends credits; cached, reruns are free)
   → `<work>/narration.m4a` + `<work>/timeline.json`. Several styles can share one narration.
4. Rewrite the content of `<work>/console.html` for your topic (guide below); keep its helpers.
5. Preview: `thaki-vid stills <work> --style console --at 12,40,66`
6. Render: `thaki-vid render <work> --style console` → `<work>/console.mp4`, verified automatically
   (1920×1080, 30 fps, frame count = narration length). Quick test: `--end 5`.
7. Look at a frame from every scene before calling it done.

## The three layers

1. **Simulation (`setup`)** — the events the dashboard shows, timed from cues. Here: requests
   `{id, prompt, arrive, pre:[start,end], toks, dec:[time per token]}`; `phase(t)` and
   `util(t)` derive state from them as pure functions of `t`, so charts can sample history
   (`util(t - k)`) without storing anything. For a different domain, replace the event
   model but keep "state = f(t)".
2. **Dashboard (`bg` → `chat/metrics/gantt/gpu/roof`)** — always drawn, never cross-faded
   (it lives in `bg`, not in a scene). Panel rects are in `R` and `MC(k)`; reshape panels to
   the domain (e.g. queue depth, cache hit rate) but keep them reading the simulation.
3. **Guidance (`SCENES`)** — per scene, only what directs attention:
   - `spot(c, t, [[time, rect], ...])` dims everything except a rect; the hole glides between
     rects. `[0,0,0,0]` dims the whole board (use before an overlay card).
   - `notes(c, t, S, [[time, x, y, title, body], ..., [endTime]])` lime callouts, each
     replaced by the next; a bare `[time]` entry ends the previous callout (do this before
     a `panel` appears so they never overlap).
   - `panel(c, t0, t1, t, x, y, w, h, c => { ... })` floating card for concepts the
     dashboard can't show (formulas, internals, toggles).

## Rules
- Slow-motion is honest only if labelled: the top bar shows "slow motion" while a request
  marked `slow: true` runs, and metric cards show real-time values.
- Keep callouts beside the spotlit panel, not on top of it.
- Fonts `F(w,s)` Inter, `M(w,s)` JetBrains Mono; list new sizes in `FONTS`.
- Don't name any helper `overlay` (lib.js reserves it).

## New topics
The dashboard is part of the topic: for a new subject, redesign the simulation (`setup`, `phase`, `util`…) and the panels so they show that subject's system running, then write the guidance layer. Keep the card/spotlight/notes/panel machinery.
Draft with `thaki-vid narrate <work> --silent` (free, estimated timings) before voicing.
