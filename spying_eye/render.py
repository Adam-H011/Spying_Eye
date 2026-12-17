"""Terminal rasterizers and shared pigment ramps."""

from functools import lru_cache
from math import atan2, hypot, pi

from .config import default_color
from .observer import RESET, eye, palette, rgb
from .portrait import portrait
from .registry import THEMES


@lru_cache(64)
def pigments(code, extra=(), raw=False):
    base = bytes.fromhex(code)
    stops = [(0.41, 0), (0.99, 0), (0.54, 117), (0, 248), (0, 12), (0, 123)]
    samples = []
    for scale, add in stops:
        col = [round(min(255, a * scale + add)) for a in base]
        if add == 123:
            col = [145, 158, 177]
        if add == 12:
            col = [11, 10, 20]
        samples.append(col)
    samples.extend([[244, 42, 74], [69, 234, 250]])
    samples.extend(bytes.fromhex(code) for code in extra)
    if raw:
        return tuple(
            tuple(
                tuple(min(255, round(v * (0.27 + 0.76 * i / 15))) for v in color)
                for i in range(16)
            )
            for color in samples
        )
    return tuple(
        tuple(
            rgb(tuple(round(v * (0.52 + 0.48 * i / 15)) for v in color))
            for i in range(16)
        )
        for color in samples
    )


@lru_cache(12)
def mesh(w, h, aspect, lid):
    result = []
    for i in range(h):
        row = []
        for j in range(w):
            u = (2 * j + 1 - w) / (0.96 * w)
            v = (2 * i + 1 - h) * aspect / (0.96 * w)
            l = abs(u)
            curve = max(
                0,
                1
                - l
                ** {"blade": 1.38, "housing": 4, "round": 2.5, "droop": 1.6}.get(
                    lid, 1.83
                ),
            )
            if lid in ("round", "housing"):
                curve = curve**0.65
            tilt = {"blade": -0.24, "ink": -0.125, "droop": 0.18}.get(lid, 0) * l**1.7
            n = (71 * i + 31 * j + 13 * i * j) % 101 / 101
            row.append((u, v - tilt, curve, n))
        result.append(row)
    return result


@lru_cache(48)
def observer_inks(code):
    return palette(code)


def render(w, h, f, c):
    if w <= 0 or h <= 0:
        return []
    if c["layout"] != "single":
        from .layouts import compose

        return compose(w, h, f, c, render)
    spec = THEMES[c["theme"]]
    code = default_color(c)
    if f.accent:
        code = bytes(
            min(255, v + round((255 - v) * f.accent * 0.34))
            for v in bytes.fromhex(code)
        ).hex()
    if spec.painter is eye:
        return list(
            eye(
                w,
                h,
                f.x,
                f.y,
                f.opening,
                observer_inks(code),
                f.pupil,
                f.shine,
                c["aspect"],
                f.scale,
                f.light,
            )
        )
    hd = c["hd"] and spec.group[0] == "Anime"
    colors = pigments(code, spec.inks, hd)
    ramp = spec.density
    rows = []
    effect = c["effects"] and c["theme_effects"].get(spec.key, True)
    if spec.group[0] == "Anime":
        if hd:
            from .blocks import render_blocks

            return render_blocks(w, h, f, c, spec, colors, effect)
        return portrait(w, h, f, c, spec, colors, effect)
    glitch = spec.effect == "offset" and (
        f.surge > 0.21 or spec.effect == "offset" and f.time and f.time % 5.3 < 0.32
    )
    # Supersample the narrow ink strokes where the character grid would alias.
    aa = (spec.marks or spec.fine_ink) and c["quality"] != "eco"
    px = 1 / (0.96 * w * spec.radius * f.scale)
    py = px * c["aspect"] / 2
    offsets = (
        (0, 0),
        (0.56 * px, 1.15 * py),
        (-0.56 * px, -1.15 * py),
        (0.56 * px, -1.15 * py),
        (-0.56 * px, 1.15 * py),
    )
    if c["quality"] == "high":
        offsets += ((-0.78 * px, 0), (0.78 * px, 0), (0, -1.55 * py), (0, 1.55 * py))
    for i, line in enumerate(mesh(w, h, c["aspect"], spec.lid)):
        prev = None
        row = []
        jump = glitch and (i + int(f.time * 9)) % 7 == 0
        for u, v, arch, n in line:
            edge = arch * spec.aperture * (1 if spec.shutter else f.opening) - abs(v)
            if arch <= 0 or edge < 0:
                if arch > 0 and (
                    edge > -1.6 / w or (f.opening < 0.12 and abs(v) < 2 / w)
                ):
                    ink, letter = colors[0][11], "-"
                else:
                    if arch and n > 0.64 and edge > -0.19 and f.opening > 0.35:
                        ink, letter = colors[0][4], "." if n < 0.89 else ":"
                    else:
                        row.append(" ")
                        continue
            else:
                x = (u - f.x) / (spec.radius * f.scale) + (0.14 if jump else 0)
                y = (v - f.y) / (spec.radius * f.scale)
                r = hypot(x, y)
                a = atan2(y, x)
                if spec.shutter and r >= f.opening * 1.08 and r < 1.08:
                    pen, b = 5, 0.24 + 0.55 * ((a * 4 / pi + r * 0.5) % 1)
                else:
                    pen, b = spec.painter(r, a, x, y, n, f, spec)
                    if aa and r < 1.1:
                        ink_count = int(pen == 4)
                        for dx, dy in offsets[1:]:
                            xx, yy = x + dx, y + dy
                            p, t = spec.painter(
                                hypot(xx, yy), atan2(yy, xx), xx, yy, n, f, spec
                            )
                            ink_count += int(p == 4)
                            if pen == 4 and p != 4:
                                pen, b = p, t
                        if ink_count > len(offsets) * 0.45:
                            pen, b = 4, 0.98
                        elif ink_count:
                            b *= 1 - 0.98 * ink_count / len(offsets)
                    if not effect and spec.effect == "veins" and r > 1:
                        pen, b = (4, 0.93) if spec.dark else (3, 0.72)
                    if jump and pen != 4:
                        pen = 6 if i % 2 else 7
                    if (
                        spec.pupil
                        and r < 0.86
                        and not spec.marks
                        and spec.highlight
                        and hypot(x + 0.31 + f.shine, y + 0.32) < max(0.095, px)
                    ):
                        pen, b = 3, 1
                if pen != 4:
                    b *= min(1, 0.48 + edge * w * 0.26)
                    b += f.alert * 0.06 + f.light * (
                        0.32 if spec.key == "retro" and i % 2 else 0.18
                    )
                k = min(15, max(0, round(b * 15)))
                letter = ramp[round(k * (len(ramp) - 1) / 15)]
                if spec.finish:
                    pen, k, letter = spec.finish(
                        spec, f, pen, k, letter, r, x, y, n, edge, w, px, i, effect
                    )
                elif pen == 4 and r < 1:
                    letter = "@"
                ink = colors[pen][k]
            if ink != prev:
                row.append(ink)
                prev = ink
            row.append(letter)
        rows.append("".join(row) + RESET)
    return rows
