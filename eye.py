#!/usr/bin/env python3
"""Spying Eye • a mouse-following Fastfetch companion."""

import argparse
import contextlib
import json
import math
import os
import platform
import re
import select
import shutil
import signal
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

ESC = "\033["
RESET = ESC + "0m"
SGR = re.compile(r"\x1b\[[0-9;:]*m")
MOUSE = re.compile(rb"\x1b\[<(\d+);(\d+);(\d+)([Mm])")
PRESETS = {
    "Ice blue": "43dbff",
    "Crimson": "ff2647",
    "Amethyst": "b674ff",
    "Emerald": "29ed92",
    "Amber": "ffb21b",
    "Rose": "ff70bd",
    "Glacier": "c4d5ec",
    "Lime": "b5fc39",
}
ROOT = (
    Path(
        os.environ.get("APPDATA" if os.name == "nt" else "XDG_CONFIG_HOME")
        or Path.home() / ".config"
    )
    / "spying-eye"
)
SETTINGS = ROOT / "color.json"


def rgb(value):
    return ESC + "38;2;" + ";".join(map(str, value)) + "m"


def parse_color(value):
    value = value.strip().lstrip("#").lower()
    if value in map(str, range(1, len(PRESETS) + 1)):
        return list(PRESETS.values())[int(value) - 1]
    if re.fullmatch("[a-f0-9]{6}", value):
        return value
    for name, code in PRESETS.items():
        if value == name.lower():
            return code
    raise ValueError("Enter a preset number or a six-digit RGB color such as #ff3355.")


def palette(code):
    color = bytes.fromhex(code)

    def mix(other, t):
        return rgb([round(a * (1 - t) + b * t) for a, b in zip(color, other)])

    return [
        mix((25, 27, 38), 0.82),
        mix((70, 78, 91), 0.7),
        mix((168, 176, 187), 0.74),
        mix((227, 232, 240), 0.82),
        rgb((249, 253, 255)),
        mix((8, 9, 23), 0.64),
        mix((10, 11, 26), 0.29),
        rgb(color),
        mix((255, 255, 255), 0.53),
    ]


def saved():
    try:
        return parse_color(json.loads(SETTINGS.read_text(encoding="utf8"))["color"])
    except (OSError, KeyError, TypeError, AttributeError, ValueError):
        return None


def remember(code):
    import tempfile

    try:
        ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", dir=ROOT, delete=False) as f:
            json.dump({"color": code}, f)
        os.replace(f.name, SETTINGS)
    except OSError as exc:
        print("Using this color for this session only.", exc, file=sys.stderr)


def picker(current):
    current = current or next(iter(PRESETS.values()))
    print(
        "\n  "
        + palette(current)[7]
        + "S P Y I N G   E Y E"
        + RESET
        + "   /   Choose your iris\n"
    )
    for n, (name, code) in enumerate(PRESETS.items(), 1):
        print(f"  {n}   {palette(code)[7]}███{RESET}   {name}")
    while True:
        try:
            return parse_color(
                input(f"\n  Number or #RRGGBB  [Enter = #{current}]  ") or current
            )
        except ValueError as e:
            print(e)


def eye(w, h, x, y, opening, colors):
    for i in range(h):
        row = []
        prev = None
        for j in range(w):
            u = (2 * j + 1 - w) / (0.95 * w)
            v = (2 * i + 1 - h) / (0.475 * w)
            n = (71 * i + 31 * j + 13 * i * j) % 101 / 101
            arch = max(0, 1 - abs(u) ** 1.74)
            edge = min(
                v - arch * (0.09 - 0.60 * opening), arch * (0.09 + 0.38 * opening) - v
            )
            r = math.hypot(u - x, v - y) / 0.45
            col, ch = 0, " .:  ."[int(6 * n)]
            if arch and opening < 0.12 and abs(v - 0.09 * arch) < 2.1 / w:
                col, ch = 7, "─"
            elif arch and edge >= 0:
                if r > 1:
                    b = min(1, edge * 6) * (0.75 + 0.25 * n)
                    col, ch = 2 + round(2 * b), "+*x%#@"[round(5 * b)]
                elif r > 0.335:
                    b = min(1, (1 - r) * 1.25 + 0.27 * n)
                    col, ch = 5 + round(3 * b), ".:+*%#"[round(5 * b)]
                    if math.hypot(u - x + 0.105, v - y + 0.12) < 1.7 / w:
                        col, ch = 4, "+"
                else:
                    ch = " "
            elif arch and abs(edge) < 1.8 / w:
                col, ch = 1, "-"
            if prev != col and ch != " ":
                row.append(colors[col])
                prev = col
            row.append(ch)
        yield "".join(row) + RESET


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


