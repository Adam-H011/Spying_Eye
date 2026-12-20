"""Optional 2x2 true-color terminal cells for fine iris detail."""

from functools import lru_cache
from math import sin

from .observer import RESET, rgb
from .portrait import echo, geometry, material

# Bits are top-left, top-right, bottom-left and bottom-right.
QUADS = " ▘▝▀▖▌▞▛▗▚▐▜▄▙▟█"


@lru_cache(8192)
def mix(a, b):
    if a == b:
        return a
    if a is None:
        return b
    if b is None:
        return a
    return ((a[0] + b[0]) // 2, (a[1] + b[1]) // 2, (a[2] + b[2]) // 2)


def mean(points):
    n = len(points)
    if n == 1:
        return points[0]
    if n == 2:
        return mix(*points)
    return tuple(sum(channel) // n for channel in zip(*points))


@lru_cache(16384)
def encode(points):
    # Boundary cells always use the terminal's own background. Inside the
    # eye, split along the highest-contrast channel to preserve thin ink.
    if None in points:
        mask = sum(1 << i for i, p in enumerate(points) if p)
        return mask, mean([p for p in points if p]) if mask else None, None
    if points[0] == points[1] == points[2] == points[3]:
        return 15, points[0], None
    channel = max(zip(*points), key=lambda c: max(c) - min(c))
    if max(channel) - min(channel) < 10:
        return 15, mean(points), None
    threshold = (max(channel) + min(channel)) // 2
    mask = sum(1 << i for i, x in enumerate(channel) if x > threshold)
    return (
        mask,
        mean([p for p, k in zip(points, channel) if k > threshold]),
        mean([p for p, k in zip(points, channel) if k <= threshold]),
    )


@lru_cache(2048)
def foreground(color):
    return rgb(color)


@lru_cache(2048)
def background(color):
    return "\033[49m" if color is None else f"\033[48;2;{color[0]};{color[1]};{color[2]}m"


def line(cells):
    out = []
    fg = bg = None
    for cell in cells:
        mask, front, back = encode(cell)
        if back != bg:
            out.append(background(back))
            bg = back
        if front and front != fg:
            out.append(foreground(front))
            fg = front
        out.append(QUADS[mask])
    return "".join(out) + RESET


def coverage(columns, i, v, unit, lid, jump=0, frame=None):
    # Cache only the fixed eyelid and grain. Moving iris samples stay exact.
    outline = []
    inside = []
    for j, (u, seam, upper, lower) in enumerate(columns):
        u += jump
        edge = min(v - seam + upper * lid, seam + lower * lid - v)
        if edge >= 0 and upper > 0 and lid >= 0.055:
            inside.append(
                (
                    j,
                    u,
                    min(1, 0.43 + edge * 4.2),
                    ((71 * i + 31 * j + 13 * i * j) % 101) / 101,
                )
            )
            continue
        gap = abs(v - seam) if lid < 0.055 else -edge
        trail = echo(u, v, frame, unit) if frame else None
        if trail:
            outline.append((j, trail[0], round(trail[1] * 15)))
        elif gap < max(0.036, unit * 0.77) and upper > 0:
            outline.append((j, 5, 10) if lid < 0.055 else (j, 4, 15))
    return outline, inside


@lru_cache(8)
def open_scans(columns, rows, unit):
    return tuple(coverage(columns, i, v, unit, 1) for i, v in enumerate(rows))


def render_blocks(w, h, f, c, s, colors, effect):
    aspect = c["aspect"]
    columns, rows, unit, cx, cy = geometry(w * 2, h * 4, aspect / 2, s, f)
    radius = s.radius * f.scale
    lid = 1 if s.shutter else f.opening
    boost = f.alert * 0.05 + f.light * 0.14
    lines = []
    previous = None
    scans = (
        open_scans(tuple(columns), tuple(rows), unit)
        if lid == 1 and not f.episode and w * h <= 750
        else None
    )
    for i, v in enumerate(rows):
        scan = [None] * len(columns)
        jump = (
            f.episode * (0.12 + 0.05 * sin(12 * f.time))
            if abs(v - 0.23) < 0.031 or abs(v + 0.27) < 0.034
            else 0
        )
        outline, inside = (
            scans[i]
            if scans
            else coverage(columns, i, v, unit, lid, jump, f if f.episode else None)
        )
        for j, pen, level in outline:
            scan[j] = colors[pen][level]
        for j, u, shade, n in inside:
            x, y = (u - cx) / radius, (v - cy) / radius
            pen, b = material(s, f, x, y, n, effect)
            if pen != 4:
                if x * x + y * y > 1 and pen == 3:
                    b = 0.93 + 0.075 * v + 0.028 * n
                elif pen != 3:
                    b *= 0.91 + 0.14 * y
                b = b * shade + boost
            if f.episode > 0.55 and pen == 3:
                pen = 11
            scan[j] = colors[pen][min(15, max(0, round(b * 15)))]
        if not i % 2:
            previous = scan
        else:
            half = [mix(a, b) for a, b in zip(previous, scan)]
            if i % 4 == 1:
                top = half
            else:
                lines.append(
                    line(
                        [
                            (top[k], top[k + 1], half[k], half[k + 1])
                            for k in range(0, 2 * w, 2)
                        ]
                    )
                )
    return lines
