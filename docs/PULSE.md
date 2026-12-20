# Pulse Mode

[Watch the 12-second demo with sound](pulse.webm) · [All 43 eyes and commands](GALLERY.md)

Pulse is enabled by default on this branch, including upgrades where settings have no `pulse` field. Saving an explicit off preference keeps it off through installation and updates. Reduced motion, zero intensity and disabling Pulse for every visible theme also prevent capture. Resetting all settings intentionally restores defaults.

## Install or update

Run the [latest executable](https://github.com/Adam-H011/Spying_Eye/releases/latest), extract the source and run `python3 eye.py`, or run `python3 spying-eye.pyz` from the matching build. Save with S and open a new terminal. Pulse Mode requires version 2.1.0 or later. Use `fastfetch` with tmux on Linux for a live panel above your shell. Standalone preview works without installing. Static output never starts playback analysis.

```sh
spying-eye pulse status
spying-eye pulse sources
spying-eye pulse config
spying-eye pulse off
spying-eye pulse on
spying-eye preview --theme sharingan --large --pulse
spying-eye preview --theme cybernetic --no-pulse
spying-eye doctor
```

Replace `spying-eye` with `python3 eye.py` before installation. Preview switches apply to that preview only. Status and doctor check monitor discovery without opening a stream. Use Audio diagnostics inside Pulse Mode for the running preview's source or error. Tempo is estimated only after several consistent onsets. Zero indicates no reliable estimate.

In **Pulse Mode**, press Enter to change a setting, S to save or Q to cancel. Audio source cycles through Auto and detected outputs. Start with Balanced at 65%. Subtle reduces motion and Intense increases it. Bass, mid, treble, beat detection, automatic sensitivity and the current theme are enabled. Dynamic colors are off. Changing settings affects the menu preview immediately. Running tmux panels reload saved changes within about a second. Reopen other standalone previews to pick up changes.

## Playback only

- **Linux** uses PipeWire's PulseAudio compatibility service or PulseAudio with modern `pactl` and `parec`. If missing, install the client utilities through your distribution's package manager. Common package names are `pulseaudio-utils` on Fedora, Ubuntu and Zorin, and `libpulse` on Arch and CachyOS. Keep your existing audio server. A native PipeWire-only installation without Pulse compatibility is unsupported.
- **Windows** has an experimental WASAPI loopback backend. The Windows build workflow includes [PyAudioWPatch](https://github.com/s0d3s/PyAudioWPatch). For source or Python bundle installs use `py -m pip install PyAudioWPatch` in the same environment. Interactive playback on Windows remains unverified. The ordinary Windows shell display is static. Try standalone preview.
- **Privacy**. The live worker accepts only playback monitors or WASAPI loopback endpoints. It never requests a microphone. Anything routed to the selected output can influence the eye. Samples are processed in memory, discarded and never written or sent by Spying Eye. There is no separate installed service. On Linux a temporary parec process supplies the stream and exits with the view.
- **Troubleshooting**. Play audio on the selected output. Check that reduced motion is off, intensity is positive and the current theme is enabled. Automatic selection polls for a new default every three seconds and retries failed connections after five seconds. Choose Auto after disconnecting a manually selected device. Bluetooth changes and multi-channel Windows layouts require further testing. Missing tools, unsupported monitor metadata and silent playback leave normal animation available.

## How the eye reacts

`playback.py` handles output discovery, capture and cleanup on a worker thread. `analysis.py` applies two low-pass filters around 190 and 2400 Hz and measures the residual bands in 20 ms blocks. Adaptive gain, a noise gate, onset spacing and separate attack and release envelopes keep changes bounded. This is a rough onset estimator. Syncopation and mixed sources can produce ambiguous tempos. `reactive.py` combines normalized levels with the motion frame before rendering. Only the most recent immutable measurement is shared with the renderer.

Observer expands its pupil. Predator contracts its slit. Void and Cybernetic change rotational speed and ring size. Phantom fades more gently. Glitch offsets selected rows on strong hits. Retro brightens scanlines. The three Sharingan variants rotate as a unit. Rinnegan expands its rings, Byakugan uses a small light change and Kakugan brightens its veins. Dark Star brightens the violet rim in response to treble. These reactions are original effects. The expansion adds synchronized Mangekyō rotation, treble highlights on Gojo and the Hoshino eyes, and bass contraction on Kurama. The Edgerunners lenses use controlled color echoes, moving reflections and aperture changes. These animations are original to the terminal app. No reference images ship in the app.

## Local measurements

Fedora 45 x86-64, Intel Core Ultra 7 258V, Python 3.15.2, PipeWire 1.6.12. Observer at 35×11 in a 112×30 pseudo-terminal. The v2.0.0 baseline ran inside a restricted environment. The playback run used desktop audio access. Short runs have different launch and blink timing. Do not interpret small differences as stable speedups.

| Measurement | v2.0.0 | Pulse on |
|---|---:|---:|
| Median of five starts | 52.8 ms | 54.0 ms |
| Centered render, mean of 500 | 0.201 ms | 0.194 ms |
| Idle CPU / output | 0.4% / 7.69 KiB/s | 0.8% / 6.00 KiB/s |
| Pointer CPU / output | 1.4% / 49.57 KiB/s | 1.8% / 48.15 KiB/s |
| Synthetic playback CPU / output | unmeasured | 2.2% / 20.23 KiB/s |
| Peak resident memory | 18.54 MiB | 20.29 MiB |

CPU covers the Python process as a percentage of one logical core. The audio helper, player and terminal are excluded. Each activity window lasted five seconds. Playback used a synthetic bass pulse and 440 Hz tone. The baseline ended after pointer activity. Analysis alone averaged 0.004 ms per silent block and 0.055 ms per 120 Hz block over 5,000 blocks. Quiet 90, 850 and 5,500 Hz playback tests registered after 102, 66 and 77 ms respectively from player launch. These measurements stop at the analysis threshold. A separate test disabled idle movement, blinking and reflections. Three 300 ms bass tones produced changed ANSI rows after 59, 75 and 85 ms from player launch (median 75 ms). This includes startup of the player and excludes drawing by the terminal emulator.

Run `python3 -m unittest` and the checks in [Validation](VALIDATION.md). Rebuild the synthetic demo with Pillow, FFmpeg and `python3 tools/pulse_demo.py "$(fc-match -f '%{file}' monospace)"`. It feeds generated 120 BPM audio through the real analyzer and renderer with scripted mouse and blink events. The labels and meters are demo overlays.
