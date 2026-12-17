"""Responsive character rows and a shared pointer/audio clock."""

from collections import deque
from dataclasses import dataclass, replace
from functools import lru_cache
from math import sin

from .motion import Motion
from .observer import RESET
from .reactive import Reaction

LAYOUTS = ("single", "dual", "asymmetric", "character", "six")
# Relative widths, vertical weights, and iris roles in each character row.
CHARACTERS = {
    "kokushibo": ((0.72, 0.74, "upper"), (1, 1, "rank"), (0.66, 0.67, "lower"))
}
PAIR = ((1, 1, "rank"),)


@dataclass(frozen=True)
class Slot:
    x: int
    y: int
    w: int
    h: int
    side: str
    role: str


def six(c):
    return c["theme"] in CHARACTERS and (
        c["layout"] == "six" or c["layout"] == "character" and c["character"] != "pair"
    )


def bounds(c, cols, rows):
    w = min(max(0, cols), max(41, c["width"] * 2 + 3))
    h = min(rows, round(c["height"] * (2.5 if six(c) else 1)))
    return w, h


def slots(c, w, h):
    return plan(
        c["layout"],
        c["spacing"],
        c["aspect"],
        CHARACTERS[c["theme"]] if six(c) else PAIR,
        w,
        h,
    )


@lru_cache(64)
def plan(layout, spacing, aspect, pattern, w, h):
    if layout == "single" or w < 35 or h < 5:
        width = min(w, max(1, int(h * aspect * 1.6)))
        return (Slot((w - width) // 2, 0, width, h, "", "rank"),)
    gap = min(spacing or max(1, w // 23), w - 34)
    half = (w - gap) // 2
    pattern = pattern if h >= 15 and half >= 21 else PAIR
    total = sum(row[1] for row in pattern)
    out = []
    top = 0
    weight = 0
    for factor, share, role in pattern:
        weight += share
        bottom = round(h * weight / total)
        height = bottom - top
        width = min(round(half * factor), int(height * aspect * 1.6))
        height = min(height, max(3, round(width * 0.64 / aspect)))
        x = (half - width) // 2
        y = (top + bottom - height) // 2
        out.extend(
            [
                Slot(x, y, width, height, "left", role),
                Slot(w - x - width, y, width, height, "right", role),
            ]
        )
        top = bottom
    return tuple(out)


def child(c, slot):
    key = c["theme"]
    if c["layout"] == "asymmetric":
        key = c[slot.side or "left"] or key
    colors = c["colors"]
    if c["layout"] == "asymmetric" and c[(slot.side or "left") + "_color"]:
        colors = {**colors, key: c[(slot.side or "left") + "_color"]}
    return dict(c, layout="single", theme=key, colors=colors)


def pose(slot, f):
    return replace(f, side=slot.side, role=slot.role)


def compose(w, h, frames, c, draw):
    boxes = slots(c, w, h)
    rows = [""] * h
    ends = [0] * h
    for i, box in enumerate(boxes):
        f = frames[i] if isinstance(frames, tuple) else frames
        lines = draw(box.w, box.h, pose(box, f), child(c, box))
        for j, line in enumerate(lines, box.y):
            rows[j] += " " * (box.x - ends[j]) + line
            ends[j] = box.x + box.w
    return [line + " " * (w - end) + RESET for line, end in zip(rows, ends)]


class Scene:
    def __init__(self, c, w, h, now):
        self.c = c
        self.w = w
        self.h = h
        self.boxes = slots(c, w, h)
        self.eyes = [Motion(child(c, b), now) for b in self.boxes]
        self.responses = [Reaction() for _ in self.eyes]
        self.history = deque(maxlen=24)
        self.start = now
        self.alert = 0

    def pointer(self, dx, dy, click, now):
        for i, (box, m) in enumerate(zip(self.boxes, self.eyes)):
            x = (dx * 0.48 * self.w + self.w / 2 - box.x - box.w / 2) / (0.48 * box.w)
            y = (dy * 0.48 * self.h + self.h / 2 - box.y - box.h / 2) / (0.48 * box.h)
            m.pointer(x, y, click, now)
            if click and not self.c["sync_blink"]:
                m.blink += 0.035 * i

    def sample(self, now, a):
        self.history.append((now, a))
        frames = []
        opening = 1.0
        for i, (m, rx) in enumerate(zip(self.eyes, self.responses)):
            m.alert = self.alert
            m.playing = a.volume > 0.01
            f = m.sample(now)
            if i and self.c["sync_blink"]:
                f = replace(f, opening=opening)
            if not i:
                opening = f.opening
            if len(self.eyes) > 2 and not self.c["reduced"] and self.c["idle"]:
                f = replace(f, y=f.y + 0.022 * sin((now - self.start) * 1.8 + i))
            level = (
                a
                if self.c["sync_pulse"]
                else next(
                    (v for t, v in reversed(self.history) if t <= now - 0.04 * i),
                    self.history[0][1],
                )
            )
            frames.append(rx.apply(f, m.c, level, now))
        return tuple(frames)

    def delay(self):
        return min(m.delay() for m in self.eyes)
