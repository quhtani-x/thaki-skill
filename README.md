# thaki-vid-gen

Narrated explainer videos in five visual styles. Write one script, voice it once with
ElevenLabs, and render it as any (or all) of the styles. Every animation starts on the
word that introduces it, because each style reads the same word-timed `timeline.json`.

| Style | Look |
|---|---|
| `whiteboard` | hand-drawn board: diagrams drawn stroke by stroke, handwritten notes, KaTeX equations (light) |
| `3b1b` | 3Blue1Brown-style Manim: LaTeX, morphing transforms, graphs built on screen (dark) |
| `neon` | glowing schematic diagrams on near-black, data as flowing particles (dark) |
| `editorial` | magazine spread: big serif kinetic type + flat Swiss-grid infographics (light) |
| `console` | a simulated live product dashboard, guided by a spotlight and callouts (dark) |

Default palette: HUMAIN (mint `#00D49C`, deep green `#00795A`, lime `#D0F94A` on `#0A0F0D`).
Output: 1920×1080, 30 fps H.264 + AAC.

## Install

The repository is private: you need read access to it (and `gh auth login` or a git
credential) for `pip install git+https://...` to work.

```bash
pip install "git+https://github.com/quhtani-x/thaki-vid-gen"            # whiteboard, neon, editorial, console
pip install "thaki-vid-gen[3b1b] @ git+https://github.com/quhtani-x/thaki-vid-gen"   # + the Manim style
playwright install chromium        # or have Google Chrome installed; it is used automatically
thaki-vid doctor                   # checks ffmpeg, browser, ElevenLabs settings, Manim/LaTeX
```

Needs Python ≥ 3.10 and `ffmpeg`. The `3b1b` style also needs a LaTeX install
(TeX Live, MacTeX or TinyTeX) and Manim's system libraries (cairo, pango).

ElevenLabs: set `ELEVENLABS_API_KEY` and `ELEVENLABS_VOICE_ID` in the environment or in a
`.env` file in the current or work directory. Optional `ELEVENLABS_MODEL`
(default `eleven_multilingual_v2`; `eleven_v3`/`eleven_v4` also work).

## Make a video

```bash
thaki-vid new my-video --style neon          # script.py + neon.html (a full worked example)
# edit my-video/script.py: your title, scenes, narration and cue phrases
thaki-vid narrate my-video --dry-run         # checks every cue, prints the character count (no cost)
thaki-vid narrate my-video --silent          # free draft: estimated timings + silent track, preview everything
thaki-vid narrate my-video                   # voices it once -> narration.m4a + timeline.json
# edit my-video/neon.html: one scene function per narration scene
thaki-vid stills my-video --style neon --at 10,40,90
thaki-vid render my-video --style neon       # -> my-video/neon.mp4, verified automatically
```

Same narration, another style: `thaki-vid new my-video --style editorial`, edit
`editorial.html`, `thaki-vid render my-video --style editorial`. No new voice cost.

The templates contain a complete ~4.5-minute example, *How a token is made* (prefill vs
decode, TTFT/TPOT, compute- vs memory-bound) — render it as-is first to see each style:
`thaki-vid new demo && thaki-vid narrate demo && thaki-vid render demo --style console`.

## Interactive web page

```bash
thaki-vid page my-video                       # -> my-video/page.html
thaki-vid page my-video --styles neon,editorial
```

Instead of (or as well as) an MP4, build a long-form interactive explainer: one section per
scene with its narration as a clickable transcript, the scene's animation running **live**
in the browser, Play / Pause / Step / Replay, a caption for every step (the sentence that
introduces it), a progress bar per step, an optional "Key idea" callout, a sticky section
menu, **Play all**, and a switcher between every style you have in the work dir. Space
plays/pauses, → steps.

The live styles (neon, editorial, console, whiteboard) and the narration are embedded, so
the page is a single file (needs internet only for web fonts). The 3b1b style plays the
matching stretch of `<work>/3b1b.mp4`, which must stay next to the page.
Optional script fields for the page: `INTRO` (line under the title) and per scene
`kicker` and `takeaway`; they never change the narration (no voice cost).

