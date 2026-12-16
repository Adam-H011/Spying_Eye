import fcntl
import os
import pty
import select
import struct
import subprocess
import sys
import tempfile
import termios
import time
from pathlib import Path

sys.path.insert(0, os.getcwd())
from spying_eye.registry import THEMES

with tempfile.TemporaryDirectory() as tmp:
    env = dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp, TERM="xterm-256color")
    app = sys.argv[1:]
    for name in THEMES:
        master, slave = pty.openpty()

        def resize(r, c, slave=slave):
            fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", r, c, 0, 0))

        resize(33, 165)
        orig = termios.tcgetattr(slave)
        p = subprocess.Popen(
            [*app, "--preview", "--large", "--theme", name],
            stdin=slave,
            stdout=slave,
            stderr=slave,
            env=env,
        )

        def read(t, master=master):
            end = time.monotonic() + t
            out = b""
            while (
                time.monotonic() < end
                and select.select([master], [], [], max(0, end - time.monotonic()))[0]
            ):
                out += os.read(master, 65536)
            return out

        buf = read(0.7)
        assert b"1003h" in buf and b"38;2;" in buf, buf[:500]
        os.write(master, b"\033[<35;4;4M")
        assert b"38;2;" in read(0.17)
        resize(13, 48)
        os.write(master, b"\033[<0;9;6M")
        assert b"38;2;" in read(0.23)
        os.write(master, b"q")
        tail = read(0.25)
        assert b"1003l" in tail and b"?25h" in tail and b"?1049l" in tail
        assert p.wait(3) == 0 and termios.tcgetattr(slave) == orig
        os.close(master)
        os.close(slave)
        print(name, "ok", flush=True)
    assert not (Path(tmp) / "spying-eye").exists()
