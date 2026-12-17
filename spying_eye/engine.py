"""Terminal lifecycle and low-traffic frame scheduler."""

import os
import time

from .config import ROOT
from .config import read as load_settings
from .integration import LOGO_MARK, choose, logo_layout
from .layouts import Scene, bounds
from .motion import Motion
from .playback import Playback
from .reactive import Reaction
from .render import render
from .sensors import Sensors
from .terminal import ESC, MOUSE, RESET, fit, pos, send, terminal


class Events:
    def __init__(self):
        self.pending = b""

    def feed(self, data, rect, motion, now):
        left, top, w, h = rect
        pending = (self.pending + data)[-8192:]
        for event in MOUSE.finditer(pending):
            button, mx, my = map(int, event.groups()[:3])
            motion.pointer(
                (mx - left - (w - 1) / 2) / (w * 0.48),
                (my - top - (h - 1) / 2) / (h * 0.48),
                button & 227 == 0 and event[4] == b"M",
                now,
            )
        tail = MOUSE.sub(b"", pending)
        index = tail.rfind(b"\033")
        self.pending = tail[index:] if index != -1 else b""
        return (tail[:index] if index != -1 else tail).lower()


def dimensions(cols, rows, c, layout):
    if c["layout"] != "single":
        w, h = bounds(c, max(1, cols - max(22, min(50, cols // 3)) - 4), rows)
        return 2, max(1, (rows - h) // 2 + 1), w, h
    if layout and layout[0] + 2 <= rows and layout[1] + len(LOGO_MARK) <= cols:
        top, left, count = layout
        return left, top, len(LOGO_MARK), min(count, rows - top + 1)
    w = max(1, min(c["width"], cols - 3, int(cols * 0.44) if cols > 45 else cols - 3))
    h = min(rows, c["height"])
    return 2, max(1, (rows - h) // 2 + 1), w, h


def live(info, c, panel=False):
    layout = logo_layout(info)
    compact = [s.replace(LOGO_MARK, "") for s in info]
    text = [s.replace(LOGO_MARK, " " * len(LOGO_MARK)) for s in info]
    motion = Motion(c, time.monotonic())
    sensor = Sensors() if c["reactions"] else None
    size = None
    events = Events()
    deadline = 0
    poll = 0

    def stamp():
        try:
            return (ROOT / "settings.json").stat().st_mtime_ns
        except OSError:
            return None

    saved = stamp()
    reaction = Reaction()
    with Playback(c) as audio, terminal() as read:
        try:
            send(ESC + "?1049h" + ESC + "?25l")
            if os.name != "nt":
                send(ESC + "?1006h" + ESC + "?1003h")
            while True:
                if panel and time.monotonic() >= poll:
                    poll = time.monotonic() + 1
                    current = stamp()
                    if current != saved:
                        settings, errors = load_settings()
                        if not errors:
                            c.clear()
                            c.update(settings)
                            return "reload"
                cols, lines = os.get_terminal_size()
                if (cols, lines) != size:
                    size = cols, lines
                    previous = None
                    last = []
                    deadline = 0
                    rows = max(1, lines - (0 if panel else 2))
                    left, top, w, h = rect = dimensions(cols, rows, c, layout)
                    if c["layout"] != "single":
                        motion = Scene(c, w, h, time.monotonic())
                    out = [ESC + "2J"]
                    if layout and layout[:2] == (top, left) and w == len(LOGO_MARK):
                        out.extend(
                            pos(k + 1, 1) + fit(line, cols - 1)
                            for k, line in enumerate(text[:rows])
                        )
                    elif cols > w + 8:
                        out.extend(
                            pos(k + 1, w + 4) + fit(line, cols - w - 5)
                            for k, line in enumerate(choose(compact, rows))
                        )
                    if not panel and lines > 3 and cols > 6:
                        out.append(
                            pos(lines - 1, 2)
                            + fit("Click  Blink    C  Settings    Q  Quit", cols - 3)
                        )
                    send("".join(out))
                now = time.monotonic()
                if now >= deadline:
                    if sensor:
                        motion.alert = sensor.sample(now)
                    levels = audio.sample(now)
                    if isinstance(motion, Scene):
                        frame = motion.sample(now, levels)
                    else:
                        motion.playing = levels.volume > 0.01
                        frame = reaction.apply(motion.sample(now), c, levels, now)
                    if frame != previous and cols >= 12 and h >= 3:
                        picture = render(w, h, frame, c)
                        changes = "".join(
                            pos(top + i, left) + s
                            for i, s in enumerate(picture)
                            if not last or s != last[i]
                        )
                        if changes:
                            send(changes)
                        last, previous = picture, frame
                    delay = 1 / c["fps"] if levels.volume else motion.delay()
                    if isinstance(motion, Scene):
                        delay = max(delay, (time.monotonic() - now) * 1.65)
                    deadline = now + delay
                timeout = max(0, deadline - time.monotonic())
                watch = audio.worker and not levels.volume and not audio.stop.is_set()
                data = read(min(0.032, timeout) if watch else timeout)
                if watch and audio.latest[1].volume:
                    deadline = min(deadline, now + 1 / c["fps"])
                if data is None:
                    continue
                if not data:
                    return
                now = time.monotonic()
                keys = events.feed(data, rect, motion, now)
                deadline = min(deadline, now + 1 / c["fps"])
                if not panel:
                    if any(k in keys for k in (b"q", b"\r", b"\n", b"\x04")):
                        return
                    if b"c" in keys:
                        return "config"
        finally:
            if os.name != "nt":
                send(ESC + "?1003l" + ESC + "?1006l")
            send(RESET + ESC + "?25h" + ESC + "?1049l")
