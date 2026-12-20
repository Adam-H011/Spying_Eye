"""Immutable user-local versions with an atomic activation/rollback record."""

import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

from . import VERSION, trust

REPO = "Adam-H011/Spying_Eye"
DAY = 86400
LIMIT = 96 * 1024 * 1024
PYZ = "spying-eye.pyz"
LINUX = "Spying-Eye-Linux-x64"
WINDOWS = "Spying-Eye-Windows-x64.exe"


def version(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"(?:0|[1-9]\d{0,8})(?:\.(?:0|[1-9]\d{0,8})){2}", value, re.ASCII
    ):
        raise ValueError("Expected a stable release version")
    return tuple(map(int, value.split(".")))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(data, signature):
    """RFC 8017 section 8.2.2, fixed RSA-3072, exponent 65537, SHA-256."""
    if not re.fullmatch("[a-fA-F0-9]{768}", trust.MODULUS):
        raise ValueError("This build has no release verification key")
    n = int(trust.MODULUS, 16)
    s = int.from_bytes(signature, "big")
    if n.bit_length() != 3072 or len(signature) != 384 or s >= n:
        raise ValueError("Invalid release signature")
    tail = (
        bytes.fromhex("3031300d060960864801650304020105000420")
        + hashlib.sha256(data).digest()
    )
    expected = b"\x00\x01" + b"\xff" * (381 - len(tail)) + b"\x00" + tail
    if pow(s, 65537, n).to_bytes(384, "big") != expected:
        raise ValueError("Invalid release signature")


def tls_context():
    import ssl

    context = ssl.create_default_context()
    # Frozen OpenSSL can have a Debian default while running on Fedora.
    # Keep explicit trust overrides and native platform stores intact.
    if sys.platform.startswith("linux") and not any(
        k in os.environ for k in ("SSL_CERT_FILE", "SSL_CERT_DIR")
    ):
        for directory in ("/etc/pki/tls/certs", "/etc/ssl/certs"):
            if Path(directory).is_dir():
                context.load_verify_locations(capath=directory)
    return context


