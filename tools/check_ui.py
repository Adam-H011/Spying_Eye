import fcntl
import json
import os
import pty
import select
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import time
from pathlib import Path


def run(cmd, send, check, wait=0.38):
    a, b = pty.openpty()
    old = termios.tcgetattr(b)
    fcntl.ioctl(b, termios.TIOCSWINSZ, struct.pack("HHHH", 30, 110, 0, 0))

    def read(t):
        end = time.monotonic() + t
        out = b""
        while (
            time.monotonic() < end
            and select.select([a], [], [], max(0, end - time.monotonic()))[0]
        ):
            out += os.read(a, 65536)
        return out

    p = subprocess.Popen([*sys.argv[1:], *cmd], stdin=b, stdout=b, stderr=b, env=env)
    result = read(1.25)
    assert check in result, result[:450]
    for key in send:
        if key == "sig":
            p.send_signal(signal.SIGTERM)
        else:
            os.write(a, key)
        result += read(wait)
    assert p.wait(timeout=3) == 0, result[-200:]
    assert termios.tcgetattr(b) == old
    assert b"\033[?25h" in result and b"\033[?1049l" in result
    os.close(a)
    os.close(b)
    return result


with tempfile.TemporaryDirectory() as tmp:
    env = dict(
        os.environ,
        HOME=tmp,
        SHELL="/bin/bash",
        TERM="xterm-256color",
        XDG_CONFIG_HOME=tmp,
    )
    path = Path(tmp) / "spying-eye/settings.json"
    run(["config"], [b"\033[B\r\033[B\r", b"\033"], b"SPYING EYE")
    assert not path.exists()
    run(["config"], [b"\033[B\r\r", b"s"], b"SPYING EYE")

    assert json.loads(path.read_text())["theme"] == "cybernetic"
    run(["config"], [b"jjj\r", b"kk\r", b"ab1234\rs"], b"SPYING EYE")
    assert json.loads(path.read_text())["colors"]["cybernetic"] == "ab1234"
    run(["pulse", "config"], [b"\r", b"s"], b"Pulse Mode")
    assert json.loads(path.read_text())["pulse"] is False
    saved = path.read_bytes()
    data = run(
        ["preview", "--theme", "sharingan", "--pulse"],
        [b"\033[<35;4;4M", b"\033[<0;5;7M", b"q"],
        b"1003h",
    )
    assert path.read_bytes() == saved
    assert b"1003l" in data
    run(["preview"], ["sig"], b"1003h")
    print("selector escape, save, hex, preview, cleanup OK")
    run(["config"], [b"jjjjjjj\r", b"\r", b"s"], b"SPYING EYE")
    assert json.loads(path.read_text())["layout"] == "dual"
    run(
        ["preview", "--theme", "kokushibo", "--layout", "six", "--hd"],
        [b"\033[<35;44;8M", b"\033[<0;21;6M", b"q"],
        b"1003h",
    )
    print("Eye Layout selection and six-eye HD preview OK")
