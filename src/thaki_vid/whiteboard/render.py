#!/usr/bin/env python3
"""Render a whiteboard job dir (from the whiteboard template) to MP4.

    thaki-vid render <work> --style whiteboard
    python -m thaki_vid.whiteboard.render <job_dir> <out.mp4> [--workers N] [--start S] [--end E]
    python -m thaki_vid.whiteboard.render <job_dir> <out_dir> --stills 12.5,40,300

Frames come from board.html's pure setTime(t). Held stretches are captured once and
duplicated at encode time; a frame setTime did not change is not captured; the timeline
is cut into slices captured by parallel browsers, encoded with identical params and
joined with concat -c copy, then the narration is copied in.
"""
from __future__ import annotations

import argparse
import base64
import bisect
import json
import multiprocessing as mp
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FPS = 30
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-profile:v", "high"]
WORD_POP = os.getenv("WB_WORD_POP", "0") == "1"   # see board.html write(); off = the original fade
# WB_CSS=<file> appends a theme stylesheet after the board loads (default: the HUMAIN palette)
THEME_CSS = os.getenv("WB_CSS") or str(HERE / "humain.css")
FAST_ARGS = ["--disable-gpu-vsync", "--disable-frame-rate-limit"]
FONTS = "Promise.all(['700 104px Caveat','30px Kalam','700 30px Kalam','30px Patrick Hand'].map(f=>document.fonts.load(f)))"


def open_board(p, job: Path, quiet=False):
    plan = json.loads((job / "scene_plan.timed.json").read_text())
    clock = json.loads((job / "scene_clock.json").read_text())["durations"]
    from ..browser import launch
    browser = launch(p, FAST_ARGS)
    page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
    page.goto((HERE / "board.html").as_uri())
    if WORD_POP:
        page.evaluate("window.WORD_POP=true")
    if THEME_CSS:
        page.add_style_tag(content=Path(THEME_CSS).read_text())
    page.evaluate("document.fonts.ready")
    page.evaluate(FONTS)
    info = page.evaluate("([p,c])=>init(p,c)", [plan, clock])
    if not quiet:
        print(f"board: {info['pages']} pages, {info['anims']} animations, {info['total']:.1f}s", file=sys.stderr)
        for e in info["errors"]:
            print("  TEX/BUILD ERROR:", e, file=sys.stderr)
        for u in info["unanchored"]:
            print("  UNANCHORED (evenly paced, not speech-synced):", u, file=sys.stderr)
    return browser, page, info


def capture_plan(windows, start, end, fps):
    """Frame indices that need a fresh capture: every frame inside a motion window,
    plus the first frame after one (it settles the final state) and the first frame."""
    pad = 1.5 / fps
    wins = []
    for a, b in sorted((a - pad, b + pad) for a, b in windows):
        if wins and a <= wins[-1][1]:
            wins[-1][1] = max(wins[-1][1], b)
        else:
            wins.append([a, b])
    starts = [w[0] for w in wins]

    def moving(t):
        i = bisect.bisect_right(starts, t) - 1
        return i >= 0 and t <= wins[i][1]

    n = int(round((end - start) * fps))
    caps, prev = [], True
    for i in range(n):
        mv = moving(start + i / fps)
        if i == 0 or mv or prev:
            caps.append(i)
        prev = mv
    return n, caps


