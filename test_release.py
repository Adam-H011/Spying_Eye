"""Checks for packaging, fixed trust anchors and unchanged HD sampling."""

import base64
import io
import os
import re
import ssl
import subprocess
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from spying_eye import blocks, trust, update
from spying_eye.bundle import portable
from spying_eye.config import defaults
from spying_eye.motion import Frame
from spying_eye.render import render
from tools import release


class Release(unittest.TestCase):
    def test_windows_runtime(self):
        from tools.windows_runtime import is_system_runtime

        for name in (
            "VCRUNTIME140.dll",
            r"lib\VCRUNTIME140_1.DLL",
            "ucrtbase.dll",
            "api-ms-win-crt-time-l1-1-0.dll",
            "msvcp140.dll",
        ):
            self.assertTrue(is_system_runtime(name))
        for name in ("python312.dll", "libcrypto-3.dll", "libffi-8.dll", "_ssl.pyd"):
            self.assertFalse(is_system_runtime(name))

    def test_native_trust(self):
        with (
            patch.object(update.sys, "platform", "linux"),
            patch.dict(os.environ, {}, clear=True),
            patch.object(Path, "is_dir", return_value=True),
            patch.object(ssl, "create_default_context"),
        ):
            ctx = update.tls_context()
            ctx.load_verify_locations.assert_any_call(capath="/etc/pki/tls/certs")
            ctx.load_verify_locations.reset_mock()
            os.environ["SSL_CERT_FILE"] = "custom-ca.pem"
            update.tls_context()
            ctx.load_verify_locations.assert_not_called()
        self.assertEqual(update.tls_context().verify_mode, ssl.CERT_REQUIRED)

    def test_key_mismatch(self):
        with (
            patch.dict(os.environ, UPDATE_RSA_MODULUS="a" * 768),
            self.assertRaises(ValueError),
        ):
            release.pin()

    def test_installer_keys(self):
        ps = Path("install.ps1").read_text()
        key = re.search(r"FromBase64String\('([^']+)'\)", ps)[1]
        self.assertEqual(base64.b64decode(key).hex(), trust.MODULUS.lower())
        if os.name == "posix":
            key = re.search(
                "-----BEGIN PUBLIC KEY-----.*?-----END PUBLIC KEY-----",
                Path("install.sh").read_text(),
                re.DOTALL,
            )[0]
            out = subprocess.check_output(
                ["openssl", "rsa", "-pubin", "-modulus", "-noout"], input=key.encode()
            )
            self.assertEqual(
                out.decode().strip().split("=")[1].lower(), trust.MODULUS.lower()
            )

    def test_bundle_inventory(self):
        with zipfile.ZipFile(io.BytesIO(portable())) as bundle:
            self.assertEqual(bundle.read("LICENSE"), Path("LICENSE").read_bytes())
            for name in set(bundle.namelist()) - {"LICENSE"}:
                self.assertRegex(name, r"^(?:eye|__main__|spying_eye/[a-z_]+)\.py$")
                self.assertNotIn(b"-----BEGIN PRIVATE KEY", bundle.read(name))

    def test_cached_lids(self):
        for key in ("kokushibo", "doma", "david", "akaza", "lucy"):
            for side in ("left", "right"):
                cfg = dict(defaults(), theme=key, hd=True)
                frame = Frame(side=side, x=0.14, y=-0.07, light=0.32)
                rows = render(35, 11, frame, cfg)
                with patch.object(blocks, "open_scans", return_value=None):
                    self.assertEqual(rows, render(35, 11, frame, cfg))
