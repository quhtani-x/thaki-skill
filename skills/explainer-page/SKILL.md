---
name: explainer-page
description: Turn a narrated thaki-vid project into an interactive explainer web page — one section per scene with a clickable transcript, the animation running live in the browser, Play/Pause/Step/Replay, step captions, "Key idea" callouts, a sticky section menu, Play all, and a style switcher. Use when asked for an interactive page, a web version of an explainer, or "like a page instead of a video".
---

# explainer-page

1. Have a narrated work dir (`thaki-vid narrate <work>` done) and at least one style template in
   it (`thaki-vid new <work> --style neon|editorial|console|whiteboard`; for 3b1b, a rendered
   `<work>/3b1b.mp4`). Author the scenes per that style's skill — the page runs the same code.
2. Optional, free (display only): in `script.py` add `INTRO = "..."` and per scene
   `kicker="..."` (small label above the title) and `takeaway="..."` (the "Key idea" box —
   one sentence, the point a reader should keep).
3. `thaki-vid page <work> [--styles neon,editorial] [--out page.html] [--link-audio]`
   → `<work>/page.html` (single file; `--link-audio` references narration.m4a instead).
4. Check it in a browser: each section loads its animation as you scroll; Step lands just after
   each cue's animation; clicking a transcript word jumps there; Play all scrolls along.

Step captions come from the narration: the sentence containing each cue phrase, with the
phrase highlighted. So write cue phrases that read well as highlights, and keep one idea
per sentence.
