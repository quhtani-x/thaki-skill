"""The colour theme: HUMAIN by default (theme.json); <work>/theme.json overrides any token."""
from __future__ import annotations

import json
from pathlib import Path

DEFAULT = Path(__file__).resolve().parent / "theme.json"


def load(work: Path | None = None) -> dict:
    th = json.loads(DEFAULT.read_text())
    over = work / "theme.json" if work else None
    if over and over.exists():
        o = json.loads(over.read_text())
        for mode in ("dark", "light"):
            th[mode].update(o.get(mode, {}))
        th["name"] = o.get("name", th["name"])
    return th
