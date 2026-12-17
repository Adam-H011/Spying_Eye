"""Transactional settings screen. No writes until Save."""

import os
import re
import time
from copy import deepcopy

from . import VERSION
from .analysis import Levels
from .colors import PRESETS, parse_color
from .config import FLAGS, default_color, defaults
from .layouts import LAYOUTS, Scene, bounds
from .motion import Motion
from .observer import rgb
from .playback import ERRORS, Playback, devices
from .reactive import Reaction
from .registry import THEMES
from .render import render
from .terminal import ESC, RESET, fit, pos, send, terminal

OPTIONS = {
    "layout": LAYOUTS[:-1],
    "spacing": [0, 1, 2, 3, 4, 6, 8, 12, 16],
    "character": ["automatic", "pair"],
    "left": ["", *THEMES],
    "right": ["", *THEMES],
    "left_color": ["", *PRESETS.values()],
    "right_color": ["", *PRESETS.values()],
    "style": ["subtle", "balanced", "intense"],
    "intensity": list(range(0, 101, 5)),
    "speed": [0.5, 0.75, 1.0, 1.25, 1.5, 2.0],
    "sensitivity": [0.5, 1.0, 1.5, 2.0],
    "sleep": [0, 30, 60, 90, 180, 300],
    "fps": [5, 10, 15, 24, 30, 45, 60],
    "aspect": [1.5, 1.75, 2.0, 2.25, 2.5],
    "quality": ["auto", "eco", "high"],
}
SIZES = [(25, 9), (35, 11), (49, 15), (69, 21), (95, 29), (121, 37)]
NAMES = {
    "pulse": "Enabled",
    "source": "Audio source",
    "style": "Reaction style",
    "bass": "Bass response",
    "mid": "Mid response",
    "treble": "Treble response",
    "beats": "Beat detection",
    "dynamic_colors": "Dynamic colors",
    "auto_gain": "Auto sensitivity",
    "blink": "Random blinks",
    "double": "Double blinks",
    "glances": "Glances",
    "sleep": "Sleep after (s)",
    "effects": "All theme effects",
    "tracking": "Mouse tracking",
    "reduced": "Reduced motion",
    "reactions": "Local system reactions",
    "aspect": "Cell height / width",
    "fps": "FPS limit",
    "hd": "Anime HD blocks",
}


