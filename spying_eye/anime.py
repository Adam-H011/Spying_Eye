"""Procedural fan studies in iris-local coordinates. No image assets at runtime."""

from math import cos, exp, hypot, pi, sin


def sector(a, count, phase=0):
    half = pi / count
    return (a - phase + half) % (2 * half) - half


def mangekyou(r, a, x, y, n, f, s):
    if r > 1:
        return 3, 0.69 + 0.21 * n
    ink = (4, 1)
    red = (1, 1 - 0.19 * r * r + 0.1 * n)
    if r > 0.95:
        return ink
    a -= f.rotation
    key = s.key
    pupil = s.pupil * f.pupil
    t = sector(a, 3, -pi / 2)
    u, v = r * cos(t), r * sin(t)
    if key == "mangekyou-itachi":
        # Three swept blades with tapering tips.
        blade = sector(a - 0.95 * r * r + 0.42, 3, -pi / 2)
        inside = r > 0.15 and (r < 0.32 or abs(blade) < 0.95 * (1 - r) ** 1.18 + 0.055)
        return ink if inside and r > pupil else red
    if key == "mangekyou-izuna":
        return ink if r > pupil and (r < 0.63 or abs(v) < 0.222) else red
    if key == "mangekyou-shisui":
        t = sector(a, 4)
        u, v = r * cos(t), r * sin(t)
        return (
            ink
            if r < pupil
            or (
                r > 0.235
                and (
                    r < 0.52
                    or -0.45 * (1 - u) < v < 0.88 * (1 - u)
                    and u > 0.38
                    and v < 0.13
                )
            )
            else red
        )
    if key in ("mangekyou-madara", "eternal-madara"):
        d = hypot(u - 0.57, v)
        if d < 0.143:
            return red
        if key == "eternal-madara" and u > 0.57 and abs(v) < 0.093:
            return ink
        boundary = 0.737 - 0.038 * cos(3 * t) + 0.075 * sin(3 * t)
        return ink if r < pupil or d < 0.25 or abs(r - boundary) < 0.058 else red
    if key == "mangekyou-obito":
        # Offset crescents wrap the three spokes.
        arc = hypot(u + 0.015, v - 0.30)
        blade = u > 0.19 and -0.25 + 0.28 * u < v < 0.41 * (1 - u) + 0.12
        return (
            ink
            if r > pupil and (r < 0.39 or blade or (0.64 < arc < 0.765 and v < 0))
            else red
        )
    # Intersections of three long lens shapes form Sasuke's six petals.
    petal = abs(sector(a, 6, pi / 2))
    edge = r * sin(petal) - 0.45 * (1 - (r * cos(petal)) ** 2)
    if key == "eternal-sasuke":
        if r < pupil:
            return red
        if r < 0.31 or (abs(v) < 0.17 * (1 - u) + 0.026 and u > 0.15):
            return ink
    elif r < pupil:
        return ink
    inner = r * sin(pi / 3 - petal) - 0.45 * (1 - (r * cos(pi / 3 - petal)) ** 2)
    return (
        ink
        if edge > -0.018
        or abs(inner) < 0.042
        or abs(r * cos(petal) - 0.45 * (1 - (r * sin(petal)) ** 2)) < 0.031
        else red
    )


def six_tomoe(r, a, x, y, n, f, s):
    # Two alternating triangles on the first two concentric tracks.
    if r < s.pupil * f.pupil:
        return 4, 1
    spacing = 0.388 + 0.006 * sin(f.time)
    for j, phase in ((1, -pi / 2), (2, pi / 2)):
        t = sector(a, 3, phase)
        u, v = r * sin(t), r * cos(t) - j * spacing
        if u * u + v * v < 0.123**2 or (
            0 < u < 0.215
            and abs(v - 0.075 + 0.035 * u + 2 * u * u) < 0.07 * (1 - u / 0.215)
        ):
            return 4, 1
    band = abs(r / spacing - round(r / spacing))
    return (0, 0.71) if r > 0.22 and band < 0.114 else (1, 0.83 + 0.23 * band)


