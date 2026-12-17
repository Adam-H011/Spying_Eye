"""Geometric regression checks for the uploaded-reference adaptations."""

import math
import unittest

from spying_eye.anime import collection
from spying_eye.config import defaults
from spying_eye.motion import Frame
from spying_eye.registry import THEMES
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
        self.assertEqual(len(entries), 24)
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
        for r in (0.388, 0.776):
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
