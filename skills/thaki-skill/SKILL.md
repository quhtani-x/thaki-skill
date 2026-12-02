---
name: thaki-skill
description: End-to-end explainer production with thaki-vid for the Learn Inference lessons (how a token is made; the hardware and software; making it fast; other models and production). From a topic or its source chapters, write a narrated script, voice it once with ElevenLabs, and produce every requested style (whiteboard, 3Blue1Brown-style Manim, neon, editorial, live console) as a verified 1080p MP4 plus an interactive explainer web page (live animations, step-through, clickable transcript, style switcher) and optional per-style pages. Use whenever asked to make an explainer video, an animated lesson, an interactive explainer page, or "do the thaki thing" for a topic.
---

# thaki-skill — topic in, videos + interactive pages out

This is the entry point. **Scope:** the four Learn Inference topics in `TOPICS.md` (LLM inference:
tokens, matrices, GPUs, serving). `TOPICS.md` maps every thing to animate to a ready block;
`thaki-vid blocks` shows them all live. Anything a lesson needs that no block draws, write as a
free-form block in `<work>/blocks/*.js` (CONTRIBUTING.md) — same theme, same timing. The per-style authoring guides are the sibling skills
`explainer-whiteboard`, `explainer-3b1b`, `explainer-neon`, `explainer-editorial`,
`explainer-console`, and `explainer-page` for the web page — open the ones you use.

## 0. Setup (once per machine)
- `thaki-vid doctor`. If `thaki-vid` is missing:
  `pip install "thaki-vid-gen[3b1b] @ git+https://github.com/quhtani-x/thaki-skill"` and `playwright install chromium` unless Google Chrome is installed.
- ElevenLabs: `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID` (env or `.env`). Missing → stop and ask;
  it is the only thing that can't be worked around.

## 1. Decide (don't ask unless the request leaves it genuinely open)
- **Styles**: what the user named; otherwise all five. **Length**: ~150 spoken words per minute;
  default 4–5 minutes (8–12 scenes). **Language**: the user's; on-screen terms stay as written.
- **Outputs** (default all): `<style>.mp4` per style, `page.html` (all styles, switcher), and on
  request one page per style.
- **Money**: narration is the only spend (≈ the character count `narrate --dry-run` prints).
  Voicing once is covered by asking for a video; anything beyond one pass of a ~5-minute
  script (re-voicing after edits, much longer scripts) — say the character count first.

## Any topic — what is generic and what you write
Everything except scene content is topic-agnostic: script format, narration, cue timing,
rendering, verification and the page. The templates ship ONE worked example (an inference
lesson); **for every new topic you replace all of its scene content** — never ship a template
scene unchanged, and never bend a new topic to fit the example's diagrams.
- Keep: the palette, fonts, helpers, layout grid, `folio`/`kicker` chrome, the build/writer code.
- Replace: `SCENES` (canvas styles), the section code (whiteboard), the scene classes (3b1b), and in
  `console` the simulation + panels too (the console is a dashboard OF THE TOPIC: a lab monitor,
  a market ticker, a reactor panel… whatever system the topic is about).
- Map each idea to a visual the narration can point at: a quantity → a chart or a big number; a
  process → boxes and arrows drawn in order; a comparison → two curves or two cards; a mechanism →
  a labelled diagram that changes state on each cue. One visual change per cue.
- Draft for free first: `thaki-vid narrate <work> --silent` writes estimated timings and a silent
  track, so stills, renders and the page all work before you pay for the voice. Re-run
  `thaki-vid narrate <work>` (real voice) once the visuals are right; cue times shift slightly, the
  scenes follow automatically.

## 2. Script — `<work>/script.py`
`thaki-vid new <work> --style <each style>` (or `--style all`) creates the script template
(a full worked example) and each style's template. Replace the example:
- `TITLE`, `SUBTITLE`, `INTRO`; `SCENES = [dict(id, title, kicker, takeaway, narration, cues)]`.
- One idea per scene, one idea per sentence. Concrete numbers and a worked example beat adjectives.
- Every **cue** is a phrase copied verbatim from that scene's narration: the moment an animation
  starts, and (in the page) a step whose caption is the sentence containing it. Aim for 4–9 cues
  per scene, at the words that introduce something visual.
- Numbers as words; initialisms spaced ("T T F T") so the voice spells them.
- Source material (PDF/book/notes): extract the claims, keep every number traceable, and say
  in the summary which parts were the source's and which were your framing.
- `thaki-vid narrate <work> --dry-run` must pass (every cue found) before spending.

## 3. Voice — `thaki-vid narrate <work>`
(Draft with `--silent` first, see above.) Cached per scene by text hash: editing one scene re-voices only that scene.

## 4. Visuals — one template per style
Build scenes from the inference blocks first (`B.tokens`, `B.matmul`, `B.kvCache`, `B.gpu`,
`B.batching`, `B.roofline`, `B.quantize`, `B.speculative`, `B.prefixCache`, `B.parallel`,
`B.modality`, `B.autoscale`, `B.rollout`, `B.servingMetric`, `B.requestTimeline`; table in `TOPICS.md`), then add free-form drawing or
your own blocks where a lesson needs more. A new look: `thaki-vid new <work> --style <name>`
starts a custom style from the starter. Colours: HUMAIN unless `<work>/theme.json` (`thaki-vid theme`).
For each style, rewrite the scene content of its template following that style's skill:
`<work>/build_board.py` (whiteboard), `scenes_3b1b.py` (3b1b), `neon.html`, `editorial.html`,
`console.html`. Iterate with stills (`thaki-vid stills <work> --style X --at 10,40,…`, one per
scene at its busiest moment; 3b1b: `thaki-vid render <work> --style 3b1b --scene s03`) and look
at them before rendering. Fix every overlap, clipped label and empty stretch you see.

## 5. Produce — `thaki-vid build <work>` → `<work>/index.html`
Renders every style present to `<work>/<style>.mp4`, verifies each (1920×1080, 30 fps, frame count
= narration length, audio present), and ends with `<work>/index.html`: the interactive page with
every style and download links. `--html-only` skips the MP4s (the page runs the styles live).
- One page per style: `thaki-vid page <work> --styles neon --out <work>/page-neon.html`.
- 3b1b `DRIFT [...]` lines mean an animation started late; shorten run_times before that cue and
  re-render that scene (`--scene sNN`), then `thaki-vid build <work> --styles 3b1b`.

## 6. Check before reporting
- Pull a frame from every scene of every MP4 (`ffmpeg -ss T -i X.mp4 -frames:v 1 f.png`; 2×2
  contact sheets keep it cheap) and look at them.
- Open `page.html` in a browser (Playwright): no page errors, a section animates on Play, Step
  advances "Step k of n", a transcript click seeks, the switcher swaps styles.
- Report: the files (paths), runtime, characters voiced, what you verified, and anything you
  could not check (e.g. you can't listen to the audio — say so).

## Deliverables layout
```
<work>/script.py  timeline.json  narration.m4a     the shared narration
<work>/{whiteboard,3b1b,neon,editorial,console}.mp4
<work>/index.html  [page-<style>.html]             the interactive page (3b1b needs 3b1b.mp4 beside it)
<work>/blocks/*.js  assets/*  theme.json          your own blocks, images, colours (optional)
```
