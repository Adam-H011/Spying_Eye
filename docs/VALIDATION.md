# Spying Eye 2.5 · Validation

On Fedora x86-64, 54 unit and integration tests passed. Disposable profiles exercised installation, updates, rollback and removal. The Bash test uses an isolated signing key, simulated downloads and a real controlling terminal. Further pseudo-terminal checks exercised all 43 themes in dual HD, resize, click, keyboard controls, restoration and typing in tmux. Windows desktop and non-x64 hardware still require testing.

## Multi-eye benchmark

Run `python3 tools/layout_bench.py dist/spying-eye.pyz`. Each case runs in its own Python process for 45 moving frames with synthetic Pulse envelopes. Single uses 35×11, pairs 73×11 and six eyes 73×27. The asymmetric pair is Sharingan and Rinnegan. Other cases use Kokushibo. CPU and changed-row output are normalized to 30 FPS. Peak RSS includes Python. The results exclude capture, FFT, terminal rendering, cursor commands and tmux. Startup averages five cold-process `--version` calls with warm filesystem caches. The released v2.3 bundle averaged 66.3 ms and the development v2.5 bundle averaged 71.5 ms. These short runs measure one machine.

| Version and layout | Mean frame ms | CPU % of one core at 30 FPS | Peak MiB | KiB/s |
| --- | ---: | ---: | ---: | ---: |
| 2.3 single ASCII | 0.72 | 2.2 | 18.1 | 93.7 |
| 2.3 single HD | 1.97 | 5.9 | 19.8 | 213.7 |
| 2.5 single ASCII | 0.86 | 2.6 | 18.6 | 88.4 |
| 2.5 single HD | 2.17 | 6.5 | 20.4 | 208.7 |
| 2.5 dual ASCII | 1.81 | 5.4 | 18.7 | 174.9 |
| 2.5 dual HD | 4.25 | 12.7 | 21.5 | 422.4 |
| 2.5 asymmetric ASCII | 1.63 | 4.9 | 18.6 | 195.7 |
| 2.5 asymmetric HD | 3.34 | 10.0 | 19.8 | 398.3 |
| 2.5 six ASCII | 3.16 | 9.5 | 18.7 | 351.6 |
| 2.5 six HD | 8.24 | 24.7 | 25.2 | 866.6 |

## Historical v2.3 baseline


The Anime Expansion adds 24 procedural themes for a total of 38. The 38-test suite includes geometry checks for the eight Mangekyō masks under rotation, two sets of three tomoe, Hoshino star polarity, Rebecca's palette and the Edgerunners menu. The renderer and Pulse tests iterate across the registry. Tests cover David’s transition timing, blink, recovery, effect controls and HD output dimensions. Likeness still requires visual inspection.

See the [gallery](GALLERY.md) for compact rendering limits and [Pulse measurements](PULSE.md) for audio performance.

## Historical v2.0 baseline

## Architecture

| Area | Files and behavior |
| --- | --- |
| CLI and setup | eye.py handles flags, per-user installation, backup, update, diagnostics and uninstall. bundle.py packages source as a single Python zip app. |
| Theme library | registry.py provides IDs, groups, capabilities and defaults. patterns.py samples procedural materials. observer.py preserves the original eye. |
| Animation | motion.py produces time-based frames for tracking, blinks, drift, dilation, glances, sleep, wake and lens rotation. sensors.py samples optional Linux signals at five-second intervals. |
| Drawing | render.py caches geometry and pigments. portrait.py and blocks.py share anime materials for ASCII and HD. engine.py adapts frame rates, skips unchanged frames, writes changed rows and reads split mouse reports. |
| Terminal | terminal.py manages POSIX and Win32 input and restoration. integration.py calls Fastfetch and launches an isolated tmux session. |
| Settings | ui.py previews edits until save. config.py validates version 2 JSON, reads v1 color settings and uses atomic replacement. |

## Measurements

Fedora 45 x86-64, kernel 7.3.8-300.fc45.x86_64, Intel Core Ultra 7 258V, Python 3.15.2, Fastfetch 2.68.1 and tmux 3.8. Measurements use Python source in a 112×30 pseudo-terminal with a temporary home directory. These are short measurements on one machine.

| Version / eye | Start ms | Frame ms | Idle CPU | Active CPU | Idle KiB/s | Active KiB/s | Peak MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v1.1 | 47.4 | 0.205 | 0.0% | 2.0% | 0.00 | 105.31 | 17.37 |
| v2 Observer | 47.5 | 0.196 | 0.4% | 1.2% | 7.40 | 49.44 | 18.57 |
| v2 Predator | 52.5 | 0.160 | 0.2% | 1.8% | 22.20 | 83.14 | 18.66 |
| v2 Cybernetic | 38.1 | 0.226 | 0.6% | 1.2% | 42.57 | 116.41 | 18.71 |
| v2 Sharingan | 38.0 | 0.405 | 0.6% | 1.6% | 25.00 | 88.48 | 18.78 |