def run_external(cmd, **kwargs):
    env = os.environ.copy()
    if getattr(sys, "frozen", False) and sys.platform.startswith("linux"):
        # Do not pass PyInstaller's private libraries to Fastfetch or tmux.
        if "LD_LIBRARY_PATH_ORIG" in env:
            env["LD_LIBRARY_PATH"] = env["LD_LIBRARY_PATH_ORIG"]
        else:
            env.pop("LD_LIBRARY_PATH", None)
    return subprocess.run(cmd, check=False, env=env, **kwargs)


LOGO_MARK = "xX_o_O_xX" * 3 + "xX_o_O_x"
LOGO_HEIGHT = 11


def logo_layout(info):
    # Let Fastfetch place the logo. Replace only the cells reserved for it.
    locations = []
    for i, row in enumerate(info):
        if LOGO_MARK in row:
            prefix = SGR.sub("", row.split(LOGO_MARK, 1)[0])
            width = sum(
                1 + int(unicodedata.east_asian_width(c) in "WF")
                for c in prefix
                if not unicodedata.combining(c)
            )
            locations.append((i + 1, width + 1))
    if not locations:
        return None
    y, x = locations[0]
    if locations != [(y + i, x) for i in range(len(locations))]:
        return None
    return y, x, len(locations)


def info_lines(native=False):
    if shutil.which("fastfetch"):
        try:
            result = run_external(
                [
                    "fastfetch",
                    *(
                        ["--data-raw", "\n".join([LOGO_MARK] * LOGO_HEIGHT)]
                        if native
                        else ["--logo", "none"]
                    ),
                    "--pipe",
                    "false",
                ],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                encoding="utf8",
                errors="replace",
                timeout=7,
            )
            if result.returncode == 0 and result.stdout.strip():
                lines = result.stdout.splitlines()
                if native and not logo_layout(lines):
                    return info_lines(False)
                return lines
        except (OSError, subprocess.TimeoutExpired):
            pass
    return [
        "Spying Eye",
        "──────────",
        "OS: " + platform.system() + " " + platform.release(),
        "CPU: " + platform.machine(),
        "Install Fastfetch for more system details.",
    ]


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
                    if rec.data.key.vk in (13, 27, 81):
                        return b"q"
                    if rec.data.key.vk == 67:
                        return b"c"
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


