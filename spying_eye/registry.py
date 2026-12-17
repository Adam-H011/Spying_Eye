"""Theme data and the public registration API. Keys are persistent CLI IDs."""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    key: str
    name: str
    group: tuple
    description: str
    color: str
    painter: Callable
    lid: str = "almond"
    radius: float = 0.45
    aperture: float = 0.5
    density: str = " .:-=+*x%#@"
    rotation: float = 0
    tracking: float = 26
    blink: float = 0.32
    pupil: float = 0.32
    drift: float = 1
    effect: str = ""
    shutter: bool = False
    marks: int = 0
    highlight: bool = True
    dark: bool = False
    finish: Callable = None
    fine_ink: bool = False
    inks: tuple = ()

    @property
    def capabilities(self):
        return tuple(
            k
            for k, v in (
                ("tracking", self.tracking),
                ("blink", self.blink),
                ("rotation", self.rotation),
                ("dilation", self.pupil),
                ("idle", self.drift),
                ("shutter", self.shutter),
                ("effect", self.effect),
            )
            if v
        )


THEMES = {}


def register(theme):
    if theme.key in THEMES:
        raise ValueError(theme.key)
    THEMES[theme.key] = theme


def populate():
    from dataclasses import replace

    from . import patterns as p
    from .anime import collection

    classic = ("Classic",)
    sci = ("Sci-Fi",)
    ninja = ("Anime", "Naruto")
    for item in [
        Theme(
            "observer",
            "Observer",
            classic,
            "Original ice-blue ASCII shading",
            "43dbff",
            p.original,
        ),
        Theme(
            "predator",
            "Predator",
            classic,
            "Amber fibres and a narrow slit",
            "ffac22",
            p.scales,
            "blade",
            0.43,
            0.42,
            tracking=33,
            pupil=0.18,
            effect="fibres",
        ),
        Theme(
            "void",
            "Void",
            classic,
            "A violet accretion ring",
            "a279ff",
            p.gravity,
            "deep",
            0.48,
            0.51,
            rotation=0.17,
            pupil=0.61,
            effect="warp",
        ),
        Theme(
            "phantom",
            "Phantom",
            classic,
            "Soft opal haze and a fading iris",
            "a9f9ee",
            p.mist,
            "droop",
            0.39,
            0.45,
            "  ..':;+*o",
            tracking=13,
            blink=0.47,
            pupil=0.23,
            effect="haze",
        ),
        Theme(
            "cybernetic",
            "Cybernetic",
            sci,
            "Segmented aperture and scanning reticle",
            "2aeaff",
            p.machine,
            "housing",
            0.5,
            0.54,
            " .:|iI+X%#@",
            rotation=-0.36,
            tracking=48,
            blink=0.22,
            drift=0.25,
            effect="scan",
            shutter=True,
        ),
        Theme(
            "glitch",
            "Glitch",
            sci,
            "Brief chromatic tracking errors",
            "ff4184",
            p.digital,
            "blade",
            0.43,
            0.45,
            " .:10=+%$#@",
            effect="offset",
        ),
        Theme(
            "retro",
            "Retro",
            sci,
            "Phosphor green scanlines",
            "5df680",
            p.phosphor,
            "round",
            0.41,
            0.5,
            " .:-=+01#@",
            effect="scanlines",
        ),
        *[
            Theme(
                key,
                f"{n} tomoe",
                ninja + ("Sharingan",),
                "Red iris with rotating comma marks",
                "e62837",
                p.tomoe,
                "ink",
                0.47,
                0.51,
                rotation=0.32,
                pupil=0.215,
                marks=n,
            )
            for n, key in enumerate(("sharingan-1", "sharingan-2", "sharingan"), 1)
        ],
        Theme(
            "rinnegan",
            "Rinnegan",
            ninja,
            "Concentric ripples in lavender",
            "bfaae9",
            p.rings,
            "ink",
            0.49,
            0.52,
            pupil=0.14,
            effect="pulse",
            highlight=False,
        ),
        Theme(
            "byakugan",
            "Byakugan",
            ninja,
            "Pale pupil-less iris and veins",
            "d7d2f6",
            p.pearl,
            "round",
            0.49,
            0.5,
            pupil=0,
            effect="veins",
        ),
        Theme(
            "kakugan",
            "Kakugan",
            ("Anime", "Tokyo Ghoul"),
            "Crimson filaments in a dark sclera",
            "f52d43",
            p.veins,
            "blade",
            0.42,
            0.44,
            dark=True,
            effect="veins",
        ),
        Theme(
            "dark-star",
            "Dark Star",
            ("Anime", "Star Eyes"),
            "Six dark rays with a violet corona",
            "b28aff",
            p.dark_star,
            "round",
            0.50,
            0.54,
            pupil=0.265,
            fine_ink=True,
            highlight=False,
            effect="sparkle",
        ),
        *collection(),
    ]:
        register(replace(item, finish=p.finish))


populate()
