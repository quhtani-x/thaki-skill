"""Assemble a canvas style into one self-contained HTML document:
theme + runtime (lib.js) + the inference block library (blocks.js) + the work dir's own
blocks (<work>/blocks/*.js, free-form, written by whoever makes the video) + images
(<work>/assets/*, as data URIs) + the style page itself."""
from __future__ import annotations

import base64
import json
import mimetypes
from pathlib import Path

from . import theme

PKG = Path(__file__).resolve().parent
FONT_LINK = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800'
             '&family=JetBrains+Mono:wght@400;600;700&display=swap">')


def assets(work: Path | None) -> dict:
    out = {}
    if work is None:
        return out
    d = work / "assets"
    if d.is_dir():
        for f in sorted(d.iterdir()):
            mime = mimetypes.guess_type(f.name)[0]
            if mime and mime.startswith("image/"):
                out[f.stem] = f"data:{mime};base64," + base64.b64encode(f.read_bytes()).decode()
    return out


def user_blocks(work: Path | None) -> list[Path]:
    if work is None:
        return []
    d = work / "blocks"
    return sorted(d.glob("*.js")) if d.is_dir() else []


def runtime(work: Path | None) -> str:
    """Everything a style page needs before its own script, as inline <script> tags."""
    pre = "window.THAKI_THEME=" + json.dumps(theme.load(work)) + ";window.THAKI_ASSETS=" + json.dumps(assets(work)) + ";"
    parts = [pre, (PKG / "styles" / "lib.js").read_text(), (PKG / "styles" / "blocks.js").read_text()]
    parts += [f"// ---- {p.name}\n" + p.read_text() for p in user_blocks(work)]
    return "".join(f"<script>\n{x}\n</script>\n" for x in parts)


def compose(work: Path, style: str) -> str:
    html = (work / f"{style}.html").read_text()
    if '<script src="lib.js"></script>' not in html:
        raise SystemExit(f"{style}.html must load the runtime with <script src=\"lib.js\"></script>")
    html = html.replace('<script src="lib.js"></script>', runtime(work)).replace("</head>", FONT_LINK + "</head>", 1)
    return html


def write(work: Path, style: str) -> Path:
    out = work / ".thaki" / f"{style}.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(compose(work, style))
    return out
