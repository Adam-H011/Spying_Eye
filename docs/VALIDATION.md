# Release validation · 2.5.1 candidate

These results cover Fedora 45 x86-64 and private GitHub Actions runs on Ubuntu 22.04 and Windows Server 2025. The last published artifacts tested were **2.5.0**.

## Compatibility and distribution

| Area | Evidence | Remaining limits |
| --- | --- | --- |
| Candidate | 60 tests passed with Python 3.11 and 3.15. Local Linux and Python packages report 2.5.1. A locally built wheel produced a portable zip app. | Python 3.9 is the source target and was not run. |
| Live terminal | 43 dual HD themes exercised through pseudo-terminals with motion, click, resize and terminal restoration. Settings, six-eye preview and typing under tmux were exercised separately. | Font rendering and desktop pointer routing vary. |
| Shell hooks | Temporary Bash, Fish and Zsh profiles passed syntax, invocation, layout change and removal. PowerShell 7 on Linux ran a generated hook and the bootstrap against local signed 2.5.0 files. Corrupted data was rejected. | The PowerShell test used the Python fallback and simulated download responses. Native installation was checked separately. Executable locking, desktop and WASAPI behavior remain untested. |
| Published release | GitHub [2.5.0 CI](https://github.com/Adam-H011/Spying_Eye/actions/runs/50069719603) passed on Ubuntu and Windows. The public tag, signed checksum list, all three file hashes and public installer files were checked. | The production tag workflow has not run for 2.5.1. |
| Upgrades | Published Linux and Python installations upgraded from 2.4.0 to 2.5.0 and rolled back offline. Settings and profiles matched. The older Linux build needed Fedora’s trust directory. The rebuilt local candidate queried GitHub without custom certificate variables. | No official 2.5.1 release or production signature exists. |
| Other distributions | No additional desktop distribution was available. Podman user namespace creation was denied. | CachyOS, Zorin OS, other Linux distributions and non-x64 hardware remain untested. |

### Windows build verification

Private build 50620486535 passed 60 tests on Ubuntu and 57 on Windows. Windows skipped the Bash bootstrap, Linux audio backend and Linux signing test. The native Windows executable passed package inspection, version comparison, theme count, HD export, PowerShell installation, command invocation, reinstall, settings preservation and uninstall. The runner had the Visual C++ runtime available. A clean Windows 11 desktop was not tested.

Cross-platform comparison found CRLF instead of LF in the Windows notices. Their text matched. The repository now specifies LF for packaged notices so both platforms can verify the same bytes.

### Six-eye HD and Pulse

Run `python3 tools/pulse_bench.py dist/spying-eye.pyz`. Three 90-frame trials per mode simulate a moving pointer at 30 FPS on a 73×27 Kokushibo layout. Each active trial feeds synthetic 16 kHz PCM in 20 ms blocks through the actual analyzer, reactions and renderer. CPU times exclude OS audio capture, terminal writes and the display. These are process measurements, not battery or whole-system numbers.

| Build | Pulse off, ms/frame | Pulse on, ms/frame | Analyzer alone, ms/frame | Peak process RSS |
| --- | ---: | ---: | ---: | ---: |
| Published 2.5.0 | 7.361 | 7.579 | 0.103 | 31.7 MiB |
| Candidate | 5.272 | 7.473 | 0.104 | 33.7 MiB |

The open-lid cache reduced CPU time by about 28% in the no-audio case. With Pulse on the difference was about 1.4%, too small to establish a reliable improvement. The candidate used an additional 2.201 ms per active frame versus its own quiet baseline, including changes to the eyelid that bypass the cache. At 30 FPS the CPU estimate is 15.8% of one core in the quiet test and 22.4% with Pulse. The rendered byte streams matched the published build by SHA-256 in both trials. The cache adds about 2 MiB to measured peak memory.

## Reproduction

Run from a checkout using disposable shell profiles. Live tests need Fastfetch and tmux.

```sh
python3 -m unittest
python3 -m spying_eye.bundle
python3 tools/check_ui.py python3 dist/spying-eye.pyz
python3 tools/check_themes.py python3 dist/spying-eye.pyz --layout dual --hd
python3 tools/check_shell.py python3 dist/spying-eye.pyz
python3 tools/pulse_bench.py dist/spying-eye.pyz
```

Use the exact native package command in [the workflow](../.github/workflows/build.yml) to include the code license and dependency notices. Run `python3 tools/check_package.py dist/Spying-Eye-Linux-x64` in the PyInstaller build environment. Follow the [release checklist](UPDATES.md).

## Historical 2.5.0 multi-eye benchmark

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
