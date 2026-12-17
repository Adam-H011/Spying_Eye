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

with tempfile.TemporaryDirectory() as tmp:
    os.environ.update(
        HOME=tmp,
        XDG_CONFIG_HOME=tmp + "/.config",
        SHELL="/bin/bash",
        TERM="xterm-256color",
    )
    os.environ.pop("TMUX", None)
    profile = Path(tmp) / ".bashrc"
    profile.write_text('PS1="REAL_PROMPT> "\n')
    config = Path(tmp) / ".config/fastfetch/config.jsonc"
    config.parent.mkdir(parents=True)
    config.write_text(
        '{"modules":[{"type":"custom","format":"MY_FORMAT"},"os","kernel","uptime","shell"]}'
    )

    def test(cmd, install, david=False):
        pid, fd = pty.fork()
        if not pid:
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 32, 112, 0, 0))
            os.execvp(cmd[0], cmd)

        def read(t):
            end = time.monotonic() + t
            out = b""
            while (
                time.monotonic() < end
                and select.select([fd], [], [], max(0, end - time.monotonic()))[0]
            ):
                try:
                    out += os.read(fd, 65536)
                except OSError:
                    break
            return out

        try:
            data = read(1.4)
            if install:
                assert b"SPYING EYE" in data, data[:300]
                os.write(fd, b"s")
            elif (
                "fastfetch"
                not in profile.read_text().split("# <<< Spying Eye fastfetch <<<")[-1]
            ):
                os.write(fd, b"fastfetch\r")
            data += read(2)
            assert b"MY_FORMAT" in data, data[-400:]
            assert b"REAL_PROMPT" in data
            # The optional update worker can be a sibling of tmux.
            pending = [str(pid)]
            while pending:
                child = pending.pop()
                try:
                    args = Path(f"/proc/{child}/cmdline").read_bytes().split(b"\0")
                    if b"-L" in args and Path(os.fsdecode(args[0])).name == "tmux":
                        break
                    pending.extend(
                        Path(f"/proc/{child}/task/{child}/children").read_text().split()
                    )
                except FileNotFoundError:
                    continue
            else:
                raise AssertionError("tmux client not found")
            name = args[args.index(b"-L") + 1].decode()

            def tm(*args):
                return subprocess.check_output(["tmux", "-L", name, *args], text=True)

            def snap():
                return tm("capture-pane", "-pt", "%1")

            assert "MY_FORMAT" in snap()
            a = snap()
            os.write(fd, b"echo HEL")
            read(0.12)
            os.write(fd, b"\033[<35;37;6M")
            read(0.32)
            assert snap() != a
            os.write(fd, b"\033[<0;17;5M")
            read(0.11)
            if david:
                # In block mode a blink collapses the eye to the narrow lid.
                quads = "▘▝▀▖▌▞▛▗▚▐▜▄▙▟█"
                opened = sum(ch in quads for ch in a)
                assert opened > 70 and sum(ch in quads for ch in snap()) < opened, a
            else:
                assert "─" in snap()
            os.write(fd, b"\033[<0;17;5m")
            read(0.3)
            os.write(fd, b"LO999\r")
            read(0.4)
            assert "\nHELLO999\n" in tm("capture-pane", "-pt", "%0"), tm(
                "capture-pane", "-pt", "%0"
            )
            os.write(fd, b"exit\r")
            read(0.4)
            if not install:
                os.write(fd, b"exit\r")
                read(0.4)
            print("Passed:", cmd, flush=True)
        finally:
            os.close(fd)

    test(sys.argv[1:], True)
    test(["bash", "-i"], False)
    subprocess.run(
        sys.argv[1:] + ["theme", "david", "--hd", "--layout", "dual"], check=True
    )
    with profile.open("a") as f:
        f.write("fastfetch\n")
    test(["bash", "-i"], False, david=True)
    subprocess.run(sys.argv[1:] + ["--uninstall"], check=True)
    assert profile.read_text() == 'PS1="REAL_PROMPT> "\nfastfetch\n'