def slices(n, caps, parts):
    """Contiguous frame ranges with roughly equal candidate captures; each starts on a capture."""
    if parts <= 1 or len(caps) < parts * 4:
        return [(0, n)]
    cuts = [0] + [caps[len(caps) * k // parts] for k in range(1, parts)] + [n]
    return [(a, b) for a, b in zip(cuts, cuts[1:]) if b > a]


# one browser per worker process for the whole run; chunks are handed out
# dynamically so a graph-heavy stretch cannot hold the render hostage
_W = {}


def _init_worker(job):
    from multiprocessing.util import Finalize
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    browser, page, _ = open_board(pw, Path(job), quiet=True)
    _W.update(page=page, cdp=page.context.new_cdp_session(page))
    Finalize(None, lambda: (browser.close(), pw.stop()), exitpriority=10)


def capture_chunk(args):
    start, fps, nframes, caps, tmp, k = args
    page, cdp = _W["page"], _W["cdp"]
    t0 = time.time()
    d = Path(tmp) / f"s{k:03d}"; d.mkdir()
    page.evaluate(f"setTime({start - 1:.5f})")      # a fresh chunk must not inherit the last chunk's state check
    shots = []
    for i in caps:
        # setTime reports whether the picture changed; an unchanged DOM is the same frame
        if not page.evaluate(f"setTime({start + i / fps:.5f})") and shots:
            continue
        data = cdp.send("Page.captureScreenshot", {"format": "png", "optimizeForSpeed": True, "captureBeyondViewport": True,
                                                   "clip": {"x": 0, "y": 0, "width": 1920, "height": 1080, "scale": 1}})["data"]
        (d / f"{i:06d}.png").write_bytes(base64.b64decode(data))
        shots.append(i)
    # ffconcat: each captured frame holds until the next capture (or the chunk end)
    lines = ["ffconcat version 1.0"]
    bounds = shots + [nframes]
    for a, b in zip(bounds, bounds[1:]):
        lines += [f"file '{a:06d}.png'", f"duration {(b - a) / fps:.6f}"]
    lines.append(f"file '{shots[-1]:06d}.png'")
    (d / "list.ffconcat").write_text("\n".join(lines) + "\n")
    return k, len(shots), time.time() - t0, str(d / "list.ffconcat"), nframes


def encode(lst, nframes, fps, seg):
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                             "-vf", f"format=yuv420p,fps={fps}", *ENC, "-frames:v", str(nframes), "-an", seg])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("job")
    ap.add_argument("out")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--fps", type=int, default=FPS)
    ap.add_argument("--workers", type=int, default=0, help="0 = the same count Track F uses (runtime/cpu.py)")
    ap.add_argument("--stills", default="")
    ap.add_argument("--allow-unanchored", action="store_true",
                    help="render even if some elements have no spoken anchor (previews only)")
    a = ap.parse_args()
    job = Path(a.job).resolve()
    wall = time.time()

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser, page, info = open_board(p, job)
        if a.stills:
            out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
            for t in [float(x) for x in a.stills.split(",")]:
                page.evaluate(f"setTime({t})")
                page.screenshot(path=str(out / f"t{t:07.1f}.png"))
            browser.close(); return
        # Every element must start on its spoken word; even pacing never ships silently.
        if info["unanchored"] and not a.allow_unanchored:
            browser.close()
            sys.exit(f"refusing to render: {len(info['unanchored'])} element(s) have no spoken anchor "
                     "(listed above). Fix the plan, or pass --allow-unanchored for a preview.")
        windows = page.evaluate("getWindows()")
        browser.close()

    if not a.workers:
        a.workers = max(1, (os.cpu_count() or 4) - 2)
    end = min(a.end or info["total"], info["total"])
    n, caps = capture_plan(windows, a.start, end, a.fps)
    parts = slices(n, caps, a.workers * 4)
    print(f"{n} frames at {a.fps} fps, {len(caps)} candidate captures ({100*len(caps)/n:.0f}%), "
          f"{a.workers} workers, {len(parts)} chunks", file=sys.stderr)

    tmp = tempfile.mkdtemp(prefix="wb_", dir=str(Path(a.out).resolve().parent))
    try:
        jobs = []
        for k, (f0, f1) in enumerate(parts):
            lo, hi = bisect.bisect_left(caps, f0), bisect.bisect_left(caps, f1)
            # chunk-local frame numbers, so each chunk's concat list starts at 0
            jobs.append((a.start + f0 / a.fps, a.fps, f1 - f0, [c - f0 for c in caps[lo:hi]], tmp, k))
        t_r = time.time()
        procs, shots, cap_s = [], 0, 0.0
        with mp.get_context("spawn").Pool(a.workers, initializer=_init_worker, initargs=(str(job),)) as pool:
            # encode each chunk the moment its frames land, while the other workers keep capturing
            for k, ns, tc, lst, nf in pool.imap_unordered(capture_chunk, jobs):
                procs.append(encode(lst, nf, a.fps, str(Path(tmp) / f"seg{k:03d}.mp4")))
                shots += ns; cap_s += tc
            t_cap = time.time() - t_r
            pool.close(); pool.join()
        for pr in procs:
            if pr.wait():
                sys.exit("chunk encode failed")
        t_render = time.time() - t_r
        print(f"  {shots} captures ({100*shots/n:.0f}% of frames), capture done at {t_cap:.1f}s "
              f"({cap_s/shots*1000:.0f} ms/capture/worker), last encode done at {t_render:.1f}s", file=sys.stderr)

        t_c = time.time()
        segs = Path(tmp) / "segs.txt"
        segs.write_text("".join(f"file 'seg{k:03d}.mp4'\n" for k in range(len(jobs))))
        audio = job / "scenes" / "lesson_audio.m4a"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(segs),
                        "-ss", f"{a.start:.3f}", "-t", f"{end - a.start:.3f}", "-i", str(audio),
                        "-map", "0:v", "-map", "1:a", "-c", "copy", "-shortest", "-movflags", "+faststart", a.out], check=True)
        t_concat = time.time() - t_c
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"done in {time.time()-wall:.1f}s (render {t_render:.1f}s, concat+mux {t_concat:.1f}s) -> {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
