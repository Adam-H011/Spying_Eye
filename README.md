# Spying Eye

An interactive ASCII eye for Fastfetch that follows your mouse cursor in real time. Click to blink. Run the download once, pick an iris color, then use **`fastfetch`** in new terminals.

![Animated preview of the eye following a pointer and blinking in ice blue, crimson, amethyst and emerald](preview.gif)

## Download and run

**Type under the live eye.** On Linux with tmux, plain `fastfetch` opens a live panel above a working shell. No extra flag or keypress is needed. The prompt is a new interactive shell in the current directory. Type `exit` to close the panel and return to the original shell.

Install tmux once if missing. Fedora uses `sudo dnf install tmux`, CachyOS uses `sudo pacman -S tmux`, and Zorin OS uses `sudo apt install tmux`. Install Fastfetch separately if you want its system modules.

On Windows, without tmux, inside an unrelated tmux session, or in a terminal shorter than eight rows, the regular command prints a static eye and returns the prompt. Use `--preview` for a live standalone view on those systems.

| System | Download | Start |
| --- | --- | --- |
| Linux x64 | [Spying-Eye-Linux-x64](https://github.com/Adam-H011/Spying_Eye/releases/latest/download/Spying-Eye-Linux-x64) | Open a terminal in the download folder and use the command below. |
| Windows 11 x64 | [Spying-Eye-Windows-x64.exe](https://github.com/Adam-H011/Spying_Eye/releases/latest/download/Spying-Eye-Windows-x64.exe) | Open the executable. Windows Terminal is recommended. |
| Linux with Python 3.9+ | [eye.py](https://github.com/Adam-H011/Spying_Eye/releases/latest/download/eye.py) | Run `python3 eye.py`. No pip packages required. |

```sh
chmod +x Spying-Eye-Linux-x64
./Spying-Eye-Linux-x64
```

1. **Run the download** as your regular user. The installer shows which shell profile it will update. Use `--preview` to try the eye without installing.
2. **Choose a color** with **1–8** or enter a hex value such as `#ff3355`. Enter accepts the default. This installs the command for your account and starts the display.
3. **Open a new terminal** and type `fastfetch`. If your shell already runs a plain `fastfetch` command at startup, that call now opens the eye automatically.

Move the pointer in the upper panel and left-click to blink. Run the download again to change the color. In standalone preview mode, press **C** to recolor or **Q** to quit. Your choice persists. The download can be moved or deleted after setup.

The two executables include Python. The Windows build is unsigned. [Release notes and SHA-256 checksums](https://github.com/Adam-H011/Spying_Eye/releases/latest) are available for each download.

## Use it with Fastfetch

Spying Eye adds a small function named `fastfetch` to your user shell. It uses the original Fastfetch program for the system information and requests a temporary logo area for the animation. Your Fastfetch executable, configuration, module order, colors and other settings stay on disk unchanged. Very small terminals may clip output. Without Fastfetch you get basic OS and CPU details.

Commands with arguments, such as `fastfetch --version`, still invoke the original program. On Linux, `command fastfetch` bypasses the function. On Windows, use `fastfetch.exe`. Existing aliases or a later function definition can override the integration. Launchers that use an absolute executable path do not use shell functions.

### Options for the downloaded file

| Option | Effect |
| --- | --- |
| `--uninstall` | Remove the shell integration. Open a new terminal afterward. |
| `--preview` | Try the live view without changing your startup file. |
| `--choose` | Reopen the color picker on startup. |
| `--color crimson` | Save a preset or use a quoted hex value such as `--color '#00caff'`. |
| `--shell` | Keep the eye above an interactive Linux shell. Requires tmux. |
| `--static` | Print the colored eye once alongside Fastfetch and return to the prompt. |
| `--export` | Save a static ANSI logo and print its path. |

**To try the split shell without installing the function**, run:

```sh
./Spying-Eye-Linux-x64 --shell
```

Move and click in the upper pane. The lower pane keeps keyboard focus. Run this from outside tmux. If a startup file calls `fastfetch` again inside the panel session, Spying Eye skips that call to avoid nesting.
## What changes and how to undo it

Setup stores a local copy under the Spying Eye settings directory and adds one marked block to the current user's profile. It backs up an existing profile before editing. Bash uses `~/.bashrc`, Zsh uses `.zshrc` under `ZDOTDIR` or the home directory, and Fish uses `conf.d/spying-eye.fish`. On Windows, setup targets the current-user, all-hosts profile for PowerShell 7 if available, otherwise Windows PowerShell. Profile loading must be enabled. Command Prompt is not supported.

To restore the original command, run the same download with `--uninstall` and open a new terminal.

```sh
./Spying-Eye-Linux-x64 --uninstall
```

```powershell
.\Spying-Eye-Windows-x64.exe --uninstall
```

The uninstaller removes only its own block and keeps later edits. It leaves your color, backups and app copy in the settings directory. After uninstalling you can delete that directory.

## Compatibility

- **Fedora** was tested with a mouse-capable terminal and tmux. The x64 binary is built on Ubuntu 22.04 for modern glibc systems, including current CachyOS and Zorin OS. Those two distributions have not been tested directly.
- **Other Linux systems** including ARM, Alpine and older glibc systems can try the Python file. Use an interactive terminal supporting true color and SGR mouse reporting. A terminal at least 80 columns wide gives the system details more room.
- **Windows 11** support is experimental. The executable build and export were checked on a Windows runner. PowerShell integration and mouse input have not been tested on a Windows desktop. Mouse input needs an interactive Windows console. For split-shell mode, use the Linux version in WSL with tmux.
- If your terminal intercepts mouse events, try another terminal emulator or use `--static`. If Fastfetch is missing, install it from your distribution's packages or run the basic view.

Spying Eye saves the selected color in `$XDG_CONFIG_HOME/spying-eye/color.json` (normally `~/.config/spying-eye/color.json`) or `%APPDATA%\spying-eye\color.json`. The optional export goes in the same directory.

## Development

Run `python3 -m unittest -v` in the repository. The [build workflow](.github/workflows/build.yml) tests and bundles the Linux and Windows executables with PyInstaller.
