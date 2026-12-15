import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import eye


class Tests(unittest.TestCase):
    def test_colors(self):
        for i, (name, code) in enumerate(eye.PRESETS.items(), 1):
            self.assertEqual(eye.parse_color(str(i)), code)
            self.assertEqual(eye.parse_color(name), code)
            self.assertEqual(len(eye.palette(code)), 9)
        self.assertEqual(eye.parse_color("#aBc123"), "abc123")
        for invalid in ("0", "abc", "ffffff00", "abcdef;", "ff00zz"):
            with self.assertRaises(ValueError):
                eye.parse_color(invalid)

    def test_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with (
                patch.object(eye, "ROOT", root),
                patch.object(eye, "SETTINGS", root / "color.json"),
            ):
                self.assertIsNone(eye.saved())
                eye.remember("123abc")
                self.assertEqual(eye.saved(), "123abc")
                eye.SETTINGS.write_text("broken")
                self.assertIsNone(eye.saved())

    def test_motion(self):
        for width, height in [(17, 5), (35, 11), (69, 18)]:

            def draw(x, opening, width=width, height=height):
                rows = list(
                    eye.eye(width, height, x, 0, opening, eye.palette("ff2244"))
                )
                self.assertEqual(len(rows), height)
                self.assertTrue(all(len(eye.SGR.sub("", row)) == width for row in rows))
                return rows

            self.assertNotEqual(draw(-0.5, 1), draw(0.5, 1))
            self.assertNotEqual(draw(0, 1), draw(0, 0))

    def test_ansi(self):
        self.assertEqual(eye.SGR.sub("", eye.fit(eye.ESC + "1mabc界", 4)), "abc…")
