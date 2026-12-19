"""Small additions to the desktop's own palette generator."""

import json
import re
from pathlib import Path

BASE = Path.home() / ".local/share/lumen"


def state():
    try:
        return json.loads((Path.home() / ".cache/lumen/colors.json").read_text())
    except (OSError, ValueError):
        return {}


def palette():
    d = state()
    values = tuple(d.get(k, "") for k in ("bg", "fg", "panel", "accent", "alt", "red"))
    if all(re.fullmatch(r"#[0-9a-fA-F]{6}", s) for s in values):
        return values


def style(colors, solid=True):
    bg, fg, panel, accent, alt, red = colors
    d = state()
    mapping = dict(
        B=bg,
        F=fg,
        P=panel,
        A=accent,
        D=alt,
        R=red,
        MS={"cinema": "210", "quick": "100", "reduced": "0"}.get(d.get("motion"), "160"),
        OP=str(d.get("density", 0.92)) if solid else ".09",
        ISLAND="transparent" if solid else f"alpha({bg},.90)",
    )
    return re.sub("@([A-Z]+)@", lambda m: mapping[m[1]], (BASE / "rail.css").read_text())
