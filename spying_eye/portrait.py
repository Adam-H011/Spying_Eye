"""Foreground-only ASCII coverage for illustrated eyes.

A cell is about twice as tall as it is wide. Probe both sides at four
heights, then place a glyph whose strokes lie on the lit side of the edge.
Coordinates for the eyelid, the moving iris and the material are separate.
"""

from functools import lru_cache
from math import atan2, hypot, pi, sin

from .observer import RESET

# (upper arc, lower arc, corner tilt, curvature, canthus slope, iris offset)
# Positive y points down. Offsets move the lens under the upper lid.
PROFILES = {
    "almond": (0.47, 0.49, -0.06, 1.83, 0, 0),
    "blade": (0.38, 0.44, -0.18, 1.55, -0.13, -0.05),
    "ink": (0.48, 0.51, -0.15, 1.85, -0.09, -0.035),
    "round": (0.54, 0.55, -0.06, 2.35, -0.045, -0.035),
    "housing": (0.43, 0.38, 0.04, 3.6, -0.11, 0.00),
    "lucy": (0.27, 0.48, -0.195, 1.92, -0.12, -0.145),
    "rebecca": (0.42, 0.56, -0.09, 2.16, -0.16, -0.08),
    "david": (0.225, 0.442, -0.145, 2.30, -0.13, -0.098),
    "faraday": (0.185, 0.265, -0.08, 1.92, -0.11, -0.075),
    "doma": (0.333, 0.415, -0.11, 1.9, -0.21, -0.04),
    "akaza": (0.36, 0.42, 0.14, 1.6, -0.29, -0.05),
    "hantengu": (0.47, 0.535, -0.04, 2.45, -0.28, -0.08),
    "gyutaro": (0.19, 0.47, -0.13, 2.16, -0.11, -0.12),
    "daki": (0.44, 0.48, -0.12, 2.02, -0.26, -0.065),
    "kokushibo": (0.48, 0.51, -0.11, 1.93, -0.22, 0.005),
    "six-eyes": (0.40, 0.49, -0.12, 2.25, -0.035, -0.105),
    "kaneki": (0.32, 0.41, -0.18, 1.59, -0.24, -0.035),
    "kurama": (0.41, 0.44, -0.17, 1.53, -0.22, -0.065),
    "geass": (0.47, 0.51, -0.135, 1.93, -0.17, -0.06),
    "byakugan": (0.4, 0.45, -0.1, 1.75, -0.18, -0.06),
}


def glyph(mask):
    """Two bits per row, from the top down. Encode stroke direction."""
    rows = [(mask >> (i * 2)) & 3 for i in range(4)]
    lit = bin(mask).count("1")
    if not lit:
        return "@"
    if lit == 8:
        return "#"
    if not any(rows[1:]):
        return "'"
    if not any(rows[:3]):
        return "_"
    if not any(rows[2:]):
        return '"' if lit >= 3 else "'"
    if not any(rows[:2]):
        return "u" if lit >= 3 else ","
    if not rows[0] and not rows[3]:
        return "=" if lit >= 3 else "-"
    if not mask & 85 or not mask & 170:
        return "|" if lit >= 3 else ":"
    slope = sum((2 * i - 3) * ((row == 2) - (row == 1)) for i, row in enumerate(rows))
    if abs(slope) >= 3 and lit <= 5:
        return "/" if slope < 0 else chr(92)
    if not rows[1] and not rows[2]:
        return ":"
    if lit <= 3:
        return "+"
    if lit == 4:
        return "x"
    if not rows[0]:
        return "w"
    if not rows[3]:
        return "M"
    return "%"


GLYPHS = tuple(glyph(m) for m in range(256))


@lru_cache(32)
def grid(w, h, aspect, profile):
    top, bottom, tilt, curve, slant, _ = PROFILES[profile]
    unit = 2 / (0.97 * w)
    cols = []
    for j in range(w):
        x = (j - (w - 1) * 0.5) * unit
        t = abs(x)
        arch = max(0.0, 1 - t**curve)
        seam = slant * x + tilt * t * t
        cols.append((x, seam, top * arch, bottom * arch))
    return cols, [(i - (h - 1) * 0.5) * unit * aspect for i in range(h)]