def kurama(r, a, x, y, n, f, s):
    if r > 1:
        return 3, 0.77 + 0.2 * n
    if r > 0.92 or abs(x) < s.pupil * f.pupil * (1 - abs(y) ** 1.6):
        return 4, 1
    fire = sin(a * 31 + sin(13 * a) + 5 * r + f.time)
    return (8 if r < 0.56 + 0.09 * fire else 1), 0.95 - 0.18 * r + 0.12 * fire


def kokushibo(r, a, x, y, n, f, s):
    # Middle eye. Stroke groups for the upper and lower halves of 壱.
    if r > 1:
        ray = abs(sin(15 * a + 0.33 * sin(r * 8 + a * 7)))
        return (4 if ray < 0.25 else 6), max(0.45, 1.52 - 0.46 * r)
    if r > 0.92:
        return 4, 1
    cross = (
        abs(y + 0.44) < 0.066 and abs(x) < 0.56 or abs(x) < 0.072 and -0.72 < y < -0.24
    )
    bar = abs(y + 0.22) < 0.058 and abs(x) < 0.4
    crown = abs(y) < 0.052 and abs(x) < 0.66 or 0.54 < abs(x) < 0.67 and 0 < y < 0.21
    hook = (
        -0.32 < x < -0.19
        and 0.16 < y < 0.51
        or abs(y - 0.51) < 0.072
        and -0.30 < x < 0.4
        or 0.30 < x < 0.43
        and 0.36 < y < 0.53
        or -0.24 < x < 0.31
        and abs(y - 0.26 + 0.32 * x) < 0.06
    )
    if cross or bar or crown or hook:
        return 4, 1
    return (8 if r > 0.73 else 1), 0.94 + 0.09 * sin(
        18 * a + 3 * r + f.time * 0.6
    ) + 0.08 * n


def rebecca(r, a, x, y, n, f, s):
    if r > 1:
        return 6, 0.78 + 0.17 * n - 0.1 * y
    if 0.25 < x < 0.98 and abs(y + 0.26 + f.shine) < 0.105:
        return 3, 1
    if r < 0.61 * f.pupil:
        return (9 if y > 0.39 else 8), 0.76 + 0.17 * y
    return (1 if y > 0.24 else 10), 0.92 + 0.08 * cos(8 * a + f.time)


def lucy(r, a, x, y, n, f, s):
    if r > 1:
        return (5 if y < -0.44 else 3), 0.93
    if r > 0.92 or r < 0.148 * f.pupil or abs(r - 0.446) < 0.032:
        return 4, 1
    if x < -0.28 and abs(y + 0.21 + 0.13 * x + f.shine) < 0.092:
        return 3, 1
    if 0.52 < r < 0.81 and y > 0.46 + abs(x) * 0.26:
        return 8, 1
    scan = exp(-90 * (y - 0.72 * sin(f.time * 1.3)) ** 2) if f.time else 0
    return (9 if y < -0.14 else 1), 0.87 + 0.1 * n + 0.19 * scan


def david(r, a, x, y, n, f, s):
    if r > 1:
        return 8, 0.4 + 0.23 * n + 0.21 * abs(sin(23 * a + 4 * r))
    if (
        r > 0.94
        or hypot(x - (0.054 * f.light * sin(9 * f.time) if f.time else 0), y)
        < 0.093 * f.pupil
    ):
        return 4, 1
    if f.time:
        shift = 0.16 * sin(4 * f.time) * (0.33 + f.light)
        if abs(hypot(x + shift, y) - 0.84) < 0.055:
            return (7 if x > 0 else 6), 0.79
    return 1, 0.95 - 0.13 * r + 0.07 * n


def faraday(r, a, x, y, n, f, s):
    if r > 1:
        return (3 if abs(y) < 0.18 else 8), 0.73 + 0.18 * n
    if r < 0.31 * f.pupil or r > 0.91:
        return 4, 1
    if 0.56 < r < 0.67:
        return 0, 0.73
    return (2 if r < 0.45 or cos(9 * (a - f.rotation)) > 0.82 else 1), 0.97 - 0.28 * r


def smasher(r, a, x, y, n, f, s):
    if r > 1:
        return (5 if abs(y + 0.56 * x) < 0.07 else 8), 0.33 + 0.2 * n
    # Recessed visor, two distinct red emitters on one plate.
    d = min(hypot(x + 0.38, y + 0.08), 1.53 * hypot(x - 0.44, y + 0.27))
    if d < 0.092 * f.pupil:
        return 2, 1
    if d < 0.235:
        return 1, 1.2 - 2.7 * d
    if 0.83 < r < 0.93 and cos(6 * (a - f.rotation)) > 0.16:
        return 5, 0.44
    return 8, 0.43 + 0.18 * n + 0.26 * exp(-6 * d)


