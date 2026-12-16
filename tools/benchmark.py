import fcntl
import hashlib
import os
import pty
import struct
import subprocess
import sys
import tempfile
import termios
import time
from pathlib import Path

root = Path.cwd()
sys.path.insert(0, str(root))
import eye


def original():
    return list(eye.eye(35, 11, 0, 0, 1, eye.palette("43dbff")))


def measure(theme):
    if theme == "v1":
        draw = original
    else:
        from spying_eye.config import defaults
        from spying_eye.motion import Frame
        from spying_eye.render import render

        cfg = defaults()
        cfg["theme"] = theme
        draw = lambda: render(35, 11, Frame(), cfg)
    pic = draw()
    start = time.perf_counter()
    for i in range(500):
        draw()
    ft = (time.perf_counter() - start) * 2
    print(
        theme,
        hashlib.sha256("\n".join(pic).encode()).hexdigest(),
        round(ft, 3),
        flush=True,
    )
    with tempfile.TemporaryDirectory() as tmp:
        master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 30, 112, 0, 0))
        os.set_blocking(master, False)
        env = dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp, TERM="xterm-256color")
        cmd = [sys.executable, "eye.py", "--preview", "--color", "43dbff"] + (
            [] if theme == "v1" else ["--theme", theme]
        )

        def drain():
            data = b""
            try:
                while True:
                    data += os.read(master, 65536)
            except BlockingIOError:
                return data

        starts = []
        for i in range(5):
            t = time.monotonic()
            p = subprocess.Popen(cmd, stdin=slave, stdout=slave, stderr=slave, env=env)
            out = b""
            while b"1003h" not in out:
                out += drain()
                time.sleep(0.001)
                assert time.monotonic() - t < 5, out[:500]
            starts.append(round((time.monotonic() - t) * 1000, 1))
            if i != 4:
                os.write(master, b"q")
                p.wait(3)
                drain()

        def cpu():
            return sum(
                map(int, Path(f"/proc/{p.pid}/stat").read_text().split()[13:15])
            ) / os.sysconf("SC_CLK_TCK")

        def sample(active):
            n = 0
            drain()
            t = time.monotonic()
            c = cpu()
            for i in range(250):
                if active:
                    os.write(master, f"\033[<35;{(i % 38) + 1};6M".encode())
                time.sleep(max(0, t + 0.02 * (i + 1) - time.monotonic()))
                n += len(drain())
            return round((cpu() - c) * 20, 2), round(n / 5120, 2)

        time.sleep(0.3)
        idle = sample(False)
        active = sample(True)
        rss = (
            int(Path(f"/proc/{p.pid}/status").read_text().split("VmHWM:")[1].split()[0])
            / 1024
        )
        os.write(master, b"q")
        p.wait(3)
        print("startup", starts, "idle", idle, "active", active, "rss", rss, flush=True)


for theme in sys.argv[1:]:
    measure(theme)
