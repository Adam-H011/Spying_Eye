"""Generate a synthetic soundtrack and render the same PCM through Pulse Mode."""

import math
import subprocess
import tempfile
from array import array
from pathlib import Path

from gallery import Image, ImageDraw, Motion, defaults, draw, font, render, small

from spying_eye.analysis import Analyzer
from spying_eye.layouts import Scene
from spying_eye.reactive import Reaction


def sound(t):
    if t < 1 or t >= 11:
        return 0
    u = t % 0.5
    note = (220, 277.18, 329.63, 415.3, 370, 329.63, 277.18, 246.94)[int(t * 2) % 8]
    return int(
        9500 * math.sin(2 * math.pi * (86 * u - 27 * u * u)) * math.exp(-13 * u)
        + 3200 * math.sin(2 * math.pi * note * u) * math.exp(-8 * u)
        + 1200 * math.sin(2 * math.pi * 4900 * u) * math.exp(-70 * (u % 0.25))
    )


with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    analyzer = Analyzer()
    track = array("h")
    for i in range(600):
        t = i / 50
        if i % 100 == 0:
            name = ("kokushibo", "rebecca", "david", "six-eyes", "sharingan", "lucy")[
                i // 100
            ]
            cfg = dict(defaults(), theme=name, hd=True)
            scene = None
            if name == "kokushibo":
                cfg["layout"] = "six"
                scene = Scene(cfg, 69, 21, t)
            reaction = Reaction()
            motion = Motion(cfg, t - 5.8 if name == "david" else t, seed=21)
        block = array("h", (sound(j / 16000) for j in range(i * 320, i * 320 + 320)))
        track.extend(block)
        audio = analyzer.feed(block, t)
        motion.pointer(0.45 * math.sin(t * 2), 0.25 * math.cos(t * 2), i % 100 == 76, t)
        f = reaction.apply(motion.sample(t), cfg, audio, t)
        if scene:
            scene.pointer(
                0.35 * math.sin(t * 2), 0.16 * math.cos(t * 2), i % 100 == 76, t
            )
            f = scene.sample(t, audio)
        if i % 2:
            continue
        im = Image.new("RGB", (960, 500), "#0b0e17")
        d = ImageDraw.Draw(im)
        draw(im, render(69, 21, f, cfg), 20, 40)
        d.text((30, 18), "SPYING EYE   /   PULSE MODE", font=font, fill="#9fb1c7")
        d.text((730, 118), name.upper(), font=font, fill="#f0f5ff")
        for j, (label, amp) in enumerate(
            zip(("BASS", "MID", "HIGH", "BEAT"), audio[1:5])
        ):
            y = 184 + j * 46
            d.text((730, y), label, font=small, fill="#bcc4d7")
            d.rectangle((730, y + 22, 906, y + 25), fill="#222b3d")
            d.rectangle((730, y + 22, 730 + 175 * amp, y + 25), fill="#5ee4eb")
        d.text(
            (30, 458),
            "SYNTHETIC PLAYBACK     /     120 BPM",
            font=small,
            fill="#90a4bd",
        )
        im.save(root / f"{i // 2:03}.png")
    (root / "beat.raw").write_bytes(track.tobytes())
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-framerate",
            "25",
            "-i",
            str(root / "%03d.png"),
            "-f",
            "s16le",
            "-ar",
            "16000",
            "-ac",
            "1",
            "-i",
            str(root / "beat.raw"),
            "-c:v",
            "libvpx-vp9",
            "-crf",
            "21",
            "-b:v",
            "0",
            "-speed",
            "5",
            "-threads",
            "4",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "libopus",
            "docs/pulse.webm",
        ],
        check=True,
    )