def crystal(r, a, x, y, n, f, s):
    if r > 1:
        return 3, 0.78 + 0.22 * n
    if r < s.pupil * f.pupil:
        return 8, 0.62 + 0.33 * r
    if r > 0.93:
        return 0, 1
    fracture = sin(43 * a + 5 * sin(8 * a) + 12 * r + f.time * 0.45) * cos(
        9 * a - 22 * r
    )
    if (
        hypot(x + 0.51 + f.shine, y + 0.38) < 0.143
        or hypot(x - 0.43, y - 0.51) < 0.18
        or fracture > 0.69
    ):
        return 3, 1
    return (
        7 if y > 0.14 else 2 if fracture > 0.28 else 1
    ), 0.72 + 0.3 * y + 0.35 * fracture + 0.25 * n


def geass(r, a, x, y, n, f, s):
    if r > 1:
        return 3, 0.9 - 0.14 * n
    if r > 0.92:
        return 0, 0.61
    u = abs(x)
    # Narrow rising wings and a hollow, angular pendant.
    wing = abs(y + 0.012 + 0.57 * u + 0.33 * u * u) if u > 0.11 else 2
    pendant = abs(u + abs(y - 0.09) - 0.245) if y > -0.046 else 2
    d = min(wing, pendant)
    if d < 0.107 - 0.052 * u:
        return 3, 1
    if d < 0.145:
        return 1, 0.95
    return (4 if r < 0.156 * f.pupil else 8), 0.53 + 0.34 * (1 - r) + 0.16 * sin(
        f.time
    ) * exp(-4 * d)


def hoshino(r, a, x, y, n, f, s):
    if r > 1:
        return 3, 0.79 + 0.18 * n
    if r > 0.95:
        return 0, 0.92
    t = sector(a, 6, pi / 2)
    u, v = r * cos(t), abs(r * sin(t))
    width = 0.282 * (0.72 + 0.28 * f.pupil) * max(0, 1 - u / 0.96) ** 1.09
    dark = s.dark
    if v < width or r < 0.184 * f.pupil:
        return (4 if dark else 3), 1
    if hypot(x + 0.54 + f.shine, y + 0.22) < 0.114 or hypot(x - 0.58, y - 0.34) < 0.077:
        return 3, 1
    glint = max(0, cos(26 * a + 8 * r + f.time)) ** 12
    if n > 0.89 and glint > 0.3:
        return 3, 0.97
    return (
        8 if y > 0.22 else 1
    ), 0.68 + 0.23 * y + 0.26 * glint + 0.27 * n + 0.29 * exp(-18 * (v - width))


def kaneki(r, a, x, y, n, f, s):
    if abs(y + 0.14 + 0.045 * x) < 0.046 and 0.37 < abs(x) < 1.47:
        return 3, 1
    if r > 1:
        return (
            (0, 0.71) if abs(sin(12 * a + 3 * r + sin(11 * r))) < 0.135 else (4, 0.82)
        )
    if r < 0.32 * f.pupil:
        return 4, 1
    if 0.39 < r < 0.67:
        return (2 if cos(33 * (a - f.rotation)) > 0 else 0), 0.89
    return 1, 0.74 + 0.24 * cos(4 * a - 2 * r + f.time)


