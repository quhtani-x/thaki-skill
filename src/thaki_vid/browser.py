"""Launch headless Chromium for frame capture: Playwright's bundled build if installed,
else the system Google Chrome (channel="chrome")."""
from __future__ import annotations

import os


def launch(p, args):
    args = ["--window-size=1920,1080", *args]
    channel = os.getenv("THAKI_VID_BROWSER_CHANNEL")          # e.g. "chrome", "msedge"
    if channel:
        return p.chromium.launch(args=args, channel=channel)
    try:
        return p.chromium.launch(args=args)
    except Exception as bundled_err:                          # no bundled build: try installed Chrome
        try:
            return p.chromium.launch(args=args, channel="chrome")
        except Exception:
            raise SystemExit("No browser for rendering. Run `playwright install chromium`, "
                             f"or install Google Chrome. ({bundled_err.__class__.__name__})")


# Headless Chrome can report a 1920x993 viewport; pin every capture to 1920x1080
# (x264 also refuses odd heights).
CLIP = {"x": 0, "y": 0, "width": 1920, "height": 1080, "scale": 1}
