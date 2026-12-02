# Extending thaki-vid

Everything below works per project (a work dir) without touching the package, and the same
files can be contributed back as built-ins. Defaults: the HUMAIN theme, the inference blocks.

## 1. Blocks — new diagrams (most common)
**Scope:** the built-in library holds only LLM-inference blocks for the four lessons in TOPICS.md
(a test enforces the list). General-purpose blocks are never added to it. A block you need for
your own lesson lives in your work dir and stays yours.

A block is a function that draws one diagram at time `t`. Put it in `<work>/blocks/<name>.js`;
every canvas style in that work dir, the interactive page and the gallery pick it up.

```js
// <work>/blocks/gpu_util.js — GPU utilisation for one phase
B.gpuUtil = (c, t, o) => {
  const K = bp(o);                                  // theme colours: primary, accent, fg, sub, card, muted, border, error…
  const v = (o.value || .8) * P(t, o.t0 || 0, 1.2, Ez.out);   // 0 -> value, starting at t0
  c.save(); c.lineWidth = 22; c.strokeStyle = K.muted; c.beginPath(); c.arc(o.x, o.y, 120, Math.PI, 2 * Math.PI); c.stroke();
  c.strokeStyle = K.primary; c.beginPath(); c.arc(o.x, o.y, 120, Math.PI, Math.PI * (1 + v)); c.stroke(); c.restore();
  txt(c, Math.round(v * 100) + "%", o.x, o.y - 10, { font: "700 40px 'JetBrains Mono'", color: K.fg, align: "center" });
};
```
Rules: a pure function of `t` (no state, no `Date`, randomness only via `rnd(i)`); colours from
`bp(o)`, never hex; start times from `o.t0` (callers pass `cue("s03", "name")`); options object
only, no positional args; don't use `mode` for anything but light/dark. Check it with
`thaki-vid blocks --work <work>` (your block gets a card) and stills.
Helpers from the runtime: `P`, `Ez`, `clamp`, `lerp`, `rr`, `txt`, `measure`, `polyline`, `arrow`,
`along`, `hexA`, `mix`, `rnd`, `img`, `fmt`.

## 2. Images
Drop PNG/JPG/SVG files in `<work>/assets/`. They are embedded and preloaded; draw one with
`img(c, "<file name without extension>", x, y, w, h, alpha)` (or `kit` it into a block).

## 3. Theme
`thaki-vid theme <work>` copies the HUMAIN theme to `<work>/theme.json`; change any token.
`dark` is used by neon, console and 3b1b-style pages, `light` by editorial and whiteboard pages.
Canvas styles read it through `themed("dark"|"light", {...})`; blocks through `bp(o)`.

## 4. Styles
`thaki-vid new <work> --style mystyle` creates `mystyle.html` from the starter (or from
`THAKI_VID_STYLE_PATH/<name>.html` if you keep a library of styles). It is a normal canvas style:
`render`, `stills`, `page`, `build` all handle it. Contract: load `<script src="lib.js"></script>`,
define `FONTS`, `PAL` (via `themed`), `bg(c, t)` and `SCENES` (one function per scene id, plus
`_default`).

## 5. Skills
Agent guides live in `skills/<name>/SKILL.md`. Start from `skills/_template/SKILL.md`; keep the
front matter (`name`, `description` — when to use it), list the exact commands, and record the
pitfalls you hit. Copy skills into `~/.claude/skills/` (or a project's `.claude/skills/`) to use them.

## 6. Contributing back
New built-in blocks go in `src/thaki_vid/styles/blocks.js` with a demo line in `gallery.py`
(`DEMOS`) and their name in `INFERENCE_BLOCKS` in `tests/test_smoke.py`. Only LLM-inference blocks
for the TOPICS.md lessons are accepted; general-purpose ones are not. Run `pytest` and
`thaki-vid blocks` before opening a pull request.
