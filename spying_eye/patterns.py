"""Procedural materials. Samples return a pigment index and density in [0,1]."""

from math import cos, exp, pi, sin

from .observer import eye as original  # noqa: F401


# 0 shadow, 1 midtone, 2 light, 3 white, 4 ink, 5 steel, 6 red, 7 cyan
def scales(r, a, x, y, n, f, s):
    if r > 1:
        return 5, 0.44 + 0.3 * n + 0.2 * cos(9 * y + 4 * abs(x)) ** 2
    slit = s.pupil * f.pupil
    if abs(x) < slit * (1 - abs(y) ** 1.35) and r < 0.91:
        return 4, 1
    ray = sin(33 * a + sin(17 * a) + 5 * r + 0.42 * sin(f.time * 1.5)) + cos(
        51 * a - 7 * r
    )
    return (2 if r < 0.5 else 1), 0.8 + 0.15 * ray + 0.24 * n - 0.24 * r


def gravity(r, a, x, y, n, f, s):
    d = r - s.pupil * f.pupil
    if d < 0:
        return 4, 1
    stretch = 0.045 * sin(2 * a + f.time * 0.6) if f.time else 0
    line = exp(-abs(d + stretch) * 10)
    arc = 0.5 + 0.5 * sin(4 * (a - f.rotation) + 11 / (0.5 + r + stretch))
    return (
        3 if d < 0.09 else 2 if d < 0.24 else 1
    ), 0.18 + 0.87 * line + 0.65 * arc / (1 + 0.5 * r * r)


def mist(r, a, x, y, n, f, s):
    veil = 0.5 + 0.5 * sin(8 * y + 3 * sin(5 * x) + f.time * 0.88)
    return (
        0 if r < s.pupil * f.pupil else 2 if r < 1 else 1
    ), 0.29 + 0.38 * veil + 0.41 * exp(-abs(r - 0.85) * 6) + n * 0.12


def machine(r, a, x, y, n, f, s):
    if r > 1:
        return (5 if abs(y) < 0.15 else 0), 0.27 + 0.5 * (
            cos(15 * x + 5 * y) * 0.5 + 0.5
        ) ** 3
    if r < s.pupil * f.pupil:
        return 4, 1
    if f.time and abs(y - 0.85 * sin(f.time * 1.4)) < 0.062:
        return 3, 1
    if r < 0.48:
        return 2, 0.97
    if r < 0.72:
        return 5, 0.25 + 0.55 * ((a + f.rotation) * 6 / pi % 1)
    if r < 0.8:
        return 4, 1
    return (1 if (a - f.rotation) * 9 / pi % 1 > 0.23 else 0), 0.9


def digital(r, a, x, y, n, f, s):
    if r < s.pupil * f.pupil:
        return 4, 1
    if r > 1:
        return 5, 0.48 + 0.43 * n
    if abs(y) < 0.19:
        return (6 if x < 0 else 7), 0.9
    return (1 if n > 0.25 else 2), 0.38 + 0.54 * n


def phosphor(r, a, x, y, n, f, s):
    if r < s.pupil * f.pupil:
        return 4, 1
    scan = 0.25 if cos(y * 10.5) > 0 else 0.02
    return (2 if r < 1 else 1), (0.98 if r < 1 else 0.66) - scan + 0.06 * sin(
        f.time * 1.8 + 4 * y
    )


def tomoe(r, a, x, y, n, f, s):
    if r > 1:
        return 3, 0.7 + 0.23 * n
    if r < s.pupil * f.pupil or r > 0.94:
        return 4, 1
    # Fold into a single sector, then sweep a tapered hook around its rounded head.
    span = 2 * pi / s.marks
    angle = (a + pi / 3 - f.rotation + span / 2) % span - span / 2
    u, v = r * sin(angle), 0.61 - r * cos(angle)
    if u * u + v * v < 0.165**2:
        return 4, 1
    if -0.07 < u < 0.38 and abs(v + 0.12 + 0.22 * u - 1.7 * u * u) < 0.14 * (
        1 - u / 0.38
    ):
        return 4, 1
    if abs(r - 0.61) < 0.026:
        return 0, 0.95
    return 1, 1.0 - 0.27 * r * r + 0.12 * n


def rings(r, a, x, y, n, f, s):
    if r < s.pupil * f.pupil:
        return 4, 1
    band = (r / (0.37 + 0.004 * sin(f.time))) % 1
    if min(band, 1 - band) < 0.135:
        return 4, 1
    return 1, 0.8 + 0.12 * band + 0.08 * n