Startup is the median of five launches through enabling mouse reporting, including Fastfetch. Frame time averages 500 centered 35×11 draws using each theme's palette. The interactive benchmark uses an ice-blue override, five seconds without pointer activity and five seconds with 50 pointer events per second. CPU is process time as a percentage of one logical core. Peak memory is Linux VmHWM. Bytes include ANSI controls. Timing excludes terminal emulator drawing costs and the tmux shell. Idle activity varies with random blinks.

Observer wrote about 53% fewer bytes during active tracking. Its idle animation cost 0.4% CPU in this run and peak memory grew by about 1.2 MiB. Cybernetic wrote more than v1 under motion. Reduced motion and Eco are available for slower terminals. The original and new centered Observer ANSI captures have the same SHA-256 digest, `fa9403811edb92014b1e86f129298a4181f835f3967c62002a1ec8f121b4fdea`.

## Validation

- All six original tests passed before changes. All 21 tests passed on Python 3.11 and 3.15.2 after changes. Ruff passed.
- Rendering tests check 13 distinct frames, 17×5 through 94×30 grids, motion, blinking, transparency, menu consistency and a per-frame CPU budget. Animation tests cover fragmented input, double blinks, reduced motion, sleep and timing. Config tests cover migration, invalid data, sensor fallback and diagnostics.
- Both Linux x64 and Python bundles passed pseudo-terminal tests with all 13 themes. Checks covered large view, movement, a click, resize, clean exit and terminal mode restoration. Separate checks exercised settings cancellation, saving, hex input and SIGTERM.
- A real Bash shell, Fastfetch and tmux ran under a pseudo-terminal with a temporary profile. Custom module text stayed visible and a command typed across a mouse click ran below the eye. Both manual and startup invocation were exercised. A Fish session was also tested with theme switching and reset.
- A temporary v1.1 setup survived two upgrades with one managed block and its previous color. Uninstall preserved unrelated startup lines. Simulated profiles covered Bash, Zsh, Fish and PowerShell.
- The portable Windows x64 launcher was cross-built and its imports, CPython entry point and archive integrity checked. Windows console input, profile loading and actual execution still require a Windows machine. Native Windows uses a static shell view and a standalone animated preview.

## Reproduction

From the source directory on Linux with Fastfetch and tmux available, use the following commands. The interactive checks use temporary profiles.

```sh
python3 -m unittest -v
python3 -m spying_eye.bundle
python3 tools/check_ui.py python3 dist/spying-eye.pyz
python3 tools/check_themes.py python3 dist/spying-eye.pyz
python3 tools/check_shell.py python3 dist/spying-eye.pyz
python3 tools/benchmark.py observer predator cybernetic sharingan
```

For v1, run the new benchmark script by absolute path with argument `v1` from a copy of the old source. To regenerate the previews, install Pillow in a development environment and run `python3 tools/gallery.py "$(fc-match -f '%{file}' monospace)"` with a monospace TrueType font. Font selection affects raster previews.

Use PyInstaller 6.16.0 in an isolated build environment and run `python -m PyInstaller --onefile --console --name Spying-Eye eye.py` on the target OS. The workflow prepares native Linux and Windows builds. The separate portable Windows ZIP uses clang, llvm-dlltool and lld-link with `python3 tools/windows.py /path/to/python-3.14.8-embed-amd64.zip`. The builder checks the SHA-256 of the [official Python 3.14.8 runtime](https://www.python.org/downloads/release/python-3148/) and retains its license.

## Remaining work

1. Compare intricate eye inscriptions and iris contours on more terminal fonts and cell aspect ratios. The 35×11 layout necessarily simplifies them.
2. Review unofficial motifs for distribution. Reference files are private development materials, outside Git, builds and release outputs. Public sources include [the Edgerunners cast](https://www.cyberpunk.net/en/edgerunners), [Oshi no Ko character art](https://ichigoproduction.com/Season1/chara/) and [Demon Slayer portraits](https://kimetsu.com/anime/mugenjyohen_movie/character/). Community diagrams and secondary stills are insufficient to authenticate every variant.
3. Check a real Windows 11 terminal, PowerShell and Zsh, plus CachyOS, Zorin and older Linux libraries. Verify desktop pointer routing, custom module layouts and font readability. Short panels can show fewer system rows. Fine motifs lose detail at compact sizes.
4. Consider GPU, temperature and command-result signals only if justified. This build implements optional CPU, RAM and discharging battery responses. No shell command history is collected.
5. Review build results on the target platforms, signing, licensing and release checksums before tagging a release.
