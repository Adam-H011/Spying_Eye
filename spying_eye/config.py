"""Version 2 user preferences. Only explicit writes persist repairs."""

import json
import os
import re
import tempfile
from pathlib import Path

from .registry import THEMES

ROOT = (
    Path(
        os.environ.get("APPDATA" if os.name == "nt" else "XDG_CONFIG_HOME")
        or Path.home() / ".config"
    )
    / "spying-eye"
)
LIMITS = {
    "intensity": (0, 100),
    "fps": (5, 60),
    "speed": (0.25, 3.0),
    "sensitivity": (0.25, 3.0),
    "sleep": (0, 3600),
    "spacing": (0, 16),
    "width": (17, 161),
    "height": (5, 55),
    "aspect": (1.0, 3.0),
}
FLAGS = (
    "blink",
    "double",
    "idle",
    "glances",
    "dilation",
    "reflection",
    "rotation",
    "effects",
    "tracking",
)


def defaults():
    return dict(
        version=2,
        layout="single",
        left="",
        right="",
        left_color="",
        right_color="",
        spacing=0,
        character="automatic",
        sync_blink=True,
        sync_pulse=True,
        theme="observer",
        colors={},
        speed=1.0,
        fps=30,
        sensitivity=1.0,
        sleep=90,
        width=35,
        height=11,
        aspect=2.0,
        quality="auto",
        hd=False,
        reduced=False,
        reactions=False,
        theme_effects={},
        pulse=True,
        source="auto",
        style="balanced",
        intensity=65,
        bass=True,
        mid=True,
        treble=True,
        beats=True,
        dynamic_colors=False,
        auto_gain=True,
        pulse_themes={},
        **dict.fromkeys(FLAGS, True),
    )


def default_color(c):
    key = c["theme"]
    return c["colors"].get(key, THEMES[key].color)


def clean(o, errors):
    c = defaults()
    if not isinstance(o, dict):
        errors.append("Expected a JSON object")
        return c
    for k, v in o.items():
        if k not in c:
            c[k] = v
            continue
        if k in LIMITS:
            low, high = LIMITS[k]
            valid = (
                type(v) in (int, float)
                and low <= v <= high
                and (type(c[k]) == float or type(v) == int)
            )
        elif k == "layout":
            from .layouts import LAYOUTS

            valid = v in LAYOUTS
        elif k == "character":
            valid = v in ("automatic", "pair")
        elif k in ("left", "right"):
            valid = isinstance(v, str) and (not v or v in THEMES)
        elif k in ("left_color", "right_color"):
            valid = isinstance(v, str) and (not v or re.fullmatch("[0-9a-fA-F]{6}", v))
        elif k == "version":
            valid = v == 2
        elif k == "quality":
            valid = v in ("auto", "high", "eco")
        elif k == "theme":
            valid = isinstance(v, str) and v in THEMES
        elif k == "source":
            valid = isinstance(v, str) and v.isprintable() and 0 < len(v) <= 512
        elif k == "style":
            valid = v in ("subtle", "balanced", "intense")
        elif k in ("colors", "theme_effects", "pulse_themes"):
            valid = isinstance(v, dict)
            if valid:
                for name, item in v.items():
                    if (
                        (isinstance(item, str) and re.fullmatch("[0-9a-fA-F]{6}", item))
                        if k == "colors"
                        else type(item) == bool
                    ):
                        c[k][name] = item
                    else:
                        errors.append(f"Invalid {k}.{name}")
                continue
        else:
            valid = type(v) == bool
        if valid:
            c[k] = v
        else:
            errors.append("Invalid " + k)
    return c


def read(root=ROOT):
    errors = []
    path = root / "settings.json"
    try:
        if path.exists():
            return clean(json.loads(path.read_text(encoding="utf8")), errors), errors
        legacy = root / "color.json"
        if legacy.exists():
            value = json.loads(legacy.read_text(encoding="utf8"))["color"]
            return clean({"colors": {"observer": value}}, errors), errors
    except (OSError, ValueError, TypeError, KeyError) as exc:
        errors.append(str(exc))
    return defaults(), errors


def save(c, root=ROOT):
    path = root / "settings.json"
    root.mkdir(exist_ok=True, parents=True)
    data = json.dumps(c, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if path.exists():
        prior = path.read_bytes()
        if prior == data.encode():
            return
        if read(root)[1]:
            import hashlib

            backup = root / (
                "settings-" + hashlib.sha256(prior).hexdigest()[:12] + ".bak"
            )
            if not backup.exists():
                backup.write_bytes(prior)
    with tempfile.NamedTemporaryFile(dir=root, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_bytes(data.encode())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
