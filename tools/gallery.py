"""Maintainer utility. Requires Pillow and a monospace TTF."""

import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image, ImageDraw, ImageFont

from spying_eye.blocks import QUADS
from spying_eye.config import defaults
from spying_eye.motion import Frame, Motion
from spying_eye.render import THEMES, render

font = ImageFont.truetype(sys.argv[1], 16)
small = ImageFont.truetype(sys.argv[1], 13)


def draw(im, rows, x, y):
    d = ImageDraw.Draw(im)
    for i, row in enumerate(rows):
        col = 0
        bg = None
        color = None
        for c in re.findall(r"\x1b\[[0-9;]*m|.", row):
            if c.startswith("\033"):
                if c in ("\033[49m", "\033[0m"):
                    bg = None
                elif c.startswith("\033[48;2;"):
                    bg = tuple(map(int, c[2:-1].split(";")[2:]))
                elif c.startswith("\033[38;2;"):
                    color = tuple(map(int, c[2:-1].split(";")[2:]))
            else:
                if c in QUADS and c != " ":
                    for q in range(4):
                        ink = color if QUADS.index(c) & (1 << q) else bg
                        if ink:
                            left = x + col * 10 + (q % 2) * 5
                            top = y + i * 20 + (q // 2) * 10
                            d.rectangle((left, top, left + 4, top + 9), fill=ink)
                elif c != " ":
                    d.text((x + col * 10, y + i * 20), c, font=font, fill=color)
                col += 1


def gallery(width, height, cols, file, hd=False):
    entries = [(key, s) for key, s in THEMES.items() if not hd or s.group[0] == "Anime"]
    cell = width * 10 + 36
    step = height * 20 + 61
    im = Image.new(
        "RGB", (cols * cell, math.ceil(len(entries) / cols) * step), "#0b0e17"
    )
    d = ImageDraw.Draw(im)
    for i, (key, s) in enumerate(entries):
        y = i // cols * step
        x = i % cols * cell
        cfg = dict(defaults(), theme=key, hd=hd)
        rows = render(width, height, Frame(), cfg)
        draw(im, rows, x + 18, y + 9)
        d.text((x + 21, y + step - 35), key, font=font, fill="#" + s.color)
        d.line((x + 18, y + step - 6, x + cell - 18, y + step - 6), fill="#232835")
    im.save(file)


if __name__ == "__main__":
    gallery(35, 11, 3, "docs/gallery.png")
    gallery(69, 21, 2, "docs/detail.png")
    gallery(35, 11, 3, "docs/hd.png", True)
    gallery(69, 21, 2, "docs/hd-large.png", True)
    if "--still" in sys.argv:
        sys.exit()
    frames = []
    cfg = dict(defaults(), theme="david", blink=False)
    m = Motion(cfg, seed=12)
    for i in range(90):
        t = 4 + i * 0.08
        m.pointer(0.47 * math.sin(2 * t), 0.15 * math.cos(3 * t), i == 72, t)
        frame = m.sample(t)
        im = Image.new("RGB", (1000, 354), "#0b0e17")
        d = ImageDraw.Draw(im)
        for x, hd in ((15, False), (515, True)):
            cfg["hd"] = hd
            draw(im, render(47, 15, frame, cfg), x, 8)
            d.text(
                (x + 12, 317),
                "DAVID   /   " + ("HD" if hd else "ASCII"),
                font=font,
                fill="#9fb1c7",
            )
        frames.append(im)
    frames[0].save(
        "docs/david.gif", save_all=True, append_images=frames[1:], duration=80, loop=0
    )
    frames = []
    for key in (
        "observer",
        "kokushibo",
        "rebecca",
        "six-eyes",
        "mangekyou-itachi",
        "ai",
    ):
        cfg = dict(defaults(), theme=key, hd=key in ("kokushibo", "six-eyes", "ai"))
        m = Motion(cfg, seed=12)
        for i in range(22):
            t = i * 0.09
            m.pointer(0.7 * math.sin(3.3 * t), 0.36 * math.sin(5 * t), i == 14, t)
            im = Image.new("RGB", (792, 338), "#0b0e17")
            draw(im, render(47, 15, m.sample(t), cfg), 17, 16)
            d = ImageDraw.Draw(im)
            d.text((520, 87), "SPYING EYE   /   2.3", font=font, fill="#ebf6ff")
            d.text(
                (520, 128), THEMES[key].name, font=font, fill="#" + THEMES[key].color
            )
            d.text((520, 185), "Move to look around", font=small, fill="#acb8cc")
            d.text((520, 211), "Click to blink", font=small, fill="#acb8cc")
            frames.append(im)
    frames[0].save(
        "preview.gif", save_all=True, append_images=frames[1:], duration=90, loop=0
    )
