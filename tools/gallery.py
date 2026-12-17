"""Maintainer utility. Requires Pillow and a monospace TTF."""

import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image, ImageDraw, ImageFont

from spying_eye.config import defaults
from spying_eye.motion import Frame, Motion
from spying_eye.render import THEMES, render

font = ImageFont.truetype(sys.argv[1], 16)
small = ImageFont.truetype(sys.argv[1], 13)


def draw(im, rows, x, y):
    d = ImageDraw.Draw(im)
    for i, row in enumerate(rows):
        col = 0
        for c in re.findall(r"\x1b\[[0-9;]*m|.", row):
            if c.startswith("\033"):
                if c.startswith("\033[38;2;"):
                    color = tuple(map(int, c[2:-1].split(";")[2:]))
            else:
                if c != " ":
                    d.text((x + col * 10, y + i * 20), c, font=font, fill=color)
                col += 1


def gallery(width, height, cols, file):
    cell = width * 10 + 36
    step = height * 20 + 61
    im = Image.new(
        "RGB", (cols * cell, math.ceil(len(THEMES) / cols) * step), "#0b0e17"
    )
    d = ImageDraw.Draw(im)
    for i, (key, s) in enumerate(THEMES.items()):
        y = i // cols * step
        x = i % cols * cell
        cfg = dict(defaults(), theme=key)
        rows = render(width, height, Frame(), cfg)
        draw(im, rows, x + 18, y + 9)
        d.text((x + 21, y + step - 35), key, font=font, fill="#" + s.color)
        d.line((x + 18, y + step - 6, x + cell - 18, y + step - 6), fill="#232835")
    im.save(file)


if __name__ == "__main__":
    gallery(35, 11, 3, "docs/gallery.png")
    gallery(69, 21, 2, "docs/detail.png")
    if "--still" in sys.argv:
        sys.exit()
    frames = []
    for key in (
        "observer",
        "kokushibo",
        "rebecca",
        "six-eyes",
        "mangekyou-itachi",
        "ai",
    ):
        cfg = dict(defaults(), theme=key)
        m = Motion(cfg, seed=12)
        for i in range(22):
            t = i * 0.09
            m.pointer(0.7 * math.sin(3.3 * t), 0.36 * math.sin(5 * t), i == 14, t)
            im = Image.new("RGB", (792, 338), "#0b0e17")
            draw(im, render(47, 15, m.sample(t), cfg), 17, 16)
            d = ImageDraw.Draw(im)
            d.text((520, 87), "SPYING EYE   /   2.2", font=font, fill="#ebf6ff")
            d.text(
                (520, 128), THEMES[key].name, font=font, fill="#" + THEMES[key].color
            )
            d.text((520, 185), "Move to look around", font=small, fill="#acb8cc")
            d.text((520, 211), "Click to blink", font=small, fill="#acb8cc")
            frames.append(im)
    frames[0].save(
        "preview.gif", save_all=True, append_images=frames[1:], duration=90, loop=0
    )
