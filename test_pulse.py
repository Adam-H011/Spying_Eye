import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from spying_eye.analysis import Analyzer, Levels
from spying_eye.config import defaults, read, save
from spying_eye.motion import Frame
from spying_eye.playback import Playback, devices, monitors, select_output
from spying_eye.reactive import Reaction
from spying_eye.registry import THEMES
from spying_eye.render import render


def tone(hz, volume=8500):
    return [int(volume * math.sin(2 * math.pi * hz * i / 16000)) for i in range(320)]


class Pulse(unittest.TestCase):
    def test_bands(self):
        for band, freq in enumerate((90, 850, 5500)):
            analyzer = Analyzer()
            for i in range(15):
                result = analyzer.feed(tone(freq), i * 0.02)
            self.assertEqual(max(result[1:4]), result[band + 1])
            self.assertTrue(0 < result.volume <= 1)

    def test_tempo(self):
        analyzer = Analyzer()
        for i in range(151):
            result = analyzer.feed(tone(100) if i % 25 < 5 else [0] * 320, i * 0.02)
        self.assertEqual(result.bpm, 120)
        self.assertGreater(result.beat, 0)
        decay = analyzer.feed([0] * 320, 3.02)
        self.assertTrue(0 < decay.volume < result.volume)
        for i in range(100):
            result = analyzer.feed([80] * 320, 3.04 + i * 0.02)
        self.assertEqual(result, Levels())

    def test_normalize(self):
        auto = Analyzer()
        fixed = Analyzer(auto=False)
        for i in range(500):
            for a in (auto, fixed):
                a.feed(tone(150, 1000), i * 0.02)
        self.assertGreater(auto.levels.volume, fixed.levels.volume)

    def test_source_guard(self):
        sources = [
            {"name": "mic.monitor", "properties": {"device.class": "sound"}},
            {"name": "out.monitor", "properties": {"device.class": "monitor"}},
        ]
        self.assertEqual(monitors(sources), ["out.monitor"])
        with patch(
            "spying_eye.playback.devices",
            side_effect=[(["a"], "a"), (["b"], "b"), (["b"], "b")],
        ):
            self.assertEqual(select_output(defaults()), "a")
            self.assertEqual(select_output(defaults()), "b")
            with self.assertRaises(OSError):
                select_output(dict(defaults(), source="mic"))

    def test_optout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "settings.json").write_text(
                '{"version":2,"theme":"void","colors":{"void":"aabbcc"}}'
            )
            cfg, _ = read(root)
            self.assertTrue(cfg["pulse"])
            cfg["pulse"] = False
            save(cfg, root)
            self.assertEqual(read(root)[0], cfg)
            with Playback(cfg) as player:
                self.assertIsNone(player.worker)

    def test_missing(self):
        with patch(
            "spying_eye.playback.devices", side_effect=OSError("missing")
        ) as probe:
            with Playback(defaults()) as player:
                player.worker.join(0.05)
                self.assertTrue(probe.called)
                self.assertEqual(player.sample(2), Levels())
            self.assertFalse(player.worker.is_alive())

    def test_reaction(self):
        signal = Levels(0.9, 0.95, 0.6, 0.8, 0.8, 120)
        for key in THEMES:
            c = dict(defaults(), theme=key)
            reaction = Reaction()
            f = Frame(x=0.15, y=-0.05, time=1)
            self.assertEqual(reaction.apply(f, c, Levels(), 0), f)
            active = reaction.apply(f, c, signal, 0.1)
            self.assertEqual((active.x, active.y), (f.x, f.y))
            self.assertEqual(
                reaction.apply(Frame(opening=0), c, signal, 0.15).opening, 0
            )
            for w, h in ((35, 11), (69, 21)):
                self.assertNotEqual(render(w, h, f, c), render(w, h, active, c), key)
            for options in (
                {"reduced": True},
                {"pulse": False},
                {"pulse_themes": {key: False}},
            ):
                config = dict(c, **options)
                self.assertEqual(reaction.apply(f, config, signal, 0.2), f)
                with Playback(config) as player:
                    self.assertIsNone(player.worker)

    @unittest.skipUnless(__import__("sys").platform.startswith("linux"), "Linux")
    def test_backend(self):
        with patch("shutil.which", return_value=None), self.assertRaises(OSError):
            devices()
        with (
            patch("shutil.which", return_value="ok"),
            patch(
                "spying_eye.playback.pactl",
                side_effect=[
                    '[{"name":"sink.monitor","properties":{"device.class":"monitor"}}]',
                    "sink",
                ],
            ),
        ):
            self.assertEqual(select_output(defaults()), "sink.monitor")


class StarGeometry(unittest.TestCase):
    def test_six_rays_and_gaps(self):
        spec = THEMES["dark-star"]
        for i in range(12):
            a = math.pi / 2 + i * math.pi / 6
            ink, _ = spec.painter(
                0.56, a, 0.56 * math.cos(a), 0.56 * math.sin(a), 0.5, Frame(), spec
            )
            self.assertEqual(ink == 4, i % 2 == 0)