def geometry(w, h, aspect, s, f):
    profile = s.key if s.key in PROFILES else s.lid
    if profile not in PROFILES:
        profile = "almond"
    columns, rows = grid(w, h, aspect, profile)
    unit = 2 / (0.97 * w)
    if f.side == "left":
        columns = [
            (u, mirror[1], up, down)
            for (u, _, up, down), mirror in zip(columns, reversed(columns))
        ]
    cy = PROFILES[profile][-1] + 0.58 * f.y
    if s.key == "hantengu":
        cy += 0.08 * (f.pupil - 1)
    # Limit the angle of a glance without bending the moving emblem.
    cx = 0.73 * f.x
    if f.episode:
        # Open the lid and narrow the silhouette. Leave room for afterimages.
        e = f.episode
        cy += 0.098 * e
        opened = []
        for u, seam, up, down in columns:
            taper = max(0, 1 - e * (abs(u) / 0.75) ** 4)
            opened.append(
                (
                    u,
                    seam * (1 - 0.65 * e),
                    up * (1 + 1.1 * e) * taper,
                    down * (1 + 0.12 * e) * taper,
                )
            )
        columns = opened
    return columns, rows, unit, cx, cy


def echo(u, v, f, unit):
    # Two displaced contours and a few broken scan lines. Keep the effect
    # within the logo, and let a blink close every copy simultaneously.
    e = f.episode * f.opening
    if not e:
        return None
    jump = 0.045 * sin(9 * f.time) + 0.065 * f.light
    if abs(v - 0.18) < 0.04 or abs(v + 0.27) < 0.034:
        u += e * (0.13 + jump)
    for sign in (-1, 1):
        x = u - sign * (0.19 + 0.385 * e + jump)
        y = v + sign * (0.09 + 0.19 * e)
        arch = 1 - (x / 0.40) ** 2
        d = 0.31 * arch * e - abs(y - 0.04 * x)
        if arch > 0 and d >= -unit * 0.45:
            if d < unit * 0.75 or x * x + y * y < 0.045**2:
                return 9, 0.45 + 0.45 * e
            if d > 0.07:
                return 10, (0.4 + 0.57 * e)
            return 8, 0.6 + 0.35 * e
    return None


def material(s, f, x, y, n, effect):
    r = hypot(x, y)
    if r > 1 and not effect and s.effect == "veins":
        return (4, 0.88) if s.dark else (3, 0.73)
    a = atan2(y, x)
    if s.shutter and f.opening * 1.06 <= r < 1.06:
        return 5, 0.22 + 0.54 * ((a * 4 / pi + r * 0.5) % 1)
    return s.painter(r, a, x, y, n, f, s)


def sample(s, f, x, y, n, dx, dy, r, effect, eco):
    """Resolve fine ink, bright stars and catchlights without averaging away tips."""
    pen, b = material(s, f, x, y, n, effect)
    if eco or r > 1.0 + dy * 1.3 and s.effect != "pulse":
        return pen, b, 0 if pen == 4 else 255
    mask = stars = 0
    value = 0
    count = 0
    best = pen
    bright = s.effect in ("sparkle", "glow", "shimmer", "scan", "neon", "veins")
    for k, yy in enumerate(
        (y - 0.75 * dy, y - 0.25 * dy, y + 0.25 * dy, y + 0.75 * dy)
    ):
        for side, xx in enumerate((x - 0.5 * dx, x + 0.5 * dx)):
            shade, level = material(s, f, xx, yy, n, effect)
            if shade == 4:
                continue
            bit = 1 << (2 * k + side)
            mask |= bit
            if bright and shade == 3 and xx * xx + yy * yy < 0.91:
                stars |= bit
            if pen == 4 and (not count or xx * xx + yy * yy < 1):
                best = shade
            count += 1
            value += level
    if not count:
        return 4, 1, 0
    if stars and (pen == 3 or stars & (stars - 1)):
        return 3, 1, stars
    if mask != 255:
        return best, value / count, mask
    return best, (b + value / count) * 0.5, mask