def collection():
    from .registry import Theme

    def make(key, name, series, desc, color, paint, **kwargs):
        return Theme(
            key, name, ("Anime", series), desc, color, paint, highlight=False, **kwargs
        )

    edge = "Cyberpunk: Edgerunners"
    yield make(
        "kokushibo",
        "Kokushibo",
        "Demon Slayer",
        "Golden rank seal and crimson spokes",
        "ffdf32",
        kokushibo,
        radius=0.415,
        lid="round",
        aperture=0.52,
        effect="flame",
        fine_ink=True,
        inks=("ff8425",),
    )
    yield make(
        "rebecca",
        "Rebecca",
        edge,
        "Lime crescent and plum core",
        "b0ff00",
        rebecca,
        lid="round",
        aperture=0.54,
        radius=0.48,
        inks=("8b389b", "e37585", "36945d"),
        effect="neon",
    )
    yield make(
        "lucy",
        "Lucy",
        edge,
        "Rose glass and a mint crescent",
        "ffb6cf",
        lucy,
        lid="ink",
        inks=("a6ffce", "828dca"),
        effect="scan",
        pupil=0.15,
    )
    yield make(
        "david",
        "David Martinez",
        edge,
        "Pale iris with chromatic echoes",
        "bdffe6",
        david,
        lid="round",
        radius=0.49,
        aperture=0.54,
        inks=("9d5268",),
        effect="echo",
        pupil=0.08,
    )
    yield make(
        "faraday",
        "Faraday",
        edge,
        "One narrow segmented optic",
        "e53251",
        faraday,
        lid="blade",
        radius=0.29,
        aperture=0.245,
        tracking=43,
        rotation=0.57,
        inks=("54283f",),
        shutter=True,
    )
    yield make(
        "adam-smasher",
        "Adam Smasher",
        edge,
        "Twin emitters in a recessed visor",
        "ff321b",
        smasher,
        lid="housing",
        radius=0.50,
        aperture=0.39,
        tracking=52,
        rotation=0.25,
        shutter=True,
        inks=("492639",),
    )
    yield make(
        "six-eyes",
        "Gojo · Six Eyes",
        "Jujutsu Kaisen",
        "Ice fractures and sky reflections",
        "1ca7ff",
        crystal,
        lid="round",
        radius=0.5,
        aperture=0.54,
        inks=("08194b",),
        effect="shimmer",
        pupil=0.205,
    )
    yield make(
        "geass",
        "Lelouch · Geass",
        "Code Geass",
        "Winged crimson sigil",
        "ff2357",
        geass,
        lid="ink",
        inks=("a62578",),
        effect="glow",
    )
    for name, base, lower in (
        ("Ai", "7734cd", "ff65c7"),
        ("Aqua", "1964da", "4ceafa"),
        ("Ruby", "dc1168", "ff879e"),
    ):
        for dark in (False, True) if name != "Ai" else (False,):
            suffix = " Dark" if dark else ""
            yield make(
                name.lower() + ("-dark" if dark else ""),
                name + " Hoshino" + suffix,
                "Oshi no Ko",
                "Six rays and split-tone reflections",
                base,
                hoshino,
                lid="round",
                aperture=0.55,
                radius=0.51,
                inks=(lower,),
                effect="sparkle",
                dark=dark,
                fine_ink=dark,
            )
    yield make(
        "kaneki",
        "Ken Kaneki",
        "Tokyo Ghoul",
        "Kakugan with a ring of teeth",
        "ff1933",
        kaneki,
        lid="blade",
        rotation=0.29,
        effect="veins",
        dark=True,
    )
    yield make(
        "kurama",
        "Kurama",
        "Naruto",
        "Naruto's burning slit pupil",
        "ff3b10",
        kurama,
        lid="blade",
        pupil=0.14,
        effect="flame",
        inks=("ffae1b",),
    )
    yield make(
        "sasuke-rinnegan",
        "Sasuke · Six tomoe",
        "Naruto",
        "Two staggered rings of three",
        "bd99e9",
        six_tomoe,
        lid="round",
        radius=0.51,
        aperture=0.54,
        fine_ink=True,
        pupil=0.117,
        effect="pulse",
    )
    for name, size in (
        ("Itachi", 0.136),
        ("Sasuke", 0.129),
        ("Obito", 0.18),
        ("Madara", 0.19),
        ("Shisui", 0.091),
        ("Izuna", 0.124),
    ):
        for eternal in (False, True) if name in ("Sasuke", "Madara") else (False,):
            group = "Eternal Mangekyo" if eternal else "Mangekyo"
            key = ("eternal-" if eternal else "mangekyou-") + name.lower()
            yield Theme(
                key,
                name,
                ("Anime", "Naruto", group),
                group + " Sharingan",
                "ed192d",
                mangekyou,
                lid="ink",
                aperture=0.53,
                radius=0.49,
                rotation=0.34,
                pupil=size,
                highlight=False,
                fine_ink=True,
            )
