"""Offline, disposable releases with a throwaway signing key."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from spying_eye import VERSION, trust, update
from spying_eye.bundle import portable
from tools.release import sign


@unittest.skipUnless(sys.platform.startswith("linux"), "Bash bootstrap")
class Bootstrap(unittest.TestCase):
    def test_installer(self):
        import pty
        import select
        import time

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = dict(
                os.environ,
                PATH=tmp + ":" + os.environ["PATH"],
                HOME=tmp,
                XDG_CONFIG_HOME=tmp,
                SHELL="/bin/bash",
                TERM="xterm-256color",
                FIXTURE=tmp,
            )
            for name, script in {
                "curl": 'case "$OFFLINE" in yes) exit 7;; esac\nfor last; do :; done\ncp "$FIXTURE/${last##*/}" "$last"',
                "uname": 'if [ "$1" = -s ]; then echo Linux; else echo aarch64; fi',
            }.items():
                p = root / name
                p.write_text("#!/bin/sh\n" + script + "\n")
                p.chmod(0o700)
            key = subprocess.check_output(["openssl", "genrsa", "3072"])
            pub = subprocess.check_output(
                ["openssl", "rsa", "-pubout"], input=key, stderr=subprocess.DEVNULL
            ).decode()
            modulus = (
                subprocess.check_output(
                    ["openssl", "rsa", "-noout", "-modulus"], input=key
                )
                .decode()
                .strip()
                .split("=")[1]
            )
            script = Path("install.sh").read_text()
            script = (
                script[: script.index("-----BEGIN")]
                + pub
                + script[script.index("\nKEY\n") + 1 :]
            )
            for name in (update.PYZ, update.LINUX, update.WINDOWS):
                (root / name).write_bytes(portable())
            with patch.object(trust, "MODULUS", modulus):
                sign(root, "v" + VERSION, key)

            def silent(**opts):
                return subprocess.run(
                    ["bash", "-s", "--", "--non-interactive"],
                    input=script,
                    text=True,
                    env=dict(env, **opts),
                    capture_output=True,
                    check=False,
                )

            self.assertNotEqual(silent(OFFLINE="yes").returncode, 0)
            (root / update.PYZ).write_bytes(b"corrupt")
            self.assertNotEqual(silent().returncode, 0)
            self.assertFalse((root / ".bashrc").exists())
            (root / update.PYZ).write_bytes(portable())
            source = root / "bootstrap"
            source.write_text(script)
            pid, fd = pty.fork()
            import fcntl
            import struct
            import termios

            if not pid:
                fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 32, 112, 0, 0))
            if not pid:
                os.execve(
                    "/bin/bash", ["bash", "-c", 'cat "$FIXTURE/bootstrap" | bash'], env
                )
            data = b""
            end = time.monotonic() + 8
            try:
                while (
                    time.monotonic() < end
                    and select.select([fd], [], [], max(0, end - time.monotonic()))[0]
                ):
                    data += os.read(fd, 65536)
                    if b"SPYING EYE" in data or b"Choose" in data:
                        break
                self.assertIn(b"SPYING EYE", data)
            finally:
                os.write(fd, b"q\n")
                os.close(fd)
                os.waitpid(pid, 0)
            result = silent()
            self.assertEqual(result.returncode, 0, result.stderr)
            profile = root / ".bashrc"
            self.assertIn("function spying-eye", profile.read_text())
            exe = next((root / "spying-eye/bin").glob("*.pyz"))
            subprocess.run([sys.executable, str(exe), "uninstall"], env=env, check=True)
            self.assertFalse(profile.exists())
