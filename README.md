# Spying Eye

**2.5.0 · Multi-eye layouts and Upper Moons**

**[Linux x64](https://github.com/Adam-H011/Spying_Eye/releases/latest/download/Spying-Eye-Linux-x64)** · **[Windows x64](https://github.com/Adam-H011/Spying_Eye/releases/latest/download/Spying-Eye-Windows-x64.exe)** · **[Python](https://github.com/Adam-H011/Spying_Eye/releases/latest/download/spying-eye.pyz)**

Move the mouse to look around. Click to blink. On Linux with tmux, type in the shell below the eye while it follows the pointer in the upper pane.

![Six eyes following a simulated pointer and blinking, drawn with the actual renderer](preview.gif)

[All 43 themes](docs/GALLERY.md) · [Large ASCII renders](docs/detail.png) · [HD gallery](docs/hd-large.png) · [Measurements and compatibility](docs/VALIDATION.md)

## Quick install

**Linux** needs Bash, curl, OpenSSL and sha256sum. The installer uses the x64 build on glibc x86-64 hosts and the Python bundle on other architectures. Python 3.9+ is required for the bundle.

```bash
curl -fsSL https://raw.githubusercontent.com/Adam-H011/Spying_Eye/main/install.sh | bash
```

**Windows PowerShell** uses the x64 executable or the Python bundle on other architectures. Windows installation is experimental.

```powershell
irm https://raw.githubusercontent.com/Adam-H011/Spying_Eye/main/install.ps1 | iex
```

Piping a script runs the current contents of main. To inspect first, [read install.sh](install.sh) or [install.ps1](install.ps1), download that file and run `bash install.sh` or `.\install.ps1` from its directory. Both check the signed checksum list before running an artifact. The bootstrap script itself is your initial trust decision. For unattended setup, use `bash install.sh --non-interactive` or `.\install.ps1 -NonInteractive`. This writes the managed hook using defaults or saved preferences.

Choose a theme, press **S**, open a new terminal and type `fastfetch`. Use `spying-eye update` for upgrades and `spying-eye uninstall` to remove the hook. [Watch a temporary Linux installation](docs/install.gif).

## Eye Layout

![Single, dual, asymmetric and Upper Moon terminal animations](docs/layouts.gif)

Open `spying-eye config` → **Eye Layout**. Press Enter to cycle choices. Press S to save or Q to discard. Single remains the default. Dual uses one theme. Asymmetric lets you choose the two themes and colors separately. Character uses a theme's arrangement, with a pair as the fallback. Kokushibo supports three pairs or a single pair.

```bash
spying-eye preview --theme observer --layout dual
spying-eye preview --layout asymmetric --left sharingan --right rinnegan
spying-eye preview --theme doma --layout dual --hd
spying-eye preview --theme kokushibo --layout six --large --hd
spying-eye theme kokushibo --layout six --hd
spying-eye layout asymmetric --left observer --right cybernetic --left-color 43dbff --right-color ff3344
spying-eye layout dual --spacing 5 --independent-blinks --stagger-pulse
spying-eye layout single
```

Preview leaves preferences untouched. The two synchronization switches are independent. Spacing is 0 for automatic or 1–16 columns. All eyes use one playback stream. Gaze is calculated from each eye's position. Small windows temporarily reduce six eyes to two or one. Allow at least 45×15 cells for the eye area alone, plus space for Fastfetch and the shell. Try a wider terminal and `--large --hd` if the brush strokes merge. [View all six Upper Moons](docs/upper-moons.png) and [watch their layout demo](docs/layouts.gif).

## David Martinez

![David looks around, briefly glitches and blinks in ASCII and HD](docs/david.gif)

The brown eye follows your pointer. About six seconds in, the lid opens wide, the pupil contracts and green afterimages flicker behind it. At normal speed the effect lasts 2.8 seconds and repeats every 16 seconds. **Animation → Current theme FX** turns it off. Click to blink at any time.

Try `spying-eye preview --theme david --hd --large`. Save with `spying-eye theme david --hd` and run `fastfetch`. Use `spying-eye theme david --ascii` to return to text.

ASCII is the default. **Performance → Anime HD blocks** adds finer detail to all 36 anime eyes. HD needs a UTF-8 terminal, a font with quadrant blocks and true color. It uses foreground and background colors inside the eye and leaves the space around it transparent. Classic and Sci-Fi keep their original rendering.

## Pulse Mode

[Watch with sound](docs/pulse.webm) · [Setup, controls, privacy and benchmarks](docs/PULSE.md)

Spying Eye reacts to system playback on all 43 eyes. **Pulse is on by default.** It processes playback locally in memory. Use `spying-eye pulse off` to disable it permanently or `spying-eye pulse config` to adjust the response. Reduced motion disables capture. Use `spying-eye update` for future upgrades.

## Try from source

Download and extract this branch, then open a terminal in the directory containing `eye.py`. Keep the `spying_eye` package alongside it. Python 3.9+ is the target. The core uses the standard library. Playback support uses optional system tools on Linux or PyAudioWPatch on Windows.

```sh
python3 eye.py preview --theme predator
```

Press **Q** or **Enter** to leave. **C** opens settings. Preview alone leaves your profile and preferences untouched. For a live Linux panel without installing, try `python3 eye.py --shell` outside tmux.

## Install for your account

Choose **one** of these methods. Run the download to choose a theme and color. Add `--preview` to try it first.

| Format | Start in an interactive terminal |
| --- | --- |
| Extracted source | `python3 eye.py` |
| Single Python download | `python3 spying-eye.pyz` |
| Linux x64 executable | `chmod +x Spying-Eye-Linux-x64` then `./Spying-Eye-Linux-x64` |
| Windows x64 executable, experimental | In PowerShell run `.\Spying-Eye-Windows-x64.exe`. |

1. Check the profile path shown by the installer. Use **↑ / ↓** or **K / J** to browse a collection. Press **Enter** to select an eye.
2. Open **Color** for eight presets or enter six hex digits such as `43dbff`. Choose **Theme default** to remove a color override.
3. Press **S** to save and install. **Esc** goes back and **Q** cancels the menu. Open a new terminal and run **`fastfetch`**.

A pre-existing bare `fastfetch` call at startup now invokes the eye automatically. The installer does not add an automatic startup call. It backs up an existing profile and adds a marked block containing two shell functions. It leaves your Fastfetch binary and configuration alone. No root access is needed for setup.

### Keep typing

With tmux and at least eight rows, running plain `fastfetch` outside tmux on Linux starts a **new interactive shell in your current directory**. The lower pane keeps keyboard focus during mouse clicks in the upper pane. Use `exit` to return to the previous shell. Unsaved state such as local shell variables may differ in the new shell. The panel checks for saved settings changes every second.

The standard 35×11 view uses Fastfetch's logo position when available. Custom sizes and small panes can reflow or shorten system information. Supplying arguments or redirecting the command passes through to the installed Fastfetch program. Use `command fastfetch` on Linux or `fastfetch.exe` in PowerShell to bypass the integration.

Without tmux, in an unrelated tmux session, in a short terminal or on native Windows, the normal command prints a static eye and returns the prompt. Use `spying-eye preview` for standalone animation. A second plain call inside Spying Eye's own tmux session is ignored to prevent nesting.

## Themes

![The complete set of centered 35 by 11 renders](docs/gallery.png)

- **Classic** includes the original ice-blue Observer, Predator's slit pupil, Void's distorted light ring and Phantom's pale haze.
- **Sci-Fi** includes Cybernetic's mechanical shutter, Glitch's brief color offsets and Retro's green scanlines.
- **Naruto** includes the three Sharingan stages, six Mangekyō designs, two Eternal variants, Rinnegan, Sasuke's six-tomoe variant, Kurama and Byakugan.
- **Cyberpunk: Edgerunners** includes Rebecca, Lucy, David Martinez, Faraday and Adam Smasher.
- **Demon Slayer, Jujutsu Kaisen, Code Geass and Tokyo Ghoul** include Kokushibo, Dōma, Akaza, Hantengu, Gyutaro, Daki, Gojo, Lelouch, Kaneki and the original Kakugan.
- **Oshi no Ko** includes Ai, Aqua and Ruby, plus dark variants for Aqua and Ruby. The original Dark Star remains under Star Eyes.

Try `spying-eye preview --theme kokushibo --large` to see finer markings or `spying-eye theme rebecca` to save Rebecca. [Watch six eyes respond to a synthetic beat](docs/pulse.webm).

The eye geometry and motion are generated by Spying Eye. Third-party names and designs belong to their respective owners. The fan studies are unofficial and imply no endorsement or permission to distribute third-party material. The application contains no anime images.

## Commands

Use these after setup in a new terminal. Before setup, substitute `python3 eye.py` or the downloaded launcher for `spying-eye`.

| Command | Result |
| --- | --- |
| `spying-eye themes` or `--list-themes` | Show IDs, groups and descriptions |
| `spying-eye preview --theme sharingan --large` | Try the 69×21 three-tomoe view, space permitting |
| `spying-eye --preview --theme cybernetic --reduced-motion` | Try the mechanical eye with automatic motion suppressed |
| `spying-eye theme rinnegan` or `spying-eye --theme rinnegan` | Save the new theme without reinstalling |
| `spying-eye theme observer --color '#43dbff'` | Select Observer and save its color |
| `spying-eye config`, `--choose` or `--choose-theme` | Open settings without changing the shell setup |
| `spying-eye --static` | Print once |
| `spying-eye --export` | Save the ANSI logo to eye.txt and print the path |
| `spying-eye --shell` | Request the live Linux split explicitly |
| `spying-eye doctor` | Check terminal, tools, profile and preferences without changing them |
| `spying-eye reset` | Immediately restore default preferences |
| `spying-eye --uninstall` | Remove the managed shell block |

Using `--color crimson` by itself follows the original setup path and installs in an interactive terminal. Use `--preview --color crimson` to try it temporarily.

## Preferences

Open **Animation** for tracking, blinks, speed, sleep and effects. **Performance** includes size, cell aspect ratio, quality, FPS, reduced motion and optional local reactions. Reduced motion retains manual tracking and click-to-blink. Small or basic terminals get a text selector.

Settings live in `$XDG_CONFIG_HOME/spying-eye/settings.json` (normally `~/.config/spying-eye/settings.json`) or `%APPDATA%\spying-eye\settings.json`. Legacy `color.json` is read as Observer's override until the first save. Writes use atomic replacement. Invalid fields fall back to defaults and the previous damaged file is backed up on save.

```json
{
  "version": 2,
  "theme": "observer",
  "layout": "asymmetric", "character": "automatic",
  "left": "observer", "right": "cybernetic",
  "left_color": "43dbff", "right_color": "ff3344",
  "spacing": 0, "sync_blink": true, "sync_pulse": true,
  "colors": {"observer": "43dbff"},
  "width": 35, "height": 11, "aspect": 2.0,
  "speed": 1.0, "sensitivity": 1.0, "sleep": 90,
  "fps": 30, "quality": "auto", "hd": false, "reduced": false,
  "effects": true, "theme_effects": {"glitch": false},
  "reactions": false
}
```

Variants have their own IDs. Omitted fields use [defaults](spying_eye/config.py). Quality accepts `auto`, `high` and `eco`. FPS ranges from 5 to 60. Sleep is in seconds of pointer inactivity, with zero disabling sleep. Boolean switches include `tracking`, `blink`, `double`, `idle`, `glances`, `dilation`, `reflection` and `rotation`.

Local reactions are off by default. On Linux the live view can read CPU, available memory and discharging battery status at most once every five seconds. Missing sensors are skipped. Reactions never rewrite colors. No telemetry or background service is required.

## Updates and removal

Once installed, run **`spying-eye update`**. Launch Spying Eye again to use the new version. No uninstall or administrator permissions are needed.

**Coming from 2.3.0 or earlier?** Those versions do not have the update command. Download the first signed updater-enabled release (2.4.0 or newer) in your existing format. Run one command below from the download directory, then reopen your terminal once. This replaces the managed hook while preserving your settings.

| Download | One-time migration |
| --- | --- |
| Linux x64 | `chmod +x Spying-Eye-Linux-x64 && ./Spying-Eye-Linux-x64 install` |
| Windows x64 | `.\Spying-Eye-Windows-x64.exe install` |
| Python | `python3 spying-eye.pyz install` |

| Command | Result |
| --- | --- |
| `spying-eye --version` | Print the active version |
| `spying-eye update --check` | Check for a stable upgrade without installing |
| `spying-eye update` | Verify and install an available upgrade |
| `spying-eye update --auto` | Enable unattended installation during daily checks |
| `spying-eye update --no-auto` | Return to notifications only |
| `spying-eye update --rollback` | Restore the previous executable offline and turn off automatic installation |

By default, the first interactive launch after 24 hours starts a short-lived check of GitHub Releases. It never waits for the network. There is no service running between launches. A new version produces one notice on a subsequent interactive launch. Offline checks fail quietly. Use `--check` for immediate diagnostics. Only stable releases are supported.

The installer keeps the original launcher and the previous executable under the settings directory. Verified updates switch a local activation record, leaving your shell profile, colors, theme, Pulse and Fastfetch preferences alone. Existing sessions continue running their current version. Rollback changes the executable only. Keep the Python interpreter available for a Python installation. For package-managed copies, use your package manager.

Updates require a signed checksum list and a matching SHA-256 digest. The initial download establishes trust. Use official release assets from this repository. Builds without a pinned verification key reject upgrades. See [release signing](docs/UPDATES.md).

Run `spying-eye uninstall` and open a fresh terminal to restore normal Fastfetch. This keeps preferences, backups and installed copies under the settings directory. Bash uses `~/.bashrc`, Zsh uses `.zshrc` under `ZDOTDIR` or home, and Fish uses its `conf.d/spying-eye.fish`. Windows targets the current user's all-hosts PowerShell profile, preferring pwsh.

## Compatibility and troubleshooting

- **Fedora x64** was exercised with Bash, Fish, Fastfetch and tmux. CachyOS, Zorin OS, Zsh and Windows desktop interaction still need direct testing. Try the Python bundle if the Linux binary requires newer system libraries.
- **No movement?** Use a true-color terminal with mouse reporting, move inside the upper pane and check tracking in Animation. Use `spying-eye doctor` to check for tmux and Fastfetch. Without Fastfetch, a small OS summary is available in the live view.
- **Missing details?** Enlarge the terminal. Try at least 80 columns for the default view or 160 columns and 25 rows for a large standalone preview. Adjust cell aspect for your font.
- **Wrong command?** Check `type fastfetch` or `Get-Command fastfetch`. A later alias, disabled profile or absolute path can bypass a shell function. Setup stops if its managed block has been edited.
- **Performance** on the tested Fedora host averaged 0.196 ms to draw a centered Observer frame. The short active test used 1.2% of one logical CPU. Idle animations have a measurable cost. See the [full test conditions](docs/VALIDATION.md).

## Contributing

Start with the [theme guide](docs/GALLERY.md#adding-a-theme) and [validation commands](docs/VALIDATION.md). Include small and large renders, interaction checks and a note on terminal and font. Keep the runtime dependency-free. Contribute original artwork and code, and leave private reference images out of Git and build inputs.

## Rights and distribution

The repository does not specify a software license. Public availability alone does not grant a general license to redistribute the software. Character names and visual motifs belong to their respective owners. Animation timing, cursor tracking and audio reactions are original interpretations. The supplied reference images are excluded. No third-party character license or endorsement has been established. Review rights before redistribution or promotion. See [GitHub’s licensing guide](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository) and the [US Copyright Office’s derivative works guidance](https://www.copyright.gov/circs/circ14.pdf).
