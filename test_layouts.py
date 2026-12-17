import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from spying_eye.analysis import Levels
from spying_eye.config import clean, defaults, read
from spying_eye.engine import live
from spying_eye.layouts import Scene, child, slots
from spying_eye.motion import Frame
from spying_eye.render import render
from spying_eye.terminal import SGR
from spying_eye.ui import menu


class Layouts(unittest.TestCase):
    def test_responsive(self):
        c = dict(defaults(), layout="six", theme="kokushibo")
        for w, h, count in [(73, 28, 6), (50, 11, 2), (26, 8, 1), (73, 28, 6)]:
            boxes = slots(c, w, h)
            self.assertEqual(len(boxes), count)
            for hd in (True, False):
                rows = render(w, h, Frame(), dict(c, hd=hd))
                self.assertEqual(len(rows), h)
                self.assertTrue(all(len(SGR.sub("", r)) == w for r in rows))
            for a, b in zip(boxes[::2], boxes[1::2]):
                self.assertLess(a.x + a.w, b.x)
        self.assertEqual(c["layout"], "six")
        self.assertEqual(boxes, slots(dict(c, layout="character"), 73, 28))
        self.assertEqual(
            len(slots(dict(c, layout="character", character="pair"), 73, 28)), 2
        )

    def test_asymmetric(self):
        c = dict(
            defaults(),
            layout="asymmetric",
            left="sharingan",
            right="rinnegan",
            spacing=7,
            left_color="123456",
            right_color="654321",
        )
        a, b = slots(c, 77, 11)
        self.assertEqual(b.x - a.x - a.w, 7)
        self.assertEqual(child(c, a)["colors"], {"sharingan": "123456"})
        self.assertEqual(child(c, b)["colors"], {"rinnegan": "654321"})
        self.assertFalse(c["colors"])
        s = Scene(c, 77, 11, 0)
        s.pointer(0, 0, True, 1)
        left, right = s.sample(1.11, Levels())
        self.assertGreater(left.x, 0)
        self.assertLess(right.x, 0)
        self.assertEqual(left.opening, right.opening)

    def test_stagger(self):
        c = dict(
            defaults(),
            layout="six",
            theme="kokushibo",
            sync_blink=False,
            sync_pulse=False,
        )
        scene = Scene(c, 73, 28, 0)
        scene.pointer(0, 0, True, 0.5)
        scene.sample(0.5, Levels())
        frames = scene.sample(0.61, Levels(1, 1, 1, 1, 1))
        self.assertGreater(frames[-1].opening, frames[0].opening)
        self.assertGreater(frames[0].light, frames[-1].light)
        self.assertEqual(len(frames), 6)

    def test_single_capture(self):
        c = dict(defaults(), layout="character", theme="kokushibo")
        with (
            patch("spying_eye.engine.Playback") as audio,
            patch("spying_eye.engine.terminal") as term,
            patch("spying_eye.engine.send"),
            patch("os.get_terminal_size", return_value=os.terminal_size((130, 40))),
        ):
            term.return_value.__enter__.return_value.return_value = b"q"
            audio.return_value.__enter__.return_value.sample.return_value = Levels(
                0.6, 0.7
            )
            live([], c)
            audio.assert_called_once()
            audio.return_value.__enter__.return_value.sample.assert_called_once()

    def test_menu_and_migration(self):
        self.assertEqual(clean({"version": 2}, [])["layout"], "single")
        entries = menu(("Anime", "Demon Slayer"), defaults())
        self.assertEqual(
            [k for _, action, k in entries if action == "theme"],
            ["kokushibo", "doma", "akaza", "hantengu", "gyutaro", "daki"],
        )
        for k in ("spacing", "left", "right"):
            self.assertNotIn(k, [row[2] for row in menu(("Eye Layout",), defaults())])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:

            def cli(*args):
                subprocess.run(
                    [sys.executable, "eye.py", *args],
                    env=dict(os.environ, XDG_CONFIG_HOME=tmp, APPDATA=tmp),
                    check=True,
                    capture_output=True,
                )

            def config():
                return read(Path(tmp) / "spying-eye")[0]

            cli("theme", "kokushibo", "--layout", "six")
            self.assertEqual(config()["layout"], "six")
            cli(
                "layout",
                "asymmetric",
                "--left",
                "doma",
                "--right",
                "daki",
                "--right-color",
                "123456",
            )
            self.assertEqual(config()["right_color"], "123456")
            cli("layout", "single")
            self.assertEqual(config()["left"], "doma")
