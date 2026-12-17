import os
import platform
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

from .terminal import SGR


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


def split(code, theme="observer", large=False, reduced=False, hd=False, view=None):
    import secrets

    shell = os.getenv("SHELL") or "/bin/sh"
    if not os.path.isabs(shell) or not os.access(shell, os.X_OK):
        shell = "/bin/sh"
    cmd = [sys.executable]
    if not getattr(sys, "frozen", False):
        cmd.append(str(Path(sys.argv[0]).resolve()))
    height = min(18, max(4, os.get_terminal_size().lines * 2 // 5))
    flags = []
    if view and view["layout"] != "single":
        from .layouts import six

        if six(view):
            height = min(32, max(height, os.get_terminal_size().lines - 9))
        for k in ("layout", "left", "right", "left_color", "right_color", "spacing"):
            if view[k]:
                flags += ["--" + k.replace("_", "-"), str(view[k])]
        if not view["sync_blink"]:
            flags.append("--independent-blinks")
        if not view["sync_pulse"]:
            flags.append("--stagger-pulse")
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
        "--theme",
        theme,
        "--color",
        code,
        *(["--large"] if large else []),
        "--hd" if hd else "--ascii",
        *flags,
        *(["--reduced-motion"] if reduced else []),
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
