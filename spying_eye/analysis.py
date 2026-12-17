"""Playback filter bank. Only envelope values and beat intervals survive a block."""

from math import exp, pi, sqrt
from statistics import median
from typing import NamedTuple


class Levels(NamedTuple):
    volume: float = 0
    bass: float = 0
    mid: float = 0
    treble: float = 0
    beat: float = 0
    bpm: int = 0


class Analyzer:
    def __init__(self, rate=16000, auto=True):
        self.auto = auto
        self.rate = rate
        self.a, self.b = [1 - exp(-2 * pi * f / rate) for f in (190, 2400)]
        self.low = self.body = self.average = 0.0
        self.peak = 0.16
        self.last = -10
        self.intervals = []
        self.levels = Levels()

    def feed(self, samples, now):
        dt = len(samples) / self.rate
        low, body, a, b = self.low, self.body, self.a, self.b
        energies = [0.0] * 4
        if max(samples) > 130 or min(samples) < -130:
            total = bass = mid = high = 0.0
            for x in samples:
                low += a * (x - low)
                body += b * (x - body)
                total += x * x
                bass += low * low
                mid += (body - low) ** 2
                high += (x - body) ** 2
            energies = [
                sqrt(e / len(samples)) / 32768 for e in (total, bass, mid, high)
            ]
            self.low, self.body = low, body
        else:
            self.low = self.body = 0.0
        level = energies[0]
        self.peak = max(0.035, level, self.peak * exp(-dt / 3))
        scale = 0.72 / self.peak if self.auto else 3.0
        onset = level + 0.6 * energies[1]
        hit = onset > max(0.014, self.average * 1.65) and now - self.last >= 0.24
        self.average += (onset - self.average) * (1 - exp(-dt / 0.13))
        if hit:
            interval = now - self.last
            self.intervals = (
                (self.intervals + [interval])[-6:] if interval <= 1.3 else []
            )
            self.last = now
        bpm = 0
        if len(self.intervals) >= 4 and now - self.last < 1.5:
            period = median(self.intervals)
            if max(abs(v - period) for v in self.intervals) < 0.09 * period:
                bpm = round(60 / period)
        targets = [min(1, max(0, v - 0.003) * scale) for v in energies] + [float(hit)]

        def smooth(old, new):
            return old + (new - old) * (1 - exp(-dt / (0.024 if new > old else 0.155)))

        values = [smooth(old, v) for old, v in zip(self.levels, targets)]
        self.levels = Levels(*(v if v > 0.004 else 0 for v in values), bpm)
        return self.levels
