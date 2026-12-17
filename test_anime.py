"""Geometric regression checks for the uploaded-reference adaptations."""

import math
import unittest

from spying_eye.anime import collection
from spying_eye.blocks import QUADS
from spying_eye.config import defaults
from spying_eye.motion import Frame, Motion
from spying_eye.registry import THEMES
from spying_eye.render import render
from spying_eye.terminal import RESET, SGR
from spying_eye.ui import menu


def pigment(key, radius, angle, rotation=0):
    spec = THEMES[key]
    return spec.painter(
        radius,
        angle,
        radius * math.cos(angle),
        radius * math.sin(angle),
        0.5,
        Frame(rotation=rotation),
        spec,
    )[0]


class Anime(unittest.TestCase):
    def test_registry_and_menu(self):
        entries = list(collection())
        self.assertEqual(len(entries), 29)
        self.assertTrue(all(t.key in THEMES for t in entries))
        keys = [
            key
            for _, action, key in menu(("Anime", "Cyberpunk: Edgerunners"), defaults())
            if action == "theme"
        ]
        self.assertEqual(keys, ["rebecca", "lucy", "david", "faraday", "adam-smasher"])

    def test_mangekyou(self):
        masks = set()
        for spec in collection():
            if not spec.key.startswith(("mangekyou-", "eternal-")):
                continue
            mask = []
            for j in range(1, 20):
                for i in range(72):
                    a = 0.013 + i * math.tau / 72
                    p = pigment(spec.key, j / 20, a)
                    self.assertEqual(p, pigment(spec.key, j / 20, a + 0.4, 0.4))
                    mask.append(p)
            masks.add(tuple(mask))
        self.assertEqual(len(masks), 8)

    def test_six_tomoe(self):
        for r, phase in ((0.41, math.pi / 2), (0.82, -math.pi / 2)):
            self.assertEqual(pigment("sasuke-rinnegan", r, phase), 4)
            ring = [
                pigment("sasuke-rinnegan", r, i * math.tau / 360) == 4
                for i in range(360)
            ]
            self.assertEqual(sum(x and not ring[i - 1] for i, x in enumerate(ring)), 3)

    def test_star_polarity(self):
        for key in ("ai", "ruby", "aqua", "ruby-dark", "aqua-dark"):
            ray = 4 if key.endswith("-dark") else 3
            for i in range(6):
                a = math.pi / 2 + i * math.pi / 3
                self.assertEqual(pigment(key, 0.45, a), ray)
                self.assertNotEqual(pigment(key, 0.45, a + math.pi / 6), ray)

    def test_rebecca(self):
        self.assertEqual(
            [pigment("rebecca", r, math.pi / 2) for r in (0, 0.8, 1.2)], [8, 1, 6]
        )

    def test_david_timing(self):
        cfg = dict(defaults(), theme="david", blink=False, idle=False, glances=False)
        m = Motion(cfg, seed=1)
        for t, expected in (
            (0, 0),
            (5, 0),
            (6, 0),
            (6.26, 0.5),
            (7, 1),
            (8.36, 0.5),
            (8.8, 0),
            (15, 0),
            (23, 1),
        ):
            self.assertEqual(m.sample(t).episode, expected)
        for override in (
            {"reduced": True},
            {"effects": False},
            {"theme_effects": {"david": False}},
            {"theme": "lucy"},
        ):
            self.assertEqual(Motion(dict(cfg, **override)).sample(7).episode, 0)
        self.assertEqual(Motion(dict(cfg, speed=2)).sample(3.5).episode, 1)

    def test_david_blink_and_recovery(self):
        cfg = dict(
            defaults(),
            theme="david",
            blink=False,
            idle=False,
            glances=False,
            dilation=False,
            reflection=False,
        )
        m = Motion(cfg)
        normal = m.sample(0)
        active = m.sample(7)
        m.pointer(1, 0, True, 7)
        closed = m.sample(7.11)
        self.assertEqual(closed.opening, 0)
        self.assertGreater(closed.x, 0)
        m.pointer(0, 0, False, 7.5)
        recovered = m.sample(10)
        for hd in (False, True):
            cfg["hd"] = hd

            def picture(frame):
                return render(35, 11, frame, cfg)

            self.assertEqual(picture(normal), picture(recovered))
            self.assertNotEqual(picture(normal), picture(active))
            self.assertLess(
                sum(len(SGR.sub("", row).strip()) for row in picture(closed)), 75
            )
        paint = THEMES["david"].painter
        for f, expected in ((normal, [4, 4, 1, 3]), (active, [4, 3, 3, 3])):
            self.assertEqual(
                [
                    paint(r, 0, r, 0, 0.5, f, THEMES["david"])[0]
                    for r in (0, 0.2, 0.65, 1.1)
                ],
                expected,
            )

    def test_hd_layout(self):
        for key, s in THEMES.items():
            cfg = dict(defaults(), theme=key, hd=True)
            for w, h in ((17, 5), (35, 11), (69, 21)):
                rows = render(w, h, Frame(), cfg)
                self.assertEqual(len(rows), h)
                for row in rows:
                    self.assertEqual(len(SGR.sub("", row)), w)
                    self.assertTrue(row.endswith(RESET))
                if s.group[0] == "Anime":
                    self.assertTrue(any(c in QUADS[1:] for c in "".join(rows)))
                    self.assertTrue(SGR.sub("", rows[0]).startswith(" "))
                    self.assertNotEqual(rows, render(w, h, Frame(x=0.3), cfg))
                else:
                    self.assertEqual(rows, render(w, h, Frame(), dict(cfg, hd=False)))