def portrait(w, h, f, c, s, colors, effect):
    columns, rows, unit, cx, cy = geometry(w, h, c["aspect"], s, f)
    radius = s.radius * f.scale
    dx = 1 / (0.97 * w * radius)
    dy = dx * c["aspect"]
    size = dy * radius
    shutter = s.shutter
    lid = 1 if shutter else f.opening
    eco = c["quality"] == "eco"
    lines = []
    for i, v in enumerate(rows):
        row = []
        prev = None
        jump = (
            f.episode * (0.12 + 0.05 * sin(12 * f.time))
            if abs(v - 0.23) < 0.031 or abs(v + 0.27) < 0.034
            else 0
        )
        for j, (u, seam, upper, lower) in enumerate(columns):
            if f.episode:
                u += jump
            edge = min(v - seam + upper * lid, seam + lower * lid - v)
            n = ((71 * i + 31 * j + 13 * i * j) % 101) / 101
            if upper <= 0 or edge < 0 or lid < 0.055:
                gap = abs(v - seam) if lid < 0.055 else -edge
                trail = echo(u, v, f, unit) if f.episode else None
                if trail:
                    pen, b = trail
                    k = round(15 * b)
                    letter = "-" if jump else "%X+*"[int(n * 4)]
                elif gap < size * 0.53 and upper > 0:
                    pen = 5 if not s.dark else 0
                    k = 12 if lid < 0.055 else 7
                    letter = "-" if v < seam or lid < 0.055 else "_"
                elif (
                    gap < size * 1.25
                    and upper > 0
                    and lid > 0.5
                    and v < seam
                    and n > 0.36
                ):
                    pen, k, letter = 5, 2, "." if n < 0.8 else "'"
                else:
                    row.append(" ")
                    continue
            else:
                x, y = (u - cx) / radius, (v - cy) / radius
                r = hypot(x, y)
                pen, b, mask = sample(s, f, x, y, n, dx, dy, r, effect, eco)
                if pen == 4:
                    k, letter = 15, "@"
                else:
                    # Soft limbal shadow, upper lash shadow and lower tear line.
                    if r > 1 and pen == 3:
                        b *= 0.82 + 0.15 * n + 0.10 * v
                    elif r < 1:
                        b *= 0.94 + 0.09 * y
                    b *= min(1, 0.52 + edge / (1.75 * size))
                    b += f.alert * 0.05 + f.light * 0.16
                    k = min(15, max(0, round(15 * b)))
                    if f.episode > 0.55 and pen == 3:
                        pen = 11
                    if mask != 255:
                        letter = GLYPHS[mask]
                        if pen == 3 and r < 0.94 and s.effect in ("sparkle", "glow"):
                            letter = "@" if bin(mask).count("1") >= 4 else "*"
                        if pen != 3:
                            k = max(1, k - (8 - bin(mask).count("1")) // 2)
                    elif pen == 11:
                        letter = "=+x*%#"[min(5, max(0, int(k * 0.38 + 2 * n - 2)))]
                    elif pen == 3 and r < 0.98:
                        letter = "@"
                    elif r > 1 and pen == 3:
                        letter = " .:;=+x*%#"[min(9, int(k * 0.45 + 2 * n))]
                    elif r > 1 and s.key == "kokushibo":
                        letter = (
                            "|"
                            if abs(x) < abs(y) * 0.7
                            else "-"
                            if abs(y) < abs(x) * 0.32
                            else "/"
                            if x * y < 0
                            else chr(92)
                        )
                    elif r > 1 and s.effect == "veins" and pen == 0:
                        letter = "/" if x * y > 0 else chr(92)
                    else:
                        letter = " .:;=+*xXo0%#&@@"[k]
            ink = colors[pen][k]
            if prev != ink:
                row.append(ink)
                prev = ink
            row.append(letter)
        lines.append("".join(row) + RESET)
    return lines
