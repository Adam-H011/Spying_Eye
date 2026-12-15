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


class Installation(unittest.TestCase):
    def test_install_update_remove(self):
        for shell in ["bash", "fish", "zsh", "powershell"]:
            with self.subTest(shell=shell), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp) / "test user's directory"
                path = Path(tmp) / "profile"
                original = b"#!/bin/bash\r\n# local settings\r\nfastfetch\r\n"
                if shell != "fish":
                    path.write_bytes(original)
                with (
                    patch.object(eye, "ROOT", root),
                    patch.object(eye, "profile", return_value=(shell, path)),
                ):
                    eye.setup()
                    eye.setup()
                    self.assertEqual(path.read_text().count(eye.BEGIN), 1)
                    self.assertIn("--run", path.read_text())
                    if shell != "fish":
                        self.assertLess(
                            path.read_text().index(eye.BEGIN),
                            path.read_text().index("# local settings"),
                        )
                        with path.open("ab") as f:
                            f.write(b"# added later\n")
                    eye.setup(remove=True)
                    if shell == "fish":
                        self.assertFalse(path.exists())
                    else:
                        self.assertEqual(
                            path.read_bytes(), original + b"# added later\n"
                        )

    def test_layout(self):
        self.assertEqual(
            eye.logo_layout(["", "  " + eye.LOGO_MARK + " my modules"]), (2, 3, 1)
        )
