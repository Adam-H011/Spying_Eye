#!/usr/bin/env python3
"""Spying Eye • terminal eyes for Fastfetch."""

import argparse
import json
import os
import shutil
import signal
import sys
from pathlib import Path

from spying_eye import VERSION, update
from spying_eye.bundle import portable
from spying_eye.colors import PRESETS, parse_color
from spying_eye.config import ROOT, default_color, defaults, read, save
from spying_eye.engine import live
from spying_eye.integration import (
    LOGO_MARK,
    info_lines,
    logo_layout,
    run_external,
    split,
)
from spying_eye.layouts import LAYOUTS, bounds
from spying_eye.motion import Frame
from spying_eye.observer import eye, palette
from spying_eye.playback import ERRORS, devices, status
from spying_eye.registry import THEMES
from spying_eye.render import render
from spying_eye.terminal import ESC, SGR, fit, stop
from spying_eye.ui import selector

__all__ = [
    "ESC",
    "LOGO_MARK",
    "PRESETS",
    "SGR",
    "entry",
    "eye",
    "fit",
    "logo_layout",
    "palette",
]

SETTINGS = ROOT / "color.json"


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
    interpreter = Path(sys.executable)
    if os.name == "nt" and interpreter.name == "Spying-Eye.exe":
        interpreter = interpreter.with_name("python.exe")
    cmd = ([str(target)] if frozen else [str(interpreter), str(target)]) + ["--run"]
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
    launcher = run.rsplit(" ", 1)[0]
    if shell == "powershell":
        body += f"\nfunction global:spying-eye {{ {launcher} @args }}"
    elif shell == "fish":
        body += f"\nfunction spying-eye\n    {launcher} $argv\nend"
    else:
        body += f'\nfunction spying-eye {{ {launcher} "$@"; }}'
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
    content = Path(sys.executable).read_bytes() if frozen else portable()
    digest = hashlib.sha256(content).hexdigest()[:16]
    target = (
        ROOT
        / "bin"
        / (
            "eye-"
            + digest
            + (".exe" if frozen and os.name == "nt" else "" if frozen else ".pyz")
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
    # A manual bootstrap can change the launcher name. Carry over only
    # check preferences, never pointers to another binary format.
    if existing and existing.get("launcher") and existing["launcher"] != target.name:
        old_path = ROOT / (Path(existing["launcher"]).name + ".updates.json")
        new_path = ROOT / (target.name + ".updates.json")
        if old_path.is_file() and not new_path.exists():
            old_state = json.loads(old_path.read_bytes())
            prefs = {
                k: old_state[k] for k in ("auto", "last", "notified") if k in old_state
            }
            replace_file(new_path, json.dumps(prefs).encode(), 0o600)
    record = {
        "launcher": target.name,
        "shell": shell,
        "profile": str(path),
        "block": block,
        "created": created,
    }
    replace_file(path, bom + updated.encode("utf8"), mode)
    try:
        replace_file(manifest, json.dumps(record).encode("utf8"), 0o600)
    except OSError:
        replace_file(path, before, mode)
        raise
    print(f"Installed in {path}. Open a new {shell} terminal and type fastfetch.")


def doctor(c, issues):
    print(f"Spying Eye {VERSION} · diagnostics")
    print(status(c))
    print(
        "Terminal",
        os.getenv("TERM", "unknown"),
        "TTY",
        sys.stdout.isatty(),
        "Color",
        os.getenv("COLORTERM", "unknown"),
        shutil.get_terminal_size(),
    )
    for app in ("fastfetch", "tmux"):
        print(app, shutil.which(app) or "missing")
    print("Settings", ROOT, " | ".join(issues) or "OK", c["theme"])
    manifest = ROOT / "installation.json"
    if not manifest.exists():
        print("Shell integration absent")
        return
    try:
        record = json.loads(manifest.read_text(encoding="utf8"))
        path = Path(record["profile"])
        ok = path.read_bytes().decode("utf-8-sig").count(record["block"]) == 1
        print("Profile", path, "OK" if ok else "changed or duplicate marker")
        print(
            "Installed app",
            "OK"
            if any(f.name in record["block"] for f in (ROOT / "bin").glob("eye-*"))
            else "missing",
        )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print("Shell integration needs attention", exc)


def main():
    if sys.argv[1:] == ["--notices"]:
        if not sys.stdout.isatty() and hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        folder = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
        index = folder / "THIRD_PARTY_NOTICES.md"
        if index.is_file():
            for text in [
                folder / "LICENSE",
                index,
                *sorted((folder / "licenses").glob("*.txt")),
            ]:
                print(text.read_text(encoding="utf8", errors="replace"))
        else:
            print(
                "https://github.com/Adam-H011/Spying_Eye/blob/main/THIRD_PARTY_NOTICES.md"
            )
        return
    if sys.argv[1:] == ["--probe-version"]:
        print(f"Spying Eye {VERSION}")
        return
    if sys.argv[1:2] == ["update"]:
        cli = argparse.ArgumentParser(prog="spying-eye update")
        group = cli.add_mutually_exclusive_group()
        for flag, description in {
            "check": "Check for a stable release without installing",
            "auto": "Enable unattended installs on daily checks",
            "no-auto": "Keep daily checks but disable unattended installs",
            "rollback": "Restore the previous install and disable unattended installs",
            "worker": argparse.SUPPRESS,
        }.items():
            group.add_argument(
                "--" + flag,
                dest="mode",
                action="store_const",
                const=flag,
                help=description,
            )
        return update.dispatch(ROOT, cli.parse_args(sys.argv[2:]).mode or "install")
    update.dispatch(
        ROOT,
        notify=sys.stderr.isatty()
        and not any(
            arg in sys.argv
            for arg in (
                "--panel",
                "--export",
                "--version",
                "--uninstall",
                "uninstall",
                "--help",
                "-h",
            )
        ),
    )
    parser = argparse.ArgumentParser(
        description=__doc__, epilog="Run spying-eye update --help for update options."
    )
    parser.add_argument(
        "action",
        nargs="?",
        choices=[
            "layout",
            "pulse",
            "preview",
            "themes",
            "theme",
            "config",
            "doctor",
            "reset",
            "install",
            "uninstall",
        ],
    )
    parser.add_argument("name", nargs="?")
    audio = parser.add_mutually_exclusive_group()
    audio.add_argument("--pulse", action="store_true")
    audio.add_argument("--no-pulse", action="store_true")
    parser.add_argument("--theme", choices=THEMES)
    parser.add_argument("--color", type=parse_color)
    parser.add_argument("--choose", "--choose-theme", action="store_true")
    parser.add_argument("--list-themes", action="store_true")
    parser.add_argument("--reduced-motion", action="store_true")
    parser.add_argument("--layout", choices=LAYOUTS)
    for side in ("left", "right"):
        parser.add_argument("--" + side, choices=THEMES)
        parser.add_argument("--" + side + "-color", type=parse_color)
    parser.add_argument("--spacing", type=int, choices=range(17))
    parser.add_argument("--independent-blinks", action="store_true")
    parser.add_argument("--stagger-pulse", action="store_true")
    parser.add_argument("--large", action="store_true")
    parser.add_argument("--non-interactive", action="store_true")
    detail = parser.add_mutually_exclusive_group()
    detail.add_argument(
        "--hd", action="store_true", help="Use Unicode quadrants for anime themes"
    )
    detail.add_argument(
        "--ascii", action="store_true", help="Use the transparent ASCII renderer"
    )
    parser.add_argument("--version", action="version", version=f"Spying Eye {VERSION}")
    group = parser.add_mutually_exclusive_group()
    for key in ("preview", "shell", "static", "export", "uninstall", "panel", "run"):
        group.add_argument(
            "--" + key,
            action="store_true",
            help=argparse.SUPPRESS if key in ("run", "panel") else None,
        )
    args = parser.parse_args()
    if (args.no_pulse or args.pulse) and not (args.preview or args.action == "preview"):
        parser.error("Use --pulse or --no-pulse with preview, or pulse on/off to save")
    if args.list_themes or args.action == "themes":
        # Windows pipes may default to a code page without all theme names.
        if not sys.stdout.isatty() and hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        for t in THEMES.values():
            print(f"{t.key:16}  {' / '.join(t.group)}  ·  {t.name}  ·  {t.description}")
        return
    if args.uninstall or args.action == "uninstall":
        return setup(True)
    c, issues = read(ROOT)
    if args.hd or args.ascii:
        c["hd"] = args.hd
    pulse_config = False
    if args.action == "pulse":
        if args.name in ("on", "off"):
            c["pulse"] = args.name == "on"
            save(c, ROOT)
            print("Pulse", args.name)
            return
        if args.name == "sources":
            try:
                names, default = devices()
                for name in names:
                    print("*" if name == default else "-", name)
            except ERRORS as exc:
                print("Unavailable:", exc)
            return
        if args.name in (None, "status"):
            print(status(c))
            return
        if args.name != "config":
            parser.error("pulse on|off|status|sources|config")
        args.action, args.name, pulse_config = "config", None, True
    if args.action == "layout":
        if args.name not in LAYOUTS:
            parser.error("Choose single, dual, asymmetric, character or six")
        args.layout, args.name = args.name, None
    for field in ("layout", "left", "right", "left_color", "right_color", "spacing"):
        val = getattr(args, field)
        if val is not None:
            c[field] = val
    if args.independent_blinks:
        c["sync_blink"] = False
    if args.stagger_pulse:
        c["sync_pulse"] = False
    if args.layout == "six":
        if (args.theme or args.name or "kokushibo") != "kokushibo":
            parser.error("Six requires kokushibo")
        c["theme"] = "kokushibo"
    if args.name and args.name not in THEMES:
        parser.error("Unknown theme")
    if args.action == "doctor":
        return doctor(c, issues)
    if args.action == "reset":
        save(defaults(), ROOT)
        print("Default settings restored.")
        return
    if args.name and args.action != "theme":
        parser.error("Use theme ID or --theme ID")
    selected = args.theme or args.name
    if args.action == "theme" and not selected:
        parser.error("Expected a theme ID")
    if selected:
        c["theme"] = selected
        if c["layout"] == "six" and selected != "kokushibo":
            c["layout"] = "character"
    if args.color:
        c["colors"][c["theme"]] = args.color
    if (
        args.action in ("theme", "layout")
        or args.theme
        and not any(
            (
                args.action,
                args.panel,
                args.preview,
                args.static,
                args.export,
                args.shell,
                args.choose,
            )
        )
    ):
        save(c, ROOT)
        print("Selected", c["theme"])
        return
    interactive = sys.stdin.isatty() and sys.stdout.isatty()
    if args.run and os.getenv("TMUX") and os.getenv("SPYING_EYE_SESSION"):
        return
    for sig in ("SIGTERM", "SIGHUP", "SIGTSTP"):
        if hasattr(signal, sig):
            signal.signal(getattr(signal, sig), stop)
    args.preview |= args.action == "preview"
    configure = args.action == "config" or args.choose
    installing = interactive and not any(
        (
            configure,
            args.preview,
            args.run,
            args.panel,
            args.shell,
            args.static,
            args.export,
        )
    )
    if args.non_interactive:
        if args.action != "install":
            parser.error("--non-interactive requires install")
        return setup()
    if not interactive and (configure or args.action == "install"):
        parser.error("Open an interactive terminal")
    if (
        installing
        and args.action == "install"
        and (ROOT / "installation.json").exists()
        and not (args.color or selected)
    ):
        # Bootstrap an older managed hook without entering the selector or
        # rewriting any preferences. Normal updates never touch the profile.
        return setup()
    if installing:
        record = ROOT / "installation.json"
        path = (
            json.loads(record.read_text(encoding="utf8"))["profile"]
            if record.exists()
            else profile()[1]
        )
        print("Shell profile:", path, flush=True)
    if configure or (installing and not (args.color or selected)):
        c = selector(c, installing, pulse_config)
        if c is None:
            return
        save(c, ROOT)
        if configure and not args.preview:
            return
    elif not args.panel and (installing or args.color and not args.preview):
        save(c, ROOT)
    if installing:
        setup()
    if args.reduced_motion:
        c["reduced"] = True
    if args.large:
        c.update(width=69, height=21, quality="high")
    code = default_color(c)
    if interactive and (args.run or installing or args.shell):
        if (
            os.name != "nt"
            and not os.getenv("TMUX")
            and shutil.which("tmux")
            and os.get_terminal_size().lines >= 8
            and split(code, c["theme"], args.large, args.reduced_motion, c["hd"], c)
            == 0
        ):
            return
        if args.shell:
            print(
                "Start outside tmux on Linux with tmux installed and at least 8 rows.",
                file=sys.stderr,
            )
            return 1
        args.static = True
    if args.static or args.export or not interactive:
        w, h = c["width"], c["height"]
        if c["layout"] != "single":
            size = shutil.get_terminal_size()
            w, h = bounds(
                c,
                400 if args.export else max(1, size.columns - 32),
                100 if args.export else size.lines,
            )
        logo = "\n".join(render(w, h, Frame(), c))
        if args.export:
            ROOT.mkdir(exist_ok=True, parents=True)
            path = ROOT / "eye.txt"
            replace_file(path, (logo + "\n").encode(), 0o600)
            print(path)
        elif shutil.which("fastfetch"):
            if len(logo.encode()) > 27000:
                import tempfile

                with tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / "eye.txt"
                    path.write_bytes(logo.encode())
                    return run_external(
                        ["fastfetch", "--file-raw", str(path)]
                    ).returncode
            return run_external(["fastfetch", "--data-raw", logo]).returncode
        else:
            print(logo)
        return
    while True:
        native = (
            c["layout"] == "single"
            and c["width"] == 35
            and c["height"] == 11
            and (not args.panel or os.get_terminal_size().lines >= 11)
        )
        view = (
            dict(c, pulse=args.pulse)
            if args.preview and (args.pulse or args.no_pulse)
            else c
        )
        result = live(info_lines(native=native), view, args.panel)
        if result == "reload":
            continue
        if result != "config":
            return
        picked = selector(c)
        if picked is not None:
            c = picked
            save(c, ROOT)


def entry():
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError) as e:
        sys.exit(f"Spying Eye: {e}")
    except (KeyboardInterrupt, EOFError):
        pass


if __name__ == "__main__":
    entry()