def dark_star(r, a, x, y, n, f, s):
    """Fold the iris into six sectors and taper each ray from the pupil."""
    if r > 1:
        return 3, 0.57 + 0.28 * n
    if r > 0.94:
        return 0, 0.82
    angle = (a + pi / 2 + pi / 6) % (pi / 3) - pi / 6
    along = r * cos(angle)
    side = abs(r * sin(angle))
    width = s.pupil * (0.78 + 0.22 * f.pupil) * max(0, 1 - along / 0.94) ** 1.05
    if side < width or r < s.pupil * f.pupil * 0.72:
        return 4, 1
    if (x + 0.43 + f.shine) ** 2 + (y + 0.39) ** 2 < 0.014:
        return 3, 1
    rim = exp(-17 * (side - width))
    glint = (0.5 + 0.5 * cos(32 * a + 6 * r + f.time)) ** 5
    return (
        2 if rim > 0.31 else 1
    ), 0.94 - 0.37 * r + 0.29 * rim + 0.22 * glint + 0.08 * n


def vessels(x, y):
    edge = abs(x)
    return edge > 1 and abs(sin(9 * y + 1.7 * edge + sin(13 * edge) * 0.6)) < 0.17


def veins(r, a, x, y, n, f, s):
    if r > 1:
        return (0, 0.88) if vessels(x, y) else (4, 0.84 + 0.14 * n)
    if r < s.pupil * f.pupil:
        return 4, 1
    if r > 0.89:
        return 2, 0.9
    return 1, 0.7 + 0.24 * sin(27 * a + 4 * r) + 0.25 * n + 0.08 * sin(f.time * 1.6)


def pearl(r, a, x, y, n, f, s):
    if r > 1:
        return (5, 0.68) if vessels(x, y) else (3, 0.73 + 0.22 * n)
    if r > 0.89:
        return 5, 0.71
    return (2 if r < 0.37 else 1), 0.73 + 0.16 * n + 0.05 * cos(a * 19 + r * 4)


def finish(spec, f, pen, k, letter, r, x, y, n, edge, w, px, i, effect):
    """Directional strokes and density accents for the built-in materials."""
    if spec.key == "rinnegan" and r >= spec.pupil * f.pupil:
        # Trace a dark tangential contour with brighter strokes between bands.
        spacing = max(0.345, 6.4 * px) + 0.006 * sin(f.time)
        band = r / spacing
        distance = abs(band - round(band))
        if distance < 0.16 and band > 0.5:
            pen, k = 0, 12
            if abs(x) < 0.42 * abs(y):
                letter = "_" if y > 0 else "-"
            elif abs(y) < 0.40 * abs(x):
                letter = "(" if x < 0 else ")"
            else:
                letter = "/" if x * y > 0 else chr(92)
        else:
            pen = 1
            k = max(
                3,
                min(15, round((0.51 + distance) * 15 * min(1, 0.65 + edge * w * 0.22))),
            )
            letter = ".:+x#@"[round(k / 3)]
    elif pen == 4 and r < 1:
        letter = "@"
    elif spec.marks and pen == 1 and k > 11:
        letter = "%%#@#&"[int(6 * n)]
    elif spec.key == "phantom" and abs(r - 0.86) < 0.12:
        letter = "*+oO"[int(n * 4)]
    elif spec.key == "retro" and pen != 4 and effect and i % 2 == 0:
        letter = ".:+*%@@"[round(k / 2.5)]
    elif r > 1 and spec.key == "kakugan" and pen == 0:
        letter = "/" if x * y > 0 else "\\"
    elif spec.key == "retro" and i % 2 and effect and pen != 4:
        letter = "---==+"[int(n * 6)]
    elif spec.lid == "housing" and r > 1:
        letter = "-" if abs(y) < 0.16 else ("|" if n < 0.3 else ":")
    elif spec.key == "predator" and r > 1 and pen == 5:
        letter = (">:*x%#" if x < 0 else "<:*x%#")[int(n * 6)]
    elif spec.key == "void" and pen == 3:
        letter = "@"
    if spec.key == "kokushibo" and r < 0.8 and pen == 4:
        # Give horizontal seal strokes their own glyph when rows are scarce.
        pen, k = 0, 6
        letter = "|" if abs(x) < 0.10 and y < -0.29 else "-" if y < 0.13 else "/"
    if spec.key == "geass" and r < 1 and pen == 3:
        letter = "@" if abs(x) < 0.25 else "/" if x > 0 else chr(92)
    if spec.key == "sasuke-rinnegan" and pen == 0:
        letter = "."
    if f.light and pen != 4:
        k = min(15, k + round(4 * f.light))
        if spec.key == "kakugan" and r > 1 and pen == 0 and f.light > 0.22:
            pen = 1
    return pen, k, letter
