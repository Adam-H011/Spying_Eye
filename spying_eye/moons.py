"""Upper Moon studies. Stroke paths use a 12 by 12 design grid."""

from functools import lru_cache
from math import atan2, hypot, pi, sin

# Left and right refer to the viewer. Paths are individual brush strokes.
UPPER = "5,0 5,5  5,2 9,2  2,5 10,5  2,7 4,7 4,9 2,9 2,10 4,10 3,12  6,7 11,7  8,6 8,7  8,8 6,10 9,10  10,9 6,12 11,11 10,10"
SEALS = {
    "kokushibo": "2,2 10,2  6,0 6,4  3,4 9,4  1,8 1,6 11,6 11,8  4,8 4,11 9,11 10,10  4,10 8,8",
    "doma": "1,4 11,4  3,2 6,2  7,0 8,6 10,11 11,9  9,1 10,2  2,6 6,6  4,6 4,10  1,11 7,9",
    "akaza": "5,0 2,3 9,2  8,1 10,3  1,5 11,5  6,3 4,6 1,8  7,5 11,8  6,6 4,8  8,7 4,10  9,9 5,12",
    "hantengu": "5,1 5,11  2,3 8,3  2,5 8,5 8,8 2,8 2,5  2,10 8,10  9,1 9,10 11,11 11,9  10,2 11,3",
    "daki": "2,12 2,2 4,2 3,5 4,8 2,9  5,2 10,2  8,0 8,4  5,4 11,4  7,4 5,7  9,4 10,6 11,6  6,8 10,8  8,7 8,11  5,11 11,11",
}
SEALS["gyutaro"] = SEALS["daki"]


@lru_cache(8)
def stencil(paths):
    mask = bytearray(128 * 128)
    for line in paths.split("  "):
        pts = [tuple(map(int, p.split(","))) for p in line.split()]
        for (a, b), (c, d) in zip(pts, pts[1:]):
            for k in range(65):
                cx = 64 + 7 * (a - 6 + (c - a) * k / 64)
                cy = 64 + 7 * (b - 6 + (d - b) * k / 64)
                for j in range(int(cy) - 4, int(cy) + 5):
                    for i in range(int(cx) - 4, int(cx) + 5):
                        if (i - cx) ** 2 + (j - cy) ** 2 <= 15:
                            mask[j * 128 + i] = 1
    return mask


def moon(r, a, x, y, n, f, s):
    key = s.key
    if r > 1:
        if key == "doma":
            return 3, 0.95 - 0.12 * abs(y)
        if key == "daki":
            return 3, 0.91 + 0.08 * n
        if key == "akaza":
            stripe = abs(sin(y * 9 + sin(x * 3)))
            return (9 if stripe < 0.11 else 8), 0.79 + 0.1 * n + 0.12 * y
        if key == "gyutaro":
            crack = abs(sin(10 * a + sin(r * 4) * 0.5))
            return (9 if crack < 0.095 else 8), 0.97 - 0.16 * (r - 1) + 0.06 * n
        if key == "hantengu":
            return (9 if y < -0.31 else 8), 0.74 + 0.2 * y + 0.08 * n
        ray = abs(sin(18 * a + 0.55 * sin(r * 9 + a * 7)))
        return (9 if ray < 0.38 else 8), max(0.39, 1.39 - 0.29 * r + 0.11 * n)
    if r > 0.925:
        return 4, 1
    if key == "kokushibo" and f.role != "rank":
        if abs(x) < 0.10 * f.pupil * (1 - abs(y)) + 0.025:
            return 4, 1
    else:
        right = (
            (f.side == "right")
            if key in ("kokushibo", "doma", "daki")
            else (f.side == "left")
        )
        if stencil(UPPER if right else SEALS[key])[
            int(64 + y * 64) * 128 + int(64 + x * 64)
        ]:
            return 4, 1
    if hypot(x + 0.43 + f.shine, y + 0.49) < 0.125 or hypot(x - 0.52, y - 0.32) < 0.069:
        return 3, 1
    glint = 0.08 * sin(27 * a + 4 * r) + 0.07 * n + 0.12 * f.light
    if key == "doma":
        angle = atan2(y, x if f.side == "left" else -x)
        return 10 + int(((angle / pi + 1) * 24 + 6) % 48), 0.96 + glint * 0.55
    if key == "daki" and (x * x + (y + 0.21) ** 2) < 0.29 * f.pupil:
        return 9, 0.91 + glint
    if key == "gyutaro" and r < 0.46 * f.pupil:
        return 9, 0.8 + glint
    return (10 if r > 0.78 else 1), 0.93 + glint + 0.08 * y


def rainbow():
    stops = [
        (105, 233, 244),
        (154, 246, 162),
        (255, 232, 107),
        (255, 142, 105),
        (254, 87, 120),
        (255, 186, 99),
        (252, 247, 144),
        (139, 242, 182),
        (105, 233, 244),
    ]
    return tuple(
        bytes(round(x + (y - x) * i / 6) for x, y in zip(a, b)).hex()
        for a, b in zip(stops, stops[1:])
        for i in range(6)
    )


def collection(make):
    for key, name, desc, base, radius, inks in (
        (
            "kokushibo",
            "Kokushibo",
            "Gold seals and six crimson eyes",
            "ffdc56",
            0.395,
            ("cb192b", "600e24", "ff9329"),
        ),
        (
            "doma",
            "Dōma",
            "Prismatic fan and ivory whites",
            "ffe580",
            0.414,
            ("ffe4cb", "ea8186", *rainbow()),
        ),
        (
            "akaza",
            "Akaza",
            "Honey gold and blue striations",
            "ffdb62",
            0.43,
            ("74daff", "397cc9", "ff9a36"),
        ),
        (
            "hantengu",
            "Hantengu",
            "Burning red and shadowed gold",
            "ffcd60",
            0.31,
            ("ff3029", "a40b21", "ffefab"),
        ),
        (
            "gyutaro",
            "Gyutaro",
            "Pale green under ochre lids",
            "bcd991",
            0.29,
            ("edb973", "755339", "e1efbc"),
        ),
        (
            "daki",
            "Daki",
            "Pearl green with a crimson core",
            "cee8af",
            0.392,
            ("efebff", "cb2844", "8dba91"),
        ),
    ):
        yield make(
            key,
            name,
            "Demon Slayer",
            desc,
            base,
            moon,
            radius=radius,
            lid="blade",
            effect="flame",
            fine_ink=True,
            inks=inks,
        )
