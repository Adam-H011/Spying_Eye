"""Capture real installer and update command output using a temporary profile."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from gallery import Image, ImageDraw, font

with tempfile.TemporaryDirectory() as tmp:
    env = dict(os.environ, HOME=tmp, SHELL="/bin/bash", XDG_CONFIG_HOME=tmp)
    bundle = [sys.executable, "dist/spying-eye.pyz"]
    frames = []
    lines = []
    for label, cmd in [
        (
            "python3 spying-eye.pyz install --non-interactive",
            [*bundle, "install", "--non-interactive"],
        ),
        ("spying-eye --version", ["--version"]),
        (
            "spying-eye theme kokushibo --layout six --hd",
            ["theme", "kokushibo", "--layout", "six", "--hd"],
        ),
        ("spying-eye update --check", ["update", "--check"]),
        ("spying-eye uninstall", ["uninstall"]),
    ]:
        if cmd[0] != sys.executable:
            cmd = [
                sys.executable,
                str(next((Path(tmp) / "spying-eye/bin").glob("*.pyz"))),
                *cmd,
            ]
        out = (
            subprocess.check_output(cmd, env=env, text=True, timeout=25)
            .strip()
            .replace(tmp, "~")
        )
        for line, color in [("$ " + label, "#90f1d8"), (out, "#e9e7dd")]:
            lines.append((line, color))
            im = Image.new("RGB", (900, 362), "#0b0e17")
            d = ImageDraw.Draw(im)
            for i, (text, ink) in enumerate(lines):
                d.text((22, 20 + i * 32), text, font=font, fill=ink)
            frames.append(im)
    frames[0].save(
        "docs/install.gif",
        save_all=True,
        append_images=frames[1:],
        duration=[950, 1200] * 4 + [900, 2600],
        loop=0,
    )