def menu(path, c):
    if not path:
        return [
            (name, "open", name)
            for name in dict.fromkeys(
                [t.group[0] for t in THEMES.values()]
                + ["Color", "Animation", "Pulse Mode", "Performance", "Eye Layout"]
            )
        ] + [
            ("Reset to defaults", "reset", None),
            ("Save and exit", "save", None),
            ("Cancel", "cancel", None),
        ]
    heading = path[-1]
    items = []
    if heading == "Eye Layout":
        keys = ["layout"]
        if c["layout"] != "single":
            keys += ["spacing", "sync_blink", "sync_pulse"]
        if c["layout"] == "asymmetric":
            keys += ["left", "left_color", "right", "right_color"]
        if c["layout"] == "character" and c["theme"] == "kokushibo":
            keys += ["character"]
        for key in keys:
            val = c[key]
            if type(val) == bool:
                val = "on" if val else "off"
            label = {
                "sync_blink": "Sync blinking",
                "sync_pulse": "Sync Pulse",
                "character": "Six eyes / pair",
            }.get(key, key.replace("_", " ").title())
            items.append(
                (
                    f"{label:16} {val or ('Auto' if key == 'spacing' else 'Current')}",
                    "toggle",
                    key,
                )
            )
        items.append(("Save and exit", "save", None))
    elif heading == "Pulse Mode":
        for k in (
            "pulse",
            "source",
            "style",
            "intensity",
            "bass",
            "mid",
            "treble",
            "beats",
            "dynamic_colors",
            "auto_gain",
        ):
            val = c[k]
            if isinstance(val, bool):
                val = "on" if val else "off"
            if k == "source":
                val = "Auto" if val == "auto" else val.removesuffix(".monitor")[-9:]
            if k == "intensity":
                val = str(val) + "%"
            items.append((f"{NAMES.get(k, k.title()):18} {val}", "toggle", k))
        enabled = c["pulse_themes"].get(c["theme"], True)
        items.extend(
            [
                (
                    "Current theme      " + ("on" if enabled else "off"),
                    "pulse_theme",
                    None,
                ),
                ("Audio diagnostics", "diagnostics", None),
                ("Save", "save", None),
            ]
        )
    elif heading == "Color":
        items = (
            [("Theme default", "color", None)]
            + [
                (rgb(bytes.fromhex(v)) + "## " + RESET + k, "color", v)
                for k, v in PRESETS.items()
            ]
            + [("Enter hex color", "custom", None)]
        )
    elif heading in ("Performance", "Animation"):
        keys = (
            ["hd", "fps", "quality", "size", "aspect", "reduced", "reactions"]
            if heading == "Performance"
            else ["speed", "sensitivity", "sleep", *FLAGS]
        )
        for k in keys:
            val = c[k] if k != "size" else f"{c['width']} x {c['height']}"
            if type(val) == bool:
                val = "on" if val else "off"
            items.append((f"{NAMES.get(k, k.title()):20} {val}", "toggle", k))
        if heading == "Animation":
            enabled = c["theme_effects"].get(c["theme"], True)
            items.append(
                ("Current theme FX     " + ("on" if enabled else "off"), "fx", None)
            )
    else:
        for t in THEMES.values():
            if t.group[: len(path)] != path:
                continue
            if len(t.group) > len(path):
                label = t.group[len(path)]
                if (label, "open", label) not in items:
                    items.append((label, "open", label))
            else:
                items.append(
                    (t.name + (" *" if t.key == c["theme"] else ""), "theme", t.key)
                )
    if path == ("Anime",):
        order = [
            "Naruto",
            "Jujutsu Kaisen",
            "Code Geass",
            "Tokyo Ghoul",
            "Oshi no Ko",
            "Demon Slayer",
            "Cyberpunk: Edgerunners",
        ]
        items.sort(key=lambda row: order.index(row[0]) if row[0] in order else 99)
    return items + [("Back", "back", None)]


