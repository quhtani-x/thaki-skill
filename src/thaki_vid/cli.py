"""thaki-vid command line.

  thaki-vid new <work> --style neon         start a project: script template + style template
  thaki-vid narrate <work> [--dry-run]      voice script.py once -> narration.m4a + timeline.json
  thaki-vid stills <work> --style neon --at 10,40
  thaki-vid render <work> --style neon [--out x.mp4] [--end 5]
  thaki-vid build <work> [--html-only]      every style present: MP4s + index.html (interactive page)
  thaki-vid blocks [--out blocks.html]      gallery of the inference blocks
  thaki-vid theme <work>                    copy the HUMAIN theme into a work dir to customise
  thaki-vid page <work> [--styles neon,editorial] [--out page.html]   interactive web page
  thaki-vid verify <file.mp4> <work>        frame count / size / duration against the timeline
  thaki-vid doctor                          check ffmpeg, browser, LaTeX, ElevenLabs settings
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import STYLES, __version__

PKG = Path(__file__).resolve().parent
TEMPLATES = PKG / "templates"
SPECIAL = {"whiteboard", "3b1b"}      # every other style is a canvas page <work>/<style>.html


def _is_canvas(style: str) -> bool:
    return style not in SPECIAL


def _style_source(name: str) -> Path:
    """A canvas style template: built-in, else from THAKI_VID_STYLE_PATH (os.pathsep-separated dirs), else the starter."""
    if (PKG / "styles" / f"{name}.html").exists() and name not in ("starter",):
        return PKG / "styles" / f"{name}.html"
    for d in filter(None, os.getenv("THAKI_VID_STYLE_PATH", "").split(os.pathsep)):
        if (Path(d) / f"{name}.html").exists():
            return Path(d) / f"{name}.html"
    return PKG / "styles" / "starter.html"


def _load_env(work: Path | None = None):
    """Read KEY=VALUE lines from ./.env and <work>/.env without overriding the real environment."""
    for f in [Path.cwd() / ".env"] + ([work / ".env"] if work else []):
        if f.is_file():
            for line in f.read_text().splitlines():
                if "=" in line and not line.lstrip().startswith("#"):
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def cmd_new(a):
    work = Path(a.work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    if not (work / "script.py").exists():
        shutil.copy(TEMPLATES / "script.py", work / "script.py")
    made = []
    for style in (STYLES if a.style == "all" else [s.strip() for s in a.style.split(",")]):
        if _is_canvas(style):
            dst = work / f"{style}.html"
            if not dst.exists():
                shutil.copy(_style_source(style), dst)
        elif style == "whiteboard":
            dst = work / "build_board.py"
            if not dst.exists():
                shutil.copy(TEMPLATES / "whiteboard_build.py", dst)
        else:
            dst = work / "scenes_3b1b.py"
            if not dst.exists():
                shutil.copy(TEMPLATES / "scenes_3b1b.py", dst)
        made.append(dst.name)
    print(f"{work}\n  script.py      <- write your narration + cues here\n  " + "\n  ".join(f"{m:<14} <- this style's scenes" for m in made))
    print("The templates hold a complete worked example (How a token is made); replace its content with yours.")


def cmd_narrate(a):
    from .narrate import run
    work = Path(a.work).resolve()
    _load_env(work)
    run(work, Path(a.script).resolve() if a.script else work / "script.py", dry_run=a.dry_run, silent=a.silent)


def _need_timeline(work: Path):
    if not (work / "timeline.json").exists() or not (work / "narration.m4a").exists():
        raise SystemExit(f"{work}: no timeline.json / narration.m4a yet. Run `thaki-vid narrate {work}` first.")


def cmd_stills(a):
    work = Path(a.work).resolve(); _need_timeline(work)
    times = [float(x) for x in a.at.split(",")]
    if _is_canvas(a.style):
        from .render_html import stills
        print(stills(work / f"{a.style}.html", work, times))
    elif a.style == "whiteboard":
        _build_board(work)
        _wb(["render", str(work / "wb_job"), str(work / "stills_whiteboard"), "--stills", a.at])
        print(work / "stills_whiteboard")
    else:
        raise SystemExit("3b1b previews: `thaki-vid render <work> --style 3b1b --scene s03` renders one scene clip.")


def _build_board(work: Path):
    subprocess.run([sys.executable, str(work / "build_board.py"), str(work)], check=True)


def _wb(argv):
    from .whiteboard import render as wb
    old = sys.argv
    sys.argv = argv
    try:
        wb.main()
    finally:
        sys.argv = old


def cmd_render(a):
    work = Path(a.work).resolve(); _need_timeline(work)
    out = Path(a.out).resolve() if a.out else work / f"{a.style}.mp4"
    if _is_canvas(a.style):
        from .render_html import render
        render(work / f"{a.style}.html", work, out, workers=a.workers, end=a.end)
    elif a.style == "whiteboard":
        _build_board(work)
        argv = ["render", str(work / "wb_job"), str(out), "--workers", str(a.workers)]
        if a.end:
            argv += ["--end", str(a.end)]
        _wb(argv)
    else:
        env = dict(os.environ, THAKI_VID_OUT=str(out))
        subprocess.run([sys.executable, str(work / "scenes_3b1b.py"), str(work), *([a.scene] if a.scene else [])],
                       check=True, env=env)
    if out.exists() and not a.scene:
        verify(out, work)


def verify(out: Path, work: Path) -> bool:
    tl = json.loads((work / "timeline.json").read_text())
    v = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
                        "stream=width,height,r_frame_rate,nb_frames", "-of", "json", str(out)],
                       capture_output=True, text=True, check=True)
    st = json.loads(v.stdout)["streams"][0]
    has_audio = bool(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                                     "-of", "csv=p=0", str(out)], capture_output=True, text=True).stdout.strip())
    frames, want = int(st.get("nb_frames", 0)), round(tl["total"] * 30)
    ok = st["width"] == 1920 and st["height"] == 1080 and st["r_frame_rate"] == "30/1" and has_audio
    full = abs(frames - want) <= 1
    print(f"verify {out.name}: {st['width']}x{st['height']} {st['r_frame_rate']} fps, {frames} frames "
          f"(timeline {want}{'' if full else ', partial render'}), audio {'yes' if has_audio else 'MISSING'} -> "
          f"{'OK' if ok else 'FAIL'}", file=sys.stderr)
    return ok


def _present(work: Path) -> list[str]:
    """Styles in the work dir: built-ins in their usual order, then custom canvas pages."""
    files = {"whiteboard": "build_board.py", "3b1b": "scenes_3b1b.py"}
    found = [s for s in STYLES if (work / files.get(s, f"{s}.html")).exists()]
    found += sorted(p.stem for p in work.glob("*.html") if p.stem not in found and p.stem not in ("index", "page"))
    return found


def cmd_build(a):
    """Render every requested style to MP4, then one page with all of them."""
    work = Path(a.work).resolve(); _need_timeline(work)
    styles = [s.strip() for s in a.styles.split(",")] if a.styles else _present(work)
    if not styles:
        raise SystemExit("no style templates in the work dir (thaki-vid new <work> --style all)")
    bad = []
    for st in ([] if a.html_only else styles):
        print(f"== {st}", file=sys.stderr)
        r = argparse.Namespace(work=str(work), style=st, out=None, workers=a.workers, end=None, scene=None)
        cmd_render(r)
        if not verify(work / f"{st}.mp4", work):
            bad.append(st)
    from .page import build
    page_styles = [s for s in styles if s != "3b1b" or (work / "3b1b.mp4").exists()]
    build(work, page_styles, work / "index.html", downloads=True)
    print(f"done: {'' if a.html_only else ', '.join(f'{s}.mp4' for s in styles) + ' + '}index.html"
          + (f"  FAILED VERIFY: {bad}" if bad else ""), file=sys.stderr)
    sys.exit(1 if bad else 0)


def cmd_page(a):
    from .page import build
    work = Path(a.work).resolve(); _need_timeline(work)
    styles = [s.strip() for s in a.styles.split(",")] if a.styles else \
        [s for s in _present(work) if s != "3b1b" or (work / "3b1b.mp4").exists()]
    if not styles:
        raise SystemExit("no style templates in the work dir (thaki-vid new <work> --style neon)")
    build(work, styles, Path(a.out).resolve() if a.out else work / "page.html", embed_audio=not a.link_audio)


def cmd_blocks(a):
    from .gallery import build_gallery
    print(build_gallery(Path(a.out).resolve(), a.mode, Path(a.work).resolve() if a.work else None))


def cmd_theme(a):
    work = Path(a.work).resolve(); work.mkdir(parents=True, exist_ok=True)
    dst = work / "theme.json"
    if dst.exists():
        raise SystemExit(f"{dst} exists; edit it")
    shutil.copy(PKG / "theme.json", dst)
    print(f"{dst}  <- edit any colour; dark is used by neon/console/3b1b, light by editorial/whiteboard")


def cmd_verify(a):
    sys.exit(0 if verify(Path(a.file).resolve(), Path(a.work).resolve()) else 1)


def cmd_doctor(a):
    _load_env()
    ok = True

    def row(name, good, hint=""):
        nonlocal ok
        ok &= bool(good)
        print(f"  [{'ok' if good else '--'}] {name}" + ("" if good else f"   {hint}"))

    print(f"thaki-vid {__version__}")
    row("ffmpeg + ffprobe", shutil.which("ffmpeg") and shutil.which("ffprobe"), "install ffmpeg (brew install ffmpeg)")
    try:
        from playwright.sync_api import sync_playwright
        from .browser import launch
        with sync_playwright() as p:
            launch(p, []).close()
        row("headless browser", True)
    except BaseException as e:   # noqa: BLE001 - report, don't crash
        row("headless browser", False, f"`playwright install chromium` or install Google Chrome ({e})")
    row("ELEVENLABS_API_KEY / ELEVENLABS_VOICE_ID", os.getenv("ELEVENLABS_API_KEY") and os.getenv("ELEVENLABS_VOICE_ID"),
        "export them or put them in .env")
    try:
        import manim  # noqa: F401
        has_manim = True
    except Exception:
        has_manim = False
    print(f"  [{'ok' if has_manim else '..'}] manim (3b1b style only)" + ("" if has_manim else "   pip install 'thaki-vid-gen[3b1b]'"))
    print(f"  [{'ok' if shutil.which('latex') else '..'}] LaTeX (3b1b style only)" + ("" if shutil.which('latex') else "   install TeX Live / MacTeX / TinyTeX"))
    sys.exit(0 if ok else 1)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="thaki-vid", description="Narrated explainer videos in five styles.")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new", help="start a project from the templates")
    p.add_argument("work"); p.add_argument("--style", default="all", help="built-in, custom name(s) comma-separated, or all"); p.set_defaults(f=cmd_new)
    p = sub.add_parser("narrate", help="voice the script (ElevenLabs, cached)")
    p.add_argument("work"); p.add_argument("--script"); p.add_argument("--dry-run", action="store_true",
                                                                       help="check the script and print the character count only")
    p.add_argument("--silent", action="store_true", help="free preview: estimated timings + a silent track, no ElevenLabs")
    p.set_defaults(f=cmd_narrate)
    p = sub.add_parser("stills", help="PNG stills at given seconds")
    p.add_argument("work"); p.add_argument("--style", required=True); p.add_argument("--at", required=True)
    p.set_defaults(f=cmd_stills)
    p = sub.add_parser("render", help="render the video")
    p.add_argument("work"); p.add_argument("--style", required=True); p.add_argument("--out")
    p.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) - 2)))
    p.add_argument("--end", type=float, help="stop after N seconds (quick test)")
    p.add_argument("--scene", help="3b1b only: render one scene clip")
    p.set_defaults(f=cmd_render)
    p = sub.add_parser("build", help="render every style present, then index.html (the interactive page)")
    p.add_argument("work"); p.add_argument("--styles"); p.add_argument("--html-only", action="store_true", help="skip the MP4s, only index.html")
    p.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) - 2)))
    p.set_defaults(f=cmd_build)
    p = sub.add_parser("page", help="build an interactive explainer web page")
    p.add_argument("work"); p.add_argument("--styles", help="comma list; default: every style present in the work dir")
    p.add_argument("--out"); p.add_argument("--link-audio", action="store_true", help="reference narration.m4a instead of embedding it")
    p.set_defaults(f=cmd_page)
    p = sub.add_parser("blocks", help="HTML gallery of every block (built-in + a work dir's own)")
    p.add_argument("--out", default="blocks.html"); p.add_argument("--mode", choices=["dark", "light"], default="dark")
    p.add_argument("--work", help="include this work dir's theme.json and blocks/*.js"); p.set_defaults(f=cmd_blocks)
    p = sub.add_parser("theme", help="copy the default theme (HUMAIN) into a work dir to edit")
    p.add_argument("work"); p.set_defaults(f=cmd_theme)
    p = sub.add_parser("verify", help="check a rendered file against the timeline")
    p.add_argument("file"); p.add_argument("work"); p.set_defaults(f=cmd_verify)
    p = sub.add_parser("doctor", help="check the local toolchain"); p.set_defaults(f=cmd_doctor)
    a = ap.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
