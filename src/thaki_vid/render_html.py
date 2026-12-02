#!/usr/bin/env python3
"""Render a canvas style page against the shared timeline to MP4 (neon, editorial, console).

Used through the CLI: `thaki-vid render <work> --style neon` / `thaki-vid stills ...`.

Page contract (same idea as board.html): init(timeline) builds once, setTime(t)
paints every pixel from t alone, so frames are deterministic and the timeline can
be cut into contiguous chunks captured by parallel browsers. Every chunk is
encoded with identical params and joined with concat -c copy, then the narration is copied in.
"""
from __future__ import annotations

import base64
import json
import multiprocessing as mp
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .browser import CLIP

FPS = 30
ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high", "-r", str(FPS)]
ARGS = ["--disable-gpu-vsync", "--disable-frame-rate-limit", "--force-color-profile=srgb"]
_W = {}


def open_page(p, page_path: Path, tl: dict):
    from .browser import launch
    browser = launch(p, ARGS)
    page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
    page.goto(page_path.as_uri())
    page.wait_for_function("window.init && document.fonts && document.fonts.status==='loaded'", timeout=60000)
    page.evaluate("document.fonts.ready")
    page.evaluate("tl=>init(tl)", tl)
    return browser, page


def _init(page_path, tl_path):
    from multiprocessing.util import Finalize
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    browser, page = open_page(pw, Path(page_path), json.loads(Path(tl_path).read_text()))
    _W.update(page=page, cdp=page.context.new_cdp_session(page))
    Finalize(None, lambda: (browser.close(), pw.stop()), exitpriority=10)


def chunk(args):
    k, f0, f1, tmp = args
    page, cdp = _W["page"], _W["cdp"]
    d = Path(tmp) / f"c{k:03d}"; d.mkdir()
    for i in range(f0, f1):
        page.evaluate(f"setTime({i / FPS:.5f})")
        data = cdp.send("Page.captureScreenshot", {"format": "png", "optimizeForSpeed": True, "captureBeyondViewport": True, "clip": CLIP})["data"]
        (d / f"{i - f0:06d}.png").write_bytes(base64.b64decode(data))
    seg = Path(tmp) / f"seg{k:03d}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(d / "%06d.png"), *ENC, "-an", str(seg)],
                   check=True)
    shutil.rmtree(d)
    return k, f1 - f0


def _composed(style: Path, work: Path) -> Path:
    """The style with theme, runtime, blocks, the work dir's own blocks and images inlined."""
    from .compose import write
    return write(work, style.stem)


def stills(style: Path, work: Path, times: list[float]) -> Path:
    from playwright.sync_api import sync_playwright
    name = style.stem
    style = _composed(style, work)
    tl = json.loads((work / "timeline.json").read_text())
    out = work / f"stills_{name}"; out.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser, page = open_page(p, style, tl)
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        for t in times:
            page.evaluate(f"setTime({t})")
            page.screenshot(path=str(out / f"t{t:06.1f}.png"), clip=CLIP)
        browser.close()
    for e in errs:
        print("PAGE ERROR:", e, file=sys.stderr)
    return out


def render(style: Path, work: Path, out: Path, workers: int = 8, end: float | None = None) -> Path:
    tl_path = work / "timeline.json"; tl = json.loads(tl_path.read_text())
    style = _composed(style, work)
    wall = time.time()
    end = min(end or tl["total"], tl["total"])
    n = int(round(end * FPS))
    per = -(-n // (workers * 3))
    jobs = [(k, f0, min(n, f0 + per)) for k, f0 in enumerate(range(0, n, per))]
    tmp = tempfile.mkdtemp(prefix="hs_", dir=str(work))
    try:
        jobs = [j + (tmp,) for j in jobs]
        with mp.get_context("spawn").Pool(workers, initializer=_init, initargs=(str(style), str(tl_path))) as pool:
            done = 0
            for k, nf in pool.imap_unordered(chunk, jobs):
                done += nf
                print(f"\r  {done}/{n} frames", end="", file=sys.stderr)
        print(file=sys.stderr)
        (Path(tmp) / "segs.txt").write_text("".join(f"file 'seg{k:03d}.mp4'\n" for k, *_ in jobs))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(Path(tmp) / "segs.txt"),
                        "-i", str(work / "narration.m4a"), "-t", f"{end:.3f}", "-map", "0:v", "-map", "1:a",
                        "-c", "copy", "-movflags", "+faststart", str(out)], check=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"{n} frames in {time.time() - wall:.0f}s -> {out}", file=sys.stderr)
    return out
