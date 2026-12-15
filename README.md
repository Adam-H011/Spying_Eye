# Spying Eye

An interactive ASCII eye for Fastfetch that follows your mouse cursor in real time. Click to blink. Pick an iris color once and Spying Eye remembers it.

![Animated preview of the eye following a pointer and blinking in ice blue, crimson, amethyst and emerald](preview.gif)

## Download and run

| System | Download | Start |
| --- | --- | --- |
| Linux x64 | [Spying-Eye-Linux-x64](https://github.com/Adam-H011/Spying_Eye/releases/latest/download/Spying-Eye-Linux-x64) | Open a terminal in the download folder and use the command below. |
| Windows 11 x64 | [Spying-Eye-Windows-x64.exe](https://github.com/Adam-H011/Spying_Eye/releases/latest/download/Spying-Eye-Windows-x64.exe) | Open the executable. Windows Terminal is recommended. |
| Linux with Python 3.9+ | [eye.py](https://github.com/Adam-H011/Spying_Eye/releases/latest/download/eye.py) | Run `python3 eye.py`. No pip packages required. |

```sh
chmod +x Spying-Eye-Linux-x64
./Spying-Eye-Linux-x64
```

On first launch, pick **1–8** or enter a color like **#ff3355**. Enter accepts the default. Move the pointer inside the terminal and left-click to blink. Press **C** to pick another color or **Q** to return to your shell.

The two executables include Python. The Windows build is unsigned. [Release notes and SHA-256 checksums](https://github.com/Adam-H011/Spying_Eye/releases/latest) are available for each download.

## Use it with Fastfetch

Launch Spying Eye instead of typing `fastfetch` when you want the live eye. It loads your existing Fastfetch modules and replaces the logo for this view only. The system details are a snapshot taken at startup. Without Fastfetch, the eye still works with basic OS and CPU details.

| Option | Effect |
| --- | --- |
| `--choose` | Reopen the color picker on startup. |
| `--color crimson` | Save a preset or use a quoted hex value such as `--color '#00caff'`. |
| `--shell` | Keep the eye above an interactive Linux shell. Requires tmux. |
| `--static` | Print the colored eye once alongside Fastfetch and return to the prompt. |
| `--export` | Save a static ANSI logo and print its path. |

**To keep typing under the live eye** on Linux, run:

```sh
./Spying-Eye-Linux-x64 --shell
```

Move and click in the upper pane. The lower pane keeps keyboard focus. Type `exit` in the lower shell to leave. Run this from outside tmux. Use `--choose` on your next launch to recolor the panel. No shell startup files are edited.

**To use the static eye with the ordinary Fastfetch command**, run `--export` and copy the printed path into the logo section of your Fastfetch configuration. Keep your other settings. Use forward slashes in a Windows JSON path.

```json
{
  "logo": {
    "type": "file-raw",
    "source": "/replace/with/the/printed/path/eye.txt"
  }
}
```

Repeat the export after changing colors. Static logos cannot respond to mouse events.

## Compatibility

- **Fedora** was tested with a mouse-capable terminal and tmux. The x64 binary is built on Ubuntu 22.04 for modern glibc systems, including current CachyOS and Zorin OS. Those two distributions have not been tested directly.
- **Other Linux systems** including ARM, Alpine and older glibc systems can try the Python file. Use an interactive terminal supporting true color and SGR mouse reporting. A terminal at least 80 columns wide gives the system details more room.
- **Windows 11** support is experimental. The executable build and export were checked on a Windows runner. Mouse input needs an interactive Windows console. For split-shell mode, use the Linux version in WSL with tmux.
- If your terminal intercepts mouse events, try another terminal emulator or use `--static`. If Fastfetch is missing, install it from your distribution's packages or run the basic view.

Spying Eye saves the selected color in `$XDG_CONFIG_HOME/spying-eye/color.json` (normally `~/.config/spying-eye/color.json`) or `%APPDATA%\spying-eye\color.json`. The optional export goes in the same directory. To uninstall, delete the download and the Spying Eye settings directory. Remove any logo reference you added manually first.

## Development

Run `python3 -m unittest -v` in the repository. The [build workflow](.github/workflows/build.yml) tests and bundles the Linux and Windows executables with PyInstaller.
