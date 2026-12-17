"""Clock-driven animation. One state per view, independent of redraw rate."""

import math
import random
from dataclasses import dataclass

from .registry import THEMES


@dataclass(frozen=True)
class Frame:
    x: float = 0.0
    y: float = 0.0
    opening: float = 1.0
    time: float = 0.0
    rotation: float = 0.0
    pupil: float = 1.0
    shine: float = 0.0
    alert: float = 0.0
    scale: float = 1.0
    light: float = 0.0
    accent: float = 0.0
    surge: float = 0.0
    episode: float = 0.0
    side: str = ""
    role: str = "rank"


def smooth(t):
    u = max(0, min(1, t))
    return u * u * (3 - 2 * u)


class Motion:
    def __init__(self, c, now=0, seed=None):
        self.c = c
        self.spec = THEMES[c["theme"]]
        self.rng = random.Random(seed)
        self.start = self.last = self.input = now
        self.blink = -100
        self.contract = -100
        self.next = now + self.rng.uniform(3, 7)
        self.glance = now + 6
        self.double = False
        self.tx = self.ty = self.x = self.y = self.look = self.sleep = 0.0
        self.alert = 0.0
        self.playing = False

    def pointer(self, dx, dy, click, now):
        if self.c["tracking"]:
            dx *= self.c["sensitivity"]
            dy *= self.c["sensitivity"]
            d = max(1, math.hypot(dx, dy))
            self.tx, self.ty = 0.55 * dx / d, 0.275 * dy / d
        self.input = self.contract = now
        self.look = 0
        self.glance = now + 6
        if click:
            self.blink = now
            self.double = False
            self.next = now + self.rng.uniform(3, 7)

    def sample(self, now):
        c, s = self.c, self.spec
        dt = max(0, now - self.last)
        self.last = now
        age = now - self.input
        speed = c["speed"]
        t = (now - self.start) * speed
        auto = not c["reduced"]
        sleep = bool(auto and not self.playing and c["sleep"] and age > c["sleep"])
        self.sleep += (float(sleep) - self.sleep) * (
            1 - math.exp(-dt * (2 if sleep else 12))
        )
        if self.sleep < 0.002:
            self.sleep = 0
        if self.sleep > 0.998:
            self.sleep = 1
        if auto and c["blink"] and now >= self.next:
            self.blink = self.next
            self.double = c["double"] and self.rng.random() < 0.17
            self.next = now + self.rng.uniform(3, 7) / speed
        phase = (now - self.blink) * speed / s.blink
        if self.double and phase >= 1.35:
            phase -= 1.35
        lid = 1 - smooth(phase / 0.29) + smooth((phase - 0.42) / 0.58)
        lid *= (1 - self.sleep) * (1 + 0.14 * min(0, self.alert))
        dx, dy = self.tx, self.ty
        if auto and age > 2 and not sleep:
            if c["glances"] and now >= self.glance:
                self.look = self.rng.uniform(-0.26, 0.26)
                self.until = now + 0.55 / speed
                self.glance = now + self.rng.uniform(5, 12) / speed
            if self.look and now < self.until:
                dx = self.look * s.drift
            if c["idle"]:
                dx += 0.022 * s.drift * math.sin(t * 1.9)
                dy += 0.017 * s.drift * math.sin(t * 1.5)
        follow = 1 - math.exp(-dt * s.tracking)
        self.x += (dx - self.x) * follow
        self.y += (dy - self.y) * follow
        self.moving = (
            abs(dx - self.x) + abs(dy - self.y) > 0.001
            or phase < 1.01
            or (self.double and phase < 1.35)
            or 0 < self.sleep < 1
        )
        if self.sleep == 1 and sleep:
            return Frame(opening=0)
        pulse = 1
        if auto and c["dilation"] and s.pupil:
            pulse += (
                0.06 * math.sin(t * 1.78)
                - 0.23 * max(0, 1 - (now - self.contract) * 1.9)
                + 0.15 * (1 - lid)
            )
        pulse *= 1 - 0.08 * max(self.alert, 0)
        spin = t * s.rotation if auto and c["rotation"] else 0
        fx = auto and c["effects"] and c["theme_effects"].get(s.key, True) and s.effect
        episode = 0.0
        if fx == "echo":
            # One short break in a calm gaze. Timing is independent of audio and FPS.
            phase = (t - 6) % 16
            episode = smooth(phase / 0.52) * smooth((2.8 - phase) / 0.88)
            self.moving |= episode > 0
        shine = 0.05 * math.sin(t * 1.06) if auto and c["reflection"] else 0
        return Frame(
            round(self.x, 3),
            round(self.y, 3),
            round(lid, 3),
            round(t, 2) if fx else 0,
            round(spin, 3),
            round(pulse, 3),
            round(shine, 3),
            self.alert,
            episode=round(episode, 4),
        )

    def delay(self):
        if self.sleep == 1 or self.c["reduced"] and not self.moving:
            return 0.22
        return 1 / min(
            self.c["fps"],
            60 if self.moving else (4 if self.c["quality"] == "eco" else 10),
        )
