"""Compose playback with the tracked eye, preserving the blink envelope."""

from dataclasses import replace

from .registry import THEMES


class Reaction:
    def __init__(self):
        self.phase = 0
        self.last = None

    def apply(self, f, c, a, now):
        dt = 0 if self.last is None else min(0.15, max(0, now - self.last))
        self.last = now
        key = c["theme"]
        if (
            not c["pulse"]
            or c["reduced"]
            or not c["intensity"]
            or not c["pulse_themes"].get(key, True)
        ):
            return f
        gain = (
            c["intensity"]
            / 100
            * {"subtle": 0.45, "balanced": 1, "intense": 1.45}[c["style"]]
        )
        vol = a.volume * gain
        low = a.bass * gain * c["bass"]
        mid = a.mid * gain * c["mid"]
        high = a.treble * gain * c["treble"]
        beat = a.beat * gain * c["beats"]
        drive = min(1, low + 0.6 * beat)
        if c["rotation"] and (THEMES[key].rotation):
            self.phase += dt * (vol + beat * 3) * (-1 if key == "cybernetic" else 1)
        if not any((vol, low, mid, high, beat, self.phase)):
            return f
        power = {"phantom": 0.6, "byakugan": 0.38, "retro": 1.1, "kakugan": 1.2}.get(
            key, 1
        )
        pulse = power * min(1, 0.55 * vol + 0.6 * drive + 0.25 * high)
        if key in ("dark-star", "six-eyes", "lucy") or THEMES[key].effect == "sparkle":
            pulse = min(1, 0.42 * vol + 0.35 * beat + 0.78 * high)
        radius = {
            "rinnegan": 0.19,
            "sasuke-rinnegan": 0.12,
            "adam-smasher": 0.105,
            "kokushibo": 0.037,
            "geass": 0.04,
            "void": 0.14,
            "phantom": 0.025,
            "cybernetic": 0.08,
        }.get(key, 0.058)
        change = {
            "predator": -0.56,
            "kurama": -0.54,
            "rebecca": 0.32,
            "faraday": 0.49,
            "adam-smasher": 0.65,
            "kokushibo": 0.08,
            "void": 0.14,
            "cybernetic": 0.52,
            "phantom": 0.18,
        }.get(key, 0.43)
        extra = 0
        if c["effects"] and c["theme_effects"].get(key, True):
            extra = mid * 0.23 + drive * (
                0.75 if key in ("cybernetic", "void", "lucy", "david") else 0.1
            )
        if THEMES[key].group == ("Anime", "Demon Slayer"):
            pulse *= {"gyutaro": 0.48, "daki": 0.74, "akaza": 0.82}.get(key, 1)
        return replace(
            f,
            pupil=f.pupil * (1 + change * drive * c["dilation"]),
            opening=f.opening * (1 - 0.075 * vol * (1 - min(1, drive * 2))),
            rotation=f.rotation + self.phase,
            shine=f.shine + 0.095 * high * c["reflection"],
            time=f.time + extra if f.time else 0,
            scale=1 + radius * drive,
            light=pulse,
            accent=high if c["dynamic_colors"] else 0,
            surge=beat if key == "glitch" and extra else 0,
        )