def live(info, code, panel=False):
    layout = logo_layout(info)
    info = [s.replace(LOGO_MARK, " " * len(LOGO_MARK)) for s in info]
    colors = palette(code)
    previous = size = None
    x = y = tx = ty = 0
    blink = -1
    pending = b""
    last = time.monotonic()
    with terminal() as read:
        try:
            send(ESC + "?1049h" + ESC + "?25l")
            if os.name != "nt":
                send(ESC + "?1006h" + ESC + "?1003h")
            while True:
                cols, lines = os.get_terminal_size()
                if (cols, lines) != size:
                    size = cols, lines
                    previous = None
                    rows = max(1, lines - (0 if panel else 2))
                    w = min(69, max(17, int(cols * 0.41)), max(11, rows * 3)) | 1
                    h = min(rows, max(3, round(w * 0.32) | 1))
                    top = max(1, (rows - h) // 2 + 1)
                    right = w + 4
                    out = [ESC + "2J"]
                    enough = cols >= 22 and rows >= 3
                    left = 2
                    if (
                        layout
                        and layout[0] + 2 <= rows
                        and layout[1] + len(LOGO_MARK) <= cols
                    ):
                        top, left, count = layout
                        h = min(count, rows - top + 1)
                        w = len(LOGO_MARK)
                        enough = h >= 3 and left + w <= cols
                        out.extend(
                            pos(k + 1, 1) + fit(line, cols - 1)
                            for k, line in enumerate(info[:rows])
                        )
                    elif enough and cols > 42:
                        out.extend(
                            pos(k + 1, right) + fit(s, cols - right - 1)
                            for k, s in enumerate(choose(info, rows))
                        )
                    if not panel and lines > 2:
                        out.append(
                            pos(lines - 1, 2)
                            + fit("Click to blink    C  Color    Q  Quit", cols - 3)
                        )
                    send("".join(out))
                now = time.monotonic()
                ease = 1 - math.exp(-(now - last) * 26)
                last = now
                x += (tx - x) * ease
                y += (ty - y) * ease
                age = now - blink
                opening = min(1, max(0, 1 - age / 0.085, (age - 0.145) / 0.17))
                state = round(x, 3), round(y, 3), round(opening, 2)
                if enough and state != previous:
                    send(
                        "".join(
                            pos(top + i, left) + row
                            for i, row in enumerate(eye(w, h, *state, colors))
                        )
                    )
                    previous = state
                moving = abs(tx - x) + abs(ty - y) > 0.0004 or age < 0.33
                data = read(0.02 if moving else 0.2)
                if data is None:
                    continue
                if not data:
                    return
                if not panel:
                    if any(
                        key in data.lower() for key in (b"q", b"\r", b"\n", b"\x04")
                    ):
                        return
                    if b"c" in data.lower():
                        return "color"
                pending = (pending + data)[-8192:]
                for event in MOUSE.finditer(pending):
                    button, mx, my = map(int, event.groups()[:3])
                    dx = (mx - left - (w - 1) / 2) / (w * 0.48)
                    dy = (my - top - (h - 1) / 2) / (h * 0.48)
                    scale = max(1, math.hypot(dx, dy))
                    tx, ty = 0.55 * dx / scale, 0.275 * dy / scale
                    if (button & 227) == 0 and event[4] == b"M":
                        blink = time.monotonic()
                pending = MOUSE.sub(b"", pending)
                pending = (
                    pending[pending.rfind(b"\033") :] if b"\033" in pending else b""
                )
        finally:
            if os.name != "nt":
                send(ESC + "?1003l" + ESC + "?1006l")
            send(RESET + ESC + "?25h" + ESC + "?1049l")


def choose(info, n):
    preferred = [
        "OS:",
        "Kernel:",
        "Uptime:",
        "CPU:",
        "GPU:",
        "Memory:",
        "Disk ",
        "Shell:",
        "Packages:",
        "Host:",
    ]

    def rank(i):
        if i < 2:
            return i
        return next(
            (
                j + 2
                for j, key in enumerate(preferred)
                if SGR.sub("", info[i]).startswith(key)
            ),
            99,
        )

    return [info[i] for i in sorted(sorted(range(len(info)), key=rank)[:n])]


def split(code):
    import secrets

    shell = os.getenv("SHELL") or "/bin/sh"
    if not os.path.isabs(shell) or not os.access(shell, os.X_OK):
        shell = "/bin/sh"
    cmd = [sys.executable]
    if not getattr(sys, "frozen", False):
        cmd.append(str(Path(__file__).resolve()))
    height = min(18, max(4, os.get_terminal_size().lines * 2 // 5))
    args = [
        "tmux",
        "-L",
        "eye-" + secrets.token_hex(8),
        "-f",
        "/dev/null",
        "new-session",
        "-e",
        "SPYING_EYE_SESSION=1",
        "-s",
        "eye",
        shell,
        "-i",
        ";",
        "set",
        "-g",
        "status",
        "off",
        ";",
        "set",
        "-g",
        "destroy-unattached",
        "on",
        ";",
        "set",
        "-g",
        "mouse",
        "on",
        ";",
        "set",
        "-g",
        "pane-active-border-style",
        "fg=#" + code,
        ";",
        "split-window",
        "-bd",
        "-l",
        str(height),
        *cmd,
        "--panel",
        "--color",
        code,
    ]
    for key in ["MouseDown1Pane", "DoubleClick1Pane", "TripleClick1Pane"]:
        args.extend([";", "bind-key", "-n", key, "send-keys", "-Mt", "="])
    args.extend(
        [
            ";",
            "set-hook",
            "-gw",
            "pane-exited",
            'if-shell -F "#{==:#{hook_pane},%0}" "kill-session -t eye"',
        ]
    )
    return run_external(args).returncode


# A shell function intercepts only interactive, argument-free invocations.
# Fastfetch remains on PATH, so child processes call the real executable.
BEGIN = "# >>> Spying Eye fastfetch >>>"
END = "# <<< Spying Eye fastfetch <<<"


def profile():
    if os.name == "nt":
        # Ask PowerShell for Documents so redirected/OneDrive folders work.
        shell = shutil.which("pwsh") or shutil.which("powershell")
        if not shell:
            raise RuntimeError("PowerShell was not found. Use --preview instead.")
        result = run_external(
            [
                shell,
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                "[Console]::OutputEncoding = [Text.Encoding]::UTF8; $PROFILE.CurrentUserAllHosts",
            ],
            capture_output=True,
            encoding="utf-8-sig",
        )
        path = Path(result.stdout.strip())
        if result.returncode or not path.is_absolute():
            raise RuntimeError("Unable to locate your PowerShell profile.")
        return "powershell", path
    name = Path(os.environ.get("SHELL") or "/bin/bash").name
    if name == "fish":
        return name, ROOT.parent / "fish" / "conf.d" / "spying-eye.fish"
    if name == "zsh":
        return name, Path(os.environ.get("ZDOTDIR") or Path.home()) / ".zshrc"
    if name == "bash":
        return name, Path.home() / ".bashrc"
    raise RuntimeError(
        "Automatic setup supports Bash, Zsh, Fish and PowerShell. Try --preview."
    )


def hook(shell, target):
    frozen = getattr(sys, "frozen", False)
    cmd = ([str(target)] if frozen else [sys.executable, str(target)]) + ["--run"]
    if shell == "powershell":
        run = "& " + " ".join("'" + arg.replace("'", "''") + "'" for arg in cmd)
        body = f"""function global:fastfetch {{
    if ($args.Count -or [Console]::IsOutputRedirected -or [Console]::IsInputRedirected) {{
        fastfetch.exe @args
    }} else {{
        {run}
    }}
}}"""
    elif shell == "fish":
        run = " ".join(
            "'" + arg.replace("\\", "\\\\").replace("'", "\\'") + "'" for arg in cmd
        )
        body = f"""if status is-interactive
    function fastfetch
        if test (count $argv) -eq 0; and isatty stdin; and isatty stdout
            {run}
        else
            command fastfetch $argv
        end
    end
end"""
    else:
        import shlex

        run = shlex.join(cmd)
        body = f"""if [[ $- == *i* ]]; then
    function fastfetch {{
        if [[ $# == 0 && -t 0 && -t 1 ]]; then
            {run}
        else
            command fastfetch "$@"
        fi
    }}
fi"""
    return BEGIN + "\n" + body + "\n" + END + "\n"


def replace_file(path, data, mode):
    import tempfile

    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise RuntimeError(f"Refusing to replace a symbolic link: {path}")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_bytes(data)
        tmp.chmod(mode)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def setup(remove=False):
    import hashlib

    manifest = ROOT / "installation.json"
    existing = (
        json.loads(manifest.read_text(encoding="utf8")) if manifest.exists() else None
    )
    if remove and not existing:
        print("No Spying Eye command installed.")
        return
    if existing:
        shell, path = existing["shell"], Path(existing["profile"])
    else:
        shell, path = profile()
    # Follow an existing dotfile link, preserving the link itself.
    path = path.resolve(strict=False)
    before = path.read_bytes() if path.exists() else b""
    mode = path.stat().st_mode & 0o777 if path.exists() else 0o600
    bom = b"\xef\xbb\xbf" if before.startswith(b"\xef\xbb\xbf") else b""
    text = before[len(bom) :].decode("utf8")
    if existing:
        old = existing["block"]
        if text.count(old) != 1:
            raise RuntimeError(
                f"Spying Eye block was modified in {path}. Check it before retrying."
            )
        text = text.replace(old, "", 1)
    if BEGIN in text or END in text:
        raise RuntimeError(f"Unexpected Spying Eye markers in {path}.")
    if remove:
        if not text and existing["created"]:
            path.unlink()
        else:
            replace_file(path, bom + text.encode("utf8"), mode)
        manifest.unlink()
        print(
            "Original fastfetch restored for new terminals. Saved color and app files retained."
        )
        return
    if not existing and shell == "fish" and before:
        raise RuntimeError(f"File already in use: {path}")
    frozen = getattr(sys, "frozen", False)
    src = Path(sys.executable if frozen else __file__).resolve()
    content = src.read_bytes()
    digest = hashlib.sha256(content).hexdigest()[:16]
    target = (
        ROOT
        / "bin"
        / (
            "eye-"
            + digest
            + (".exe" if frozen and os.name == "nt" else "" if frozen else ".py")
        )
    )
    if not target.exists() or target.read_bytes() != content:
        replace_file(target, content, 0o700)
    newline = "\r\n" if shell == "powershell" and "\r\n" in text else "\n"
    block = hook(shell, target).replace("\n", newline)
    # Keep a shebang first. Install before any existing bare fastfetch call.
    index = text.find("\n") + 1 if text.startswith("#!") else 0
    updated = text[:index] + block + text[index:]
    if os.name != "nt" and shell != "powershell" and shutil.which(shell):
        check = run_external([shell, "-n"], input=block, text=True, capture_output=True)
        if check.returncode:
            raise RuntimeError(check.stderr)
    created = existing["created"] if existing else not path.exists()
    if not created and not existing:
        backup = ROOT / ("profile-" + hashlib.sha256(before).hexdigest()[:16] + ".bak")
        if not backup.exists():
            replace_file(backup, before, 0o600)
    if (path.read_bytes() if path.exists() else b"") != before:
        raise RuntimeError("Your shell profile changed during installation. Run again.")
    record = {"shell": shell, "profile": str(path), "block": block, "created": created}
    replace_file(path, bom + updated.encode("utf8"), mode)
    try:
        replace_file(manifest, json.dumps(record).encode("utf8"), 0o600)
    except OSError:
        replace_file(path, before, mode)
        raise
    print(f"Installed in {path}. Open a new {shell} terminal and type fastfetch.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--color", type=parse_color, help="preset number, name or RGB hex"
    )
    parser.add_argument("--choose", action="store_true", help="reopen the color picker")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--shell",
        action="store_true",
        help="Linux: keep a shell below the eye using tmux",
    )
    mode.add_argument("--panel", action="store_true", help=argparse.SUPPRESS)
    mode.add_argument(
        "--static", action="store_true", help="print Fastfetch once and return"
    )
    mode.add_argument(
        "--export",
        action="store_true",
        help="save the colored logo for Fastfetch file-raw",
    )
    mode.add_argument(
        "--preview",
        action="store_true",
        help="live view without installing a shell function",
    )
    mode.add_argument(
        "--uninstall",
        action="store_true",
        help="restore the original fastfetch command",
    )
    mode.add_argument("--run", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.uninstall:
        setup(remove=True)
        return
    if os.name == "nt":
        import ctypes

        k = ctypes.windll.kernel32
        k.GetStdHandle.restype = ctypes.c_void_p
        handle = ctypes.c_void_p(k.GetStdHandle(-11))
        value = ctypes.c_uint()
        if k.GetConsoleMode(handle, ctypes.byref(value)):
            k.SetConsoleMode(handle, value.value | 4)
    interactive = sys.stdin.isatty() and sys.stdout.isatty()
    installing = interactive and not (
        args.run
        or args.preview
        or args.panel
        or args.shell
        or args.static
        or args.export
    )
    if installing:
        record = ROOT / "installation.json"
        path = (
            json.loads(record.read_text(encoding="utf8"))["profile"]
            if record.exists()
            else profile()[1]
        )
        print("Choose a color to install live fastfetch for your account.")
        print("Shell profile:", path)
        print("Ctrl+C cancels. Use --preview to try it without changing the profile.")
    code = args.color or saved()
    if (
        interactive
        and (not code or args.choose or (installing and not args.color))
        and not args.panel
    ):
        code = picker(code)
    code = code or PRESETS["Ice blue"]
    if not args.panel and saved() != code and (interactive or args.color):
        remember(code)
    if installing:
        setup()
    if args.run and os.getenv("TMUX") and os.getenv("SPYING_EYE_SESSION"):
        # A new interactive shell sources its profile again. Its eye is already visible.
        return
    if interactive and (args.run or installing):
        if (
            os.name != "nt"
            and not os.getenv("TMUX")
            and shutil.which("tmux")
            and os.get_terminal_size().lines >= 8
        ):
            if split(code) == 0:
                return
        # Never take over the keyboard when a split is not available.
        args.static = True
        if installing:
            print(
                "Static mode. For a live shell use Linux with tmux outside an existing session. Use --preview for the interactive view."
            )
    if args.export or args.static or not interactive:
        logo = "\n".join(eye(35, 11, 0, 0, 1, palette(code)))
        if args.export:
            ROOT.mkdir(parents=True, exist_ok=True)
            path = ROOT / "eye.txt"
            path.write_bytes((logo + "\n").encode("utf8"))
            print(path)
        elif shutil.which("fastfetch"):
            return run_external(["fastfetch", "--data-raw", logo]).returncode
        else:
            print(logo)
        return
    if args.shell:
        if os.getenv("TMUX"):
            return
        if (
            os.name != "nt"
            and shutil.which("tmux")
            and os.get_terminal_size().lines >= 8
        ):
            return split(code)
        print("Shell mode needs Linux, tmux and 8 terminal rows.", file=sys.stderr)
        return 1
    for sig in ("SIGTERM", "SIGHUP", "SIGTSTP"):
        if hasattr(signal, sig):
            signal.signal(getattr(signal, sig), stop)
    info = info_lines(native=not args.panel or os.get_terminal_size().lines >= 11)
    while live(info, code, args.panel) == "color":
        code = picker(code)
        remember(code)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError) as e:
        sys.exit(f"Spying Eye: {e}")
    except (KeyboardInterrupt, EOFError):
        pass