def selector(settings, install=False, pulse_config=False):
    c = deepcopy(settings)
    if (
        os.getenv("TERM") == "dumb"
        or os.get_terminal_size().columns < 37
        or os.get_terminal_size().lines < 12
    ):
        for t in THEMES.values():
            print(t.key, t.name)
        name = input("Theme ID or Enter to cancel > ").strip()
        if name not in THEMES:
            return
        c["theme"] = name
        code = input("Hex color or Enter for default > ").strip()
        if code:
            c["colors"][name] = parse_color(code)
        else:
            c["colors"].pop(name, None)
        return c if input("Save? [y/N] ").lower() == "y" else None
    path = ("Pulse Mode",) if pulse_config else ()
    index = 0
    audio = None
    audio_key = None
    reaction = Reaction()
    notice = ""
    custom = None
    previous = {}
    scene = None
    state = None
    cached_motion = cached_frame = cached_size = None
    oldsize = None
    with terminal() as read:
        try:
            send(ESC + "?1049h" + ESC + "?25l")
            while True:
                items = menu(path, c)
                index = min(index, len(items) - 1)
                _, action, value = items[index]
                sample = deepcopy(c)
                if action == "theme":
                    sample["theme"] = value
                if action == "color":
                    if value:
                        sample["colors"][sample["theme"]] = value
                    else:
                        sample["colors"].pop(sample["theme"], None)
                spec = THEMES[sample["theme"]]
                accent = rgb(bytes.fromhex(default_color(sample)))
                now = time.monotonic()
                if sample != state:
                    motion = Motion(sample, now, seed=42)
                    state = sample
                    scene = None
                cols, lines = os.get_terminal_size()
                if oldsize != (cols, lines):
                    previous = {}
                    send(ESC + "2J")
                    oldsize = cols, lines
                if cols < 32 or lines < 10:
                    return
                wide = cols >= 76
                start = 35 if wide else 2
                free = cols - start - 2
                height = min(
                    lines - 9 if wide else max(3, lines // 3), sample["height"]
                )
                width = min(free, sample["width"], max(11, height * 3 + 3))
                if width % 2 == 0:
                    width -= 1
                y = 4 if wide else 3
                frame = motion.sample(now)
                if sample["layout"] != "single":
                    width, height = bounds(
                        sample, free, max(3, lines - 9 if wide else lines // 3)
                    )
                    if scene is None or (scene.w, scene.h) != (width, height):
                        scene = Scene(sample, width, height, now)
                requested = (
                    (c["source"], c["auto_gain"])
                    if path == ("Pulse Mode",)
                    and c["pulse"]
                    and not c["reduced"]
                    and c["intensity"]
                    and c["pulse_themes"].get(c["theme"], True)
                    else None
                )
                if requested != audio_key:
                    if audio:
                        audio.__exit__(None, None, None)
                    audio = Playback(c).__enter__() if requested else None
                    audio_key = requested
                if sample["layout"] != "single":
                    frame = scene.sample(now, audio.sample(now) if audio else Levels())
                elif audio:
                    frame = reaction.apply(frame, c, audio.sample(now), now)
                if (
                    motion is not cached_motion
                    or frame != cached_frame
                    or (width, height) != cached_size
                ):
                    rows = render(width, height, frame, sample)
                    cached_motion, cached_frame, cached_size = (
                        motion,
                        frame,
                        (width, height),
                    )
                screen = {}

                def put(r, col, text, lines=lines, cols=cols, screen=screen):
                    if 1 <= r <= lines and col < cols:
                        screen[r, col] = fit(text, cols - col)

                put(
                    1,
                    2,
                    accent
                    + "SPYING EYE   /   "
                    + RESET
                    + ("  >  ".join(path) or f"Anime Eyes   {VERSION}"),
                )
                center = start + max(0, (free - width) // 2)
                for i, row in enumerate(rows):
                    put(y + i, center, row)
                put(
                    y + height,
                    start,
                    accent + spec.name + RESET + "   #" + default_color(sample),
                )
                if wide:
                    put(y + height + 1, start, spec.description)
                base = 3 if wide else y + height + 1
                count = max(1, lines - base - 2)
                offset = min(max(0, index - count + 1), max(0, len(items) - count))
                for i, (name, kind, val) in enumerate(
                    items[offset : offset + count], offset
                ):
                    head = accent + "> " if index == i else "  "
                    put(
                        base + i - offset,
                        2,
                        head + name + ("  ›" if kind == "open" else ""),
                    )
                put(
                    lines - 1,
                    2,
                    "#" + custom + "_"
                    if custom is not None
                    else (
                        "Save installs the fastfetch hook"
                        if install
                        else "S  Save    Esc  Back or cancel"
                    ),
                )
                put(
                    lines,
                    2,
                    notice
                    or (
                        "Enter  Apply   Esc  Cancel"
                        if custom is not None
                        else "↑ ↓  Move   Enter  Select   S  Save   Esc  Back"
                    ),
                )
                if previous != screen:
                    changed = {
                        r
                        for r, col in previous.keys() | screen.keys()
                        if previous.get((r, col)) != screen.get((r, col))
                    }
                    # Erase the old line before moving a centered preview to a different column.
                    out = []
                    for r in sorted(changed):
                        out.append(pos(r, 1) + ESC + "2K")
                        out.extend(
                            pos(row, col) + value
                            for (row, col), value in screen.items()
                            if row == r
                        )
                    send("".join(out))
                    previous = screen
                data = read(max(0.05, motion.delay()))
                if data is None:
                    continue
                if not data:
                    return
                if data == b"\033":
                    data += read(0.03) or b""
                for key in re.findall(
                    rb"\x1b[O\[][ABCD]|.", data.replace(b"\r\n", b"\r"), re.DOTALL
                ):
                    notice = ""
                    if custom is not None:
                        if key == b"\033":
                            custom = None
                        elif key in (b"\x7f", b"\x08"):
                            custom = custom[:-1]
                        elif key in (b"\n", b"\r") and len(custom) == 6:
                            c["colors"][c["theme"]] = custom
                            custom = None
                            path = ()
                            index = 0
                        elif len(custom) < 6 and re.fullmatch(b"[0-9a-fA-F]", key):
                            custom += key.decode().lower()
                        continue
                    items = menu(path, c)
                    index = min(index, len(items) - 1)
                    _, action, value = items[index]
                    if key in (b"q", b"Q"):
                        return
                    if key in (b"S", b"s"):
                        if action == "theme":
                            c["theme"] = value
                        if action == "color":
                            if value:
                                c["colors"][c["theme"]] = value
                            else:
                                c["colors"].pop(c["theme"], None)
                        return c
                    if key in (b"j", b"\033[B", b"\033OB"):
                        index = (index + 1) % len(items)
                        continue
                    if key in (b"k", b"\033[A", b"\033OA"):
                        index = (index - 1) % len(items)
                        continue
                    if key in (b"\033", b"\033[D", b"\033OD"):
                        if not path:
                            return
                        path = path[:-1]
                        index = 0
                        continue
                    if key not in (b"\r", b"\n", b" ", b"\033[C", b"\033OC"):
                        continue
                    if action == "open":
                        path += (value,)
                        index = 0
                    elif action == "back":
                        path = path[:-1]
                        index = 0
                    elif action == "save":
                        return c
                    elif action == "cancel":
                        return
                    elif action == "reset":
                        c = defaults()
                        index = 0
                    elif action == "custom":
                        custom = ""
                    elif action == "theme":
                        c["theme"] = value
                        path = ()
                        index = 0
                    elif action == "color":
                        if value:
                            c["colors"][c["theme"]] = value
                        else:
                            c["colors"].pop(c["theme"], None)
                        path = ()
                        index = 0
                    elif action == "diagnostics":
                        notice = (
                            (audio.message + f"  {audio.latest[1].bpm} BPM")
                            if audio
                            else "Audio inactive"
                        )
                    elif action == "pulse_theme":
                        c["pulse_themes"][c["theme"]] = not c["pulse_themes"].get(
                            c["theme"], True
                        )
                    elif value == "source":
                        try:
                            options = ["auto", *devices()[0]]
                            c["source"] = (
                                options[(options.index(c["source"]) + 1) % len(options)]
                                if c["source"] in options
                                else "auto"
                            )
                            notice = c["source"]
                        except ERRORS as exc:
                            notice = str(exc)
                            c["source"] = "auto"
                    elif action == "fx":
                        c["theme_effects"][c["theme"]] = not c["theme_effects"].get(
                            c["theme"], True
                        )
                    elif value == "size":
                        dims = (c["width"], c["height"])
                        c["width"], c["height"] = SIZES[
                            (SIZES.index(dims) + 1) % len(SIZES) if dims in SIZES else 0
                        ]
                    elif value in OPTIONS:
                        vals = OPTIONS[value]
                        c[value] = vals[
                            (vals.index(c[value]) + 1) % len(vals)
                            if c[value] in vals
                            else 0
                        ]
                    else:
                        c[value] = not c[value]
        finally:
            send(RESET + ESC + "?25h" + ESC + "?1049l")
            if audio:
                audio.__exit__(None, None, None)
