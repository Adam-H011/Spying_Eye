import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import eye
from spying_eye import VERSION, trust
from spying_eye import update as u
from spying_eye.bundle import portable
from tools import release

NEXT = "99.10.0"


class Updates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = self.root = Path(tmp.name) / "spying-eye"
        self.env = dict(os.environ, XDG_CONFIG_HOME=tmp.name, APPDATA=tmp.name)
        self.profile = Path(tmp.name) / "profile"
        self.profile.write_bytes(b"echo before\n# old hook\nfastfetch\n")
        root.mkdir()
        (root / "installation.json").write_text(
            json.dumps(
                {
                    "shell": "bash",
                    "profile": str(self.profile),
                    "block": "# old hook\n",
                    "created": False,
                }
            )
        )
        (root / "settings.json").write_bytes(
            b'{"theme":"david","pulse":false,"colors":{"david":"111111"},"speed":2}'
        )
        with patch.object(eye, "ROOT", root):
            eye.setup()
        self.anchor = next((root / "bin").glob("eye-*"))
        self.app = u.Installation(root, self.anchor)
        self.original = [
            p.read_bytes()
            for p in (
                self.profile,
                root / "settings.json",
                root / "installation.json",
                self.anchor,
            )
        ]
        self.assertTrue(self.profile.read_bytes().endswith(b"echo before\nfastfetch\n"))
        self.assertNotIn(b"# old hook", self.profile.read_bytes())
        stream = io.BytesIO()
        with (
            zipfile.ZipFile(io.BytesIO(portable())) as src,
            zipfile.ZipFile(stream, "w") as dst,
        ):
            for name in src.namelist():
                data = src.read(name)
                if name == "spying_eye/__init__.py":
                    data = f'VERSION = "{NEXT}"'.encode()
                dst.writestr(name, data)
        self.data = stream.getvalue()
        self.offer = (NEXT, "https://example.invalid/", u.digest(self.data))

    def cli(self, *args):
        return subprocess.check_output(
            [sys.executable, str(self.anchor), *args], env=self.env, text=True
        ).strip()

    def test_migrate_upgrade_rollback(self):
        self.assertEqual(self.cli("--version"), "Spying Eye " + VERSION)
        with (
            patch.object(u, "latest", return_value=self.offer),
            patch.object(u, "fetch", return_value=self.data),
        ):
            self.app.run("install")
        self.assertEqual(self.cli("--version"), "Spying Eye " + NEXT)
        self.assertIn("Restored", self.cli("update", "--rollback"))
        self.assertEqual(self.cli("--version"), "Spying Eye " + VERSION)
        self.assertEqual(
            self.original,
            [
                p.read_bytes()
                for p in (
                    self.profile,
                    self.root / "settings.json",
                    self.root / "installation.json",
                    self.anchor,
                )
            ],
        )

    def test_failure(self):
        for outcome in (OSError("offline"), b"bad checksum"):
            with (
                patch.object(u, "latest", return_value=self.offer),
                patch.object(u, "fetch", side_effect=[outcome]),
                self.assertRaises((OSError, ValueError)),
            ):
                self.app.run("install")
        with (
            patch.object(u, "latest", return_value=self.offer),
            patch.object(u, "fetch", return_value=self.data),
            patch.object(self.app, "save", side_effect=KeyboardInterrupt),
            self.assertRaises(KeyboardInterrupt),
        ):
            self.app.run("install")
        self.assertEqual(list(self.anchor.parent.iterdir()), [self.anchor])
        self.assertFalse(self.app.file.exists())
        self.assertEqual(self.cli("--version"), "Spying Eye " + VERSION)

    def test_schedule(self):
        with patch.object(u, "latest", return_value=self.offer) as latest:
            self.app.run("worker")
            self.app.run("worker")
            latest.assert_called_once()
            self.assertIn(NEXT, self.app.state.pop("notice"))
            self.app.state["last"] = 0
            self.app.run("worker")
            self.assertNotIn("notice", self.app.state)
            self.app.run("auto")
            with patch.object(u, "fetch", return_value=self.data):
                self.app.run("worker")
            self.assertEqual(self.cli("--version"), "Spying Eye " + NEXT)
            self.assertIn("disabled", self.cli("update", "--no-auto"))

    def test_lock_and_external(self):
        with u.lock(self.root), self.assertRaises(RuntimeError), u.lock(self.root):
            pass
        with self.assertRaises(ValueError):
            u.Installation(self.root, Path(sys.executable))

    def test_stable(self):
        self.assertGreater(u.version("2.10.0"), u.version("2.9.0"))
        for tag in ("v2.5.0-beta", "v2.6.0/../x"):
            with (
                patch.object(
                    u,
                    "fetch",
                    return_value=json.dumps(
                        {"tag_name": tag, "draft": False, "prerelease": False}
                    ),
                ),
                self.assertRaises(ValueError),
            ):
                u.latest(u.PYZ)

    @unittest.skipUnless(
        sys.platform.startswith("linux") and shutil.which("openssl"),
        "Linux signing runner",
    )
    def test_sign(self):
        key = subprocess.check_output(["openssl", "genrsa", "3072"])
        modulus = (
            subprocess.check_output(["openssl", "rsa", "-noout", "-modulus"], input=key)
            .decode()
            .strip()
            .split("=")[1]
        )
        for name in (u.LINUX, u.WINDOWS, u.PYZ):
            (self.root / name).write_bytes(self.data)
        with (
            patch.object(trust, "MODULUS", modulus),
            patch.object(release, "VERSION", NEXT),
        ):
            release.sign(self.root, "v" + NEXT, key)
            data = (self.root / "SHA256SUMS").read_bytes()
            sig = (self.root / "SHA256SUMS.sig").read_bytes()
            for msg, signature in (
                (data + b"x", sig),
                (data, sig[:-1] + bytes([sig[-1] ^ 1])),
            ):
                with self.assertRaises(ValueError):
                    u.verify(msg, signature)
            with patch.object(
                u,
                "fetch",
                side_effect=[
                    json.dumps(
                        {"tag_name": "v" + NEXT, "draft": False, "prerelease": False}
                    ),
                    data,
                    sig,
                    self.data,
                ],
            ):
                self.app.run("install")
            self.assertEqual(self.cli("--version"), "Spying Eye " + NEXT)

    def test_offline_worker_and_notification(self):
        with (
            patch.object(sys, "argv", [str(self.anchor), "--run"]),
            patch.object(u, "fetch", side_effect=OSError("offline")) as network,
        ):
            u.dispatch(self.root, mode="worker")
            u.dispatch(self.root, mode="worker")
            network.assert_called_once()
            self.assertFalse(list(self.anchor.parent.glob("release-*")))
            app = u.Installation(self.root, self.anchor)
            self.assertEqual(app.active, self.anchor)
            app.state["notice"] = "New release available"
            app.save()
            with (
                patch.object(sys, "stderr", io.StringIO()) as out,
                patch.object(subprocess, "Popen") as spawn,
            ):
                u.dispatch(self.root, notify=True)
                u.dispatch(self.root, notify=True)
                spawn.assert_not_called()
                self.assertEqual(out.getvalue().count("New release available"), 1)

    def test_wrong_version_and_corrupt_backup(self):
        old = self.anchor.read_bytes()
        with (
            patch.object(u, "latest", return_value=(NEXT, "url", u.digest(old))),
            patch.object(u, "fetch", return_value=old),
            self.assertRaisesRegex(ValueError, "startup"),
        ):
            self.app.run("install")
        self.assertFalse(self.app.file.exists())
        with (
            patch.object(u, "latest", return_value=self.offer),
            patch.object(u, "fetch", return_value=self.data),
        ):
            self.app.run("install")
        state = self.app.file.read_bytes()
        self.anchor.write_bytes(b"bad backup")
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.app.run("rollback")
        self.assertEqual(self.app.file.read_bytes(), state)

    def test_platform(self):
        self.assertEqual(u.artifact(self.anchor), u.PYZ)
        with (
            patch.object(u.platform, "machine", return_value="AMD64"),
            patch.object(sys, "platform", "win32"),
        ):
            self.assertEqual(u.artifact(Path("eye.exe")), u.WINDOWS)
        with (
            patch.object(u.platform, "machine", return_value="x86_64"),
            patch.object(sys, "platform", "linux"),
        ):
            self.assertEqual(u.artifact(Path("eye")), u.LINUX)
        with (
            patch.object(u.platform, "machine", return_value="arm64"),
            self.assertRaises(ValueError),
        ):
            u.artifact(Path("eye"))