def fetch(url, limit):
    import urllib.request

    class SecureRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            if not newurl.startswith("https://"):
                raise ValueError("Insecure release redirect")
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    opener = urllib.request.build_opener(
        SecureRedirect(), urllib.request.HTTPSHandler(context=tls_context())
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Spying-Eye/" + VERSION})
    with opener.open(req, timeout=12) as response:
        if not response.geturl().startswith("https://"):
            raise ValueError("Insecure download")
        data = response.read(limit + 1)
        if len(data) > limit or not data:
            raise ValueError("Invalid release download size")
        return data


def latest(asset):
    release = json.loads(
        fetch(f"https://api.github.com/repos/{REPO}/releases/latest", 1024 * 1024)
    )
    tag = release["tag_name"]
    if release["draft"] or release["prerelease"] or not tag.startswith("v"):
        raise ValueError("Expected a published stable release")
    available = tag[1:]
    version(available)
    if version(available) <= version(VERSION):
        return available, None, None
    base = f"https://github.com/{REPO}/releases/download/{tag}/"
    data = fetch(base + "SHA256SUMS", 4096)
    verify(data, fetch(base + "SHA256SUMS.sig", 384))
    lines = data.decode("ascii").splitlines()
    if lines[0] != f"# {REPO} {tag}":
        raise ValueError("Signed release version mismatch")
    matches = [
        line[:64]
        for line in lines[1:]
        if re.fullmatch(r"[a-f0-9]{64}  " + re.escape(asset), line)
    ]
    if len(matches) != 1:
        raise ValueError("Missing or ambiguous signed checksum")
    return available, base + asset, matches[0]


@contextmanager
def lock(root):
    with (root / "update.lock").open("a+b") as file:
        try:
            if os.name == "nt":
                import msvcrt

                file.seek(0)
                msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError("Another update is in progress") from exc
        yield


def command(path):
    return [sys.executable, str(path)] if path.suffix == ".pyz" else [str(path)]


def environment():
    env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
    if getattr(sys, "frozen", False) and sys.platform.startswith("linux"):
        env.pop("LD_LIBRARY_PATH", None)
        if "LD_LIBRARY_PATH_ORIG" in env:
            env["LD_LIBRARY_PATH"] = env["LD_LIBRARY_PATH_ORIG"]
    return env


def artifact(path):
    if path.suffix == ".pyz":
        return PYZ
    if platform.machine().lower() in ("amd64", "x86_64") and sys.maxsize > 2**32:
        if sys.platform == "win32" and path.suffix == ".exe":
            return WINDOWS
        if sys.platform == "linux" and not path.suffix:
            return LINUX
    raise ValueError("Unsupported native platform. Use the Python download.")


class Installation:
    def __init__(self, root, path):
        self.root = root
        self.path = path
        self.folder = root / "bin"
        if path.parent != self.folder or path.is_symlink() or self.folder.is_symlink():
            raise ValueError(
                "Use the original installer or your package manager to update"
            )
        record = json.loads((root / "installation.json").read_bytes())
        if "launcher" not in record:
            raise ValueError(
                "Run the new download with install once to migrate this profile"
            )
        self.anchor = self.folder / record["launcher"]
        if (
            not re.fullmatch(r"eye-[a-f0-9]{16}(?:\.pyz|\.exe)?", record["launcher"])
            or self.anchor.name not in record["block"]
            or self.anchor.is_symlink()
        ):
            raise ValueError("Invalid local installation")
        self.file = root / (self.anchor.name + ".updates.json")
        self.state = json.loads(self.file.read_bytes()) if self.file.exists() else {}
        self.active = self.target(self.state.get("active"))
        if path not in (self.anchor, self.active):
            raise ValueError("Open a fresh shell to use the installed version")

    def target(self, key):
        if key is None:
            return self.anchor
        if not re.fullmatch("[a-f0-9]{64}", key):
            raise ValueError("Invalid activation record")
        path = self.folder / ("release-" + key + self.anchor.suffix)
        if path.is_symlink():
            raise ValueError("Invalid release path")
        return path

    def save(self):
        from eye import replace_file

        replace_file(self.file, json.dumps(self.state).encode(), 0o600)

    def check_file(self, key):
        path = self.target(key)
        checksum = digest(path.read_bytes())
        expected = key or self.anchor.name[4:20]
        if checksum[: len(expected)] != expected:
            raise ValueError("Installed file checksum mismatch")
        return path

    def activate(self, key, new, notify=False):
        old = self.state.get("active")
        self.check_file(old)
        target = self.check_file(key)
        result = subprocess.run(
            command(target) + ["--probe-version"],
            check=False,
            capture_output=True,
            timeout=30,
            env=environment(),
        )
        if result.returncode or result.stdout.strip() != f"Spying Eye {new}".encode():
            raise ValueError("Downloaded executable failed startup verification")
        self.state.update(
            active=key,
            previous=old,
            previous_version=VERSION,
            installed=new,
            last=time.time(),
            notice=f"Spying Eye {new} installed." if notify else None,
        )
        self.save()

    def run(self, mode):
        from eye import replace_file

        state = self.state
        if mode in ("auto", "no-auto"):
            state["auto"] = mode == "auto"
            state["last"] = 0
            self.save()
            return (
                "Automatic installation "
                + ("enabled" if state["auto"] else "disabled")
                + ". Daily checks remain enabled."
            )
        if mode == "rollback":
            if "previous" not in state:
                raise ValueError("No previous version available")
            state["auto"] = False
            self.activate(state["previous"], state["previous_version"])
            return (
                "Restored " + state["installed"] + ". Automatic installation disabled."
            )
        background = mode == "worker"
        if background:
            if time.time() - state.get("last", 0) < DAY:
                return ""
            state["last"] = time.time()
            self.save()
        new, url, checksum = latest(artifact(self.path))
        if not url:
            return f"Spying Eye {VERSION} is up to date."
        message = f"Spying Eye {new} available. Run spying-eye update."
        if mode == "check" or background and not state.get("auto"):
            if background and state.get("notified") != new:
                state.update(notice=message, notified=new)
                self.save()
            return message
        data = fetch(url, LIMIT)
        if digest(data) != checksum:
            raise ValueError("Downloaded file failed SHA-256 verification")
        target = self.target(checksum)
        created = not target.exists()
        try:
            if created:
                replace_file(target, data, 0o700)
            self.activate(checksum, new, notify=background)
        except BaseException:
            if created and (
                not self.file.exists()
                or json.loads(self.file.read_bytes()).get("active") != checksum
            ):
                target.unlink(missing_ok=True)
            raise
        return f"Installed Spying Eye {new}. Active on next launch."


def dispatch(root, mode=None, notify=False):
    path = Path(
        sys.executable if getattr(sys, "frozen", False) else sys.argv[0]
    ).absolute()
    try:
        if path.parent != root / "bin" and not mode:
            return
        app = Installation(root, path)
        if app.path != app.active:
            # The original launcher stays intact, including on Windows.
            # Missing files fall back to the launcher for normal commands.
            if not app.active.is_file():
                raise RuntimeError("Active executable missing")
            cmd = command(app.active) + sys.argv[1:]
            if os.name == "nt":
                raise SystemExit(subprocess.call(cmd, env=environment()))
            os.execve(cmd[0], cmd, environment())
        if mode:
            with lock(root):
                app = Installation(root, path)
                if app.path != app.active:
                    raise RuntimeError("Version changed. Retry the command.")
                message = app.run(mode)
                if mode != "worker":
                    print(message)
            return
        if not notify:
            return
        if app.state.get("notice"):
            with lock(root):
                app = Installation(root, path)
                message = app.state.pop("notice", None)
                if message:
                    app.save()
                    print(message, file=sys.stderr)
        if time.time() - app.state.get("last", 0) >= DAY:
            import threading

            worker = subprocess.Popen(
                command(path) + ["update", "--worker"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env=environment(),
                start_new_session=os.name != "nt",
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            # A shell panel may run for days. Reap the short-lived worker
            # without waiting for the network or holding open the terminal.
            threading.Thread(target=worker.wait, daemon=True).start()
    except Exception as exc:
        if mode and mode != "worker":
            raise RuntimeError(f"Update failed. {exc}") from exc
