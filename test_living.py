import hashlib
import os
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import eye
from spying_eye.config import default_color, defaults, read, save
from spying_eye.engine import Events, dimensions
from spying_eye.motion import Frame, Motion
from spying_eye.registry import THEMES
from spying_eye.render import render
from spying_eye.sensors import Sensors
from spying_eye.ui import menu


class Rendering(unittest.TestCase):
    def test_signature(self):
        picture = "\n".join(render(35, 11, Frame(), defaults()))
        self.assertEqual(
            hashlib.sha256(picture.encode()).hexdigest(),
            "fa9403811edb92014b1e86f129298a4181f835f3967c62002a1ec8f121b4fdea",
        )

    def test_shapes_and_transparency(self):
        unique = set()
        for key in THEMES:
            c = dict(defaults(), theme=key)
            for w, h in [(17, 5), (35, 11), (69, 21), (94, 30)]:
                a = render(w, h, Frame(), c)
                self.assertEqual(len(a), h)
                self.assertEqual(a, render(w, h, Frame(), c))
                self.assertTrue(
                    all(
                        len(eye.SGR.sub("", r)) == w
                        and r.endswith("\033[0m")
                        and "\033[48" not in r
                        for r in a
                    )
                )
                self.assertNotEqual(a, render(w, h, Frame(x=0.35, y=0.12), c))
                self.assertNotEqual(a, render(w, h, Frame(opening=0), c))
                if w == 35:
                    unique.add(tuple(a))
        self.assertEqual(len(THEMES), len(unique))

    def test_sizing(self):
        for cols, rows in [(13, 4), (47, 11), (80, 24), (190, 41)]:
            left, top, w, h = dimensions(cols, rows, defaults(), None)
            self.assertLess(left + w - 1, cols)
            self.assertLessEqual(top + h - 1, rows)

    def test_budget(self):
        for name in THEMES:
            start = time.process_time()
            for i in range(12):
                render(35, 11, Frame(time=i / 10), dict(defaults(), theme=name))
            self.assertLess((time.process_time() - start) / 12, 0.033, name)

    def test_menu_and_identifiers(self):
        def ids(path):
            for _, act, key in menu(path, defaults()):
                if act == "open":
                    yield from ids(path + (key,))
                if act == "theme":
                    yield key

        self.assertEqual(sorted(ids(())), sorted(THEMES))
        for key in THEMES:
            c = dict(defaults(), theme=key, colors={key: "123456"})
            self.assertEqual(default_color(c), "123456")


class Animation(unittest.TestCase):
    def test_events(self):
        m = Motion(defaults(), seed=1)
        e = Events()
        area = (2, 1, 35, 11)
        e.feed(b"\033[<0;3", area, m, 1)
        e.feed(b"5;6M", area, m, 1)
        self.assertGreater(m.tx, 0.4)
        self.assertLess(m.sample(1.11).opening, 0.01)
        self.assertEqual(m.sample(1.35).opening, 1)
        self.assertLess(m.sample(1.36).pupil, 1)

    def test_timing(self):
        def at(fps):
            m = Motion(dict(defaults(), theme="cybernetic"), seed=2)
            m.pointer(0.9, 0.2, True, 0)
            for i in range(1, fps + 1):
                f = m.sample(i / fps)
            return f

        self.assertEqual(at(10), at(60))

    def test_double(self):
        m = Motion(defaults(), seed=1)
        m.double = True
        m.blink = 0
        self.assertEqual(m.sample(0.1).opening, 0)
        self.assertEqual(m.sample(0.36).opening, 1)
        self.assertEqual(m.sample(0.54).opening, 0)

    def test_reduced(self):
        for key in THEMES:
            m = Motion(dict(defaults(), theme=key, reduced=True))
            self.assertEqual(m.sample(0), m.sample(121))
            m.pointer(1, 1, True, 122)
            self.assertEqual(m.sample(122 + 0.35 * m.spec.blink).opening, 0)

    def test_sleep(self):
        m = Motion(dict(defaults(), sleep=5))
        self.assertEqual(m.sample(15).opening, 0)
        m.pointer(0.1, 0.1, False, 16)
        self.assertGreater(m.sample(16.5).opening, 0.98)


class Settings(unittest.TestCase):
    def test_migration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            legacy = root / "color.json"
            legacy.write_text('{"color":"96f2a1"}')
            c, issues = read(root)
            self.assertFalse(issues)
            self.assertEqual(default_color(c), "96f2a1")
            c["theme"] = "void"
            save(c, root)
            self.assertEqual(read(root)[0], c)
            self.assertEqual(legacy.read_text(), '{"color":"96f2a1"}')

    def test_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            file = root / "settings.json"
            file.write_text('{"fps":-1,"theme":"missing","other":42}')
            c, issues = read(root)
            self.assertEqual(len(issues), 2)
            self.assertEqual(c["fps"], 30)
            self.assertEqual(c["other"], 42)
            file.write_text("{broken")
            save(c, root)
            self.assertEqual(next(root.glob("*.bak")).read_text(), "{broken")

    def test_sensors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sampler = Sensors(root, root)
            self.assertEqual(sampler.sample(0), 0)
            (root / "meminfo").write_text("MemAvailable: 2 kB\nMemTotal: 100 kB")
            self.assertEqual(sampler.sample(1), 0)
            self.assertEqual(sampler.sample(6), 1)
            (root / "BAT0").mkdir()
            (root / "BAT0/status").write_text("Discharging")
            (root / "BAT0/capacity").write_text("8")
            self.assertEqual(sampler.sample(12), -1)

    def test_doctor_and_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(
                os.environ, XDG_CONFIG_HOME=tmp, APPDATA=tmp, HOME=tmp, PYTHONUTF8="1"
            )

            def call(*args):
                return subprocess.check_output(
                    [sys.executable, "eye.py", *args], env=env, encoding="utf8"
                )

            call("doctor")
            self.assertFalse((Path(tmp) / "spying-eye").exists())
            call("theme", "void")
            self.assertEqual(read(Path(tmp) / "spying-eye")[0]["theme"], "void")
            call("reset")
            self.assertEqual(read(Path(tmp) / "spying-eye")[0], defaults())

    def test_cleanup(self):
        from spying_eye import engine

        @contextmanager
        def simulated():
            def read(_):
                raise KeyboardInterrupt

            yield read

        out = []
        with (
            patch.object(engine, "terminal", simulated),
            patch.object(engine, "send", out.append),
            patch.object(
                os, "get_terminal_size", return_value=os.terminal_size((88, 30))
            ),self.assertRaises(KeyboardInterrupt)
        ):
            engine.live([], defaults())
        self.assertIn("\033[?25h", out[-1])
        self.assertIn("\033[?1049l", out[-1])