## The script

```python
TITLE = "How a Token Is Made"
SUBTITLE = "Learn Inference · Chapters 0–2"
SCENES = [
    dict(id="s01", title="How a token is made",
         narration="Every time you send a prompt to a language model, the answer comes back one token at a time. ...",
         cues=dict(prompt="Every time you send", stream="one token at a time")),
    ...
]
```

- ~150 words per minute; 8–12 scenes, one idea each.
- A **cue** names the moment an animation starts: a phrase copied verbatim from that scene's
  narration. The build stops if a cue is not in the spoken alignment — nothing is ever
  paced evenly by accident.
- Write numbers as words, and spell initialisms with spaces ("T T F T", "G P U") so the
  voice spells them.
- Narration is cached by text hash in `<work>/tts`: rerunning with unchanged scenes is free.

## Scope, blocks and extending

Built for the four *Learn Inference* lessons (`TOPICS.md`): a library of LLM-inference diagram
blocks — tokens, softmax, matmul, KV cache, GPU memory, batching, roofline, benchmarks,
quantization, speculative decoding, prefix caching, parallelism, other model types,
autoscaling, rollouts. `thaki-vid blocks` opens a live gallery. Everything is open for
extension (`CONTRIBUTING.md`): your own blocks (`<work>/blocks/*.js`), images (`<work>/assets/`),
colours (`thaki-vid theme <work>`, HUMAIN by default), new styles (`thaki-vid new <work> --style
mine`) and new skills (`skills/_template`). `thaki-vid build <work>` always ends in `index.html`.

## Any topic within that scope

The templates contain one worked example; every new topic gets its own scene content (the
pipeline, timing, renderers and page are topic-agnostic). `skills/thaki-skill` explains what to
keep and what to write, and `narrate --silent` lets you build and check the visuals before paying
for the voice.

## Styles in depth

Each style has an authoring guide written as an agent skill in `skills/` (scene helpers,
layout, timing rules, pitfalls). They also work as Claude Code skills: copy the folders to
`~/.claude/skills/` or a project's `.claude/skills/`, then ask for "an explainer about X in
the neon style".

## Things that are handled for you

- Frame-exact output: each renderer produces exactly `round(total × 30)` frames, segments
  share identical encoder settings and are joined without re-encoding; `thaki-vid render`
  checks size, frame rate, frame count and audio when it finishes (`thaki-vid verify` too).
- Headless Chrome sometimes reports a 1920×993 viewport; captures are pinned to 1920×1080.
- Canvas fonts are loaded and warmed before the first frame (list every face in `FONTS`).
- ElevenLabs over IPv6 stalls on some networks; requests prefer IPv4 (`THAKI_VID_IPV4=0` to disable).
- Manim: parallel scene renders use separate LaTeX dirs; a lean TeX template avoids
  `babel` language packages; late animations are reported as `DRIFT`.

## Layout

```
src/thaki_vid/
  cli.py            thaki-vid command
  narrate.py        script -> ElevenLabs -> narration.m4a + timeline.json
  elevenlabs.py     minimal client (with-timestamps endpoints)
  render_html.py    canvas styles -> MP4 (parallel headless Chrome capture)
  page.py           interactive explainer web page (live styles + narration)
  compose.py        inlines theme + runtime + blocks + your blocks/assets into a style
  styles/blocks.js  the LLM-inference block library;  gallery.py  `thaki-vid blocks`
  theme.json        HUMAIN palette (default)
  styles/           lib.js runtime + neon / editorial / console templates
  whiteboard/       board.html, renderer, HUMAIN theme, vendored KaTeX (MIT)
  templates/        script.py, whiteboard_build.py, scenes_3b1b.py
skills/             one authoring guide per style
tests/              offline tests (pytest)
```

## License

Apache-2.0 (see `LICENSE`). Vendored KaTeX is MIT (`src/thaki_vid/whiteboard/vendor/KATEX_LICENSE.txt`).
