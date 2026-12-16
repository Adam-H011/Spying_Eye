import contextlib
import os
import re
import select
import sys
import unicodedata

from .observer import ESC, RESET

SGR = re.compile(r"\x1b\[[0-9;:]*m")
MOUSE = re.compile(rb"\x1b\[<(\d+);(\d+);(\d+)([Mm])")


def fit(line, width):
    out = []
    for s in re.findall(SGR.pattern + "|.", line):
        if SGR.fullmatch(s):
            out.append(s)
        elif s.isprintable():
            width -= (
                0
                if unicodedata.combining(s)
                else 1 + int(unicodedata.east_asian_width(s) in "WF")
            )
            if width < 0:
                return "".join(out) + RESET + "…"
            out.append(s)
    return "".join(out) + RESET


def pos(y, x):
    return f"{ESC}{y};{x}H"


def send(s):
    sys.stdout.write(s)
    sys.stdout.flush()


def stop(*args):
    raise SystemExit(0)


@contextlib.contextmanager
def terminal():
    if os.name == "nt":
        import ctypes as c
        from ctypes import wintypes as w

        k = c.WinDLL("kernel32", use_last_error=True)
        k.GetStdHandle.restype = w.HANDLE
        inp, out = (w.HANDLE(k.GetStdHandle(i)) for i in (-10, -11))
        oldi, oldo = w.DWORD(), w.DWORD()
        if not k.GetConsoleMode(inp, c.byref(oldi)) or not k.GetConsoleMode(
            out, c.byref(oldo)
        ):
            raise OSError("Run Spying Eye from Windows Terminal.")

        class Coord(c.Structure):
            _fields_ = [("x", c.c_short), ("y", c.c_short)]

        class Mouse(c.Structure):
            _fields_ = [
                ("p", Coord),
                ("buttons", w.DWORD),
                ("control", w.DWORD),
                ("flags", w.DWORD),
            ]

        class Key(c.Structure):
            _fields_ = [
                ("down", w.BOOL),
                ("repeat", w.WORD),
                ("vk", w.WORD),
                ("scan", w.WORD),
                ("char", w.WCHAR),
                ("control", w.DWORD),
            ]

        class Data(c.Union):
            _fields_ = [("mouse", Mouse), ("key", Key)]

        class Record(c.Structure):
            _fields_ = [("kind", w.WORD), ("data", Data)]

        pressed = False

        def read(delay):
            nonlocal pressed
            if k.WaitForSingleObject(inp, int(delay * 1000)) != 0:
                return None
            records = (Record * 64)()
            count = w.DWORD()
            if not k.ReadConsoleInputW(inp, records, 64, c.byref(count)):
                return b""
            data = bytearray()
            for rec in records[: count.value]:
                if rec.kind == 1 and rec.data.key.down:
                    key = rec.data.key
                    special = {
                        13: b"\r",
                        27: b"\x1b",
                        38: b"\x1b[A",
                        40: b"\x1b[B",
                        39: b"\x1b[C",
                        37: b"\x1b[D",
                        8: b"\x7f",
                    }
                    if key.vk in special:
                        data.extend(special[key.vk])
                    elif key.char and key.char.isascii():
                        data.extend(key.char.encode())
                elif rec.kind == 2:
                    m = rec.data.mouse
                    down = bool(m.buttons & 1)
                    b = 0 if down and not pressed else 35
                    pressed = down
                    data.extend(f"\033[<{b};{m.p.x + 1};{m.p.y + 1}M".encode())
            return bytes(data) or None

        try:
            if not k.SetConsoleMode(out, oldo.value | 4) or not k.SetConsoleMode(
                inp, (oldi.value | 0x98) & ~0x246
            ):
                raise OSError("Enable a modern Windows terminal.")
            yield read
        finally:
            k.SetConsoleMode(inp, oldi)
            k.SetConsoleMode(out, oldo)
    else:
        import termios
        import tty

        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)

        def read(delay):
            return os.read(fd, 4096) if select.select([fd], [], [], delay)[0] else None

        try:
            tty.setcbreak(fd, termios.TCSANOW)
            yield read
        finally:
            termios.tcsetattr(fd, termios.TCSANOW, old)
