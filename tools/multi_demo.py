"""Render the same scene and frame data as a live preview."""

from math import cos, exp, sin

from gallery import Image, ImageDraw, defaults, draw, font, render

from spying_eye.analysis import Levels
from spying_eye.layouts import Scene
from spying_eye.registry import THEMES


def picture(key, layout="dual", hd=True, w=89, h=14):
    cfg = dict(
        defaults(), theme=key, layout=layout, hd=hd, left="sharingan", right="rinnegan"
    )
    scene = Scene(cfg, w, h, 0)
    im = Image.new("RGB", (w * 10 + 40, h * 20 + 68), "#090d17")
    draw(im, render(w, h, scene.sample(0, Levels()), cfg), 20, 44)
    ImageDraw.Draw(im).text(
        (23, 12),
        THEMES[key].name + "   /   " + layout.upper(),
        font=font,
        fill="#e9d694",
    )
    return im


names = ["kokushibo", "doma", "akaza", "hantengu", "gyutaro", "daki"]
stills = [picture("kokushibo", "six", True, 117, 44)] + [
    picture(k, w=117, h=18) for k in names[1:]
]
page = Image.new("RGB", (1210, sum(im.height for im in stills)))
y = 0
for im in stills:
    page.paste(im, (0, y))
    y += im.height
page.save("docs/upper-moons.png")
frames = []
for key, layout, hd, label in [
    ("observer", "single", False, "Observer  /  Single"),
    ("observer", "dual", False, "Observer  /  Dual"),
    ("sharingan", "asymmetric", True, "Sharingan  +  Rinnegan"),
    ("kokushibo", "six", True, "Kokushibo  /  Six"),
    ("kokushibo", "six", True, "Kokushibo  /  Pulse  ·  120 BPM"),
    *((k, "dual", True, THEMES[k].name) for k in names[1:]),
]:
    w, h = (43, 13) if layout == "single" else (83, 32 if layout == "six" else 13)
    cfg = dict(
        defaults(),
        theme=key,
        layout=layout,
        hd=hd,
        left="sharingan",
        right="rinnegan",
        blink=False,
    )
    scene = Scene(cfg, w, h, 0)
    for i in range(25):
        t = i * 0.08
        beat = exp(-8 * (t % 0.5)) if "Pulse" in label else 0
        scene.pointer(0.88 * sin(t * 3.14), 0.23 * cos(t * 3.14), i == 17, t)
        f = scene.sample(t, Levels(beat, beat, 0.45 * beat, 0.35 * beat, beat))
        im = Image.new("RGB", (870, 702), "#090d17")
        d = ImageDraw.Draw(im)
        d.text((24, 14), label, font=font, fill="#e9d694")
        draw(
            im,
            render(w, h, f[0] if layout == "single" else f, cfg),
            435 - w * 5,
            374 - h * 10,
        )
        frames.append(im.resize((696, 562)))
frames[0].save(
    "docs/layouts.gif", save_all=True, append_images=frames[1:], duration=80, loop=0
)
