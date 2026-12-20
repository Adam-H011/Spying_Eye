# Third-party notices

The standalone downloads include runtime components. Use `spying-eye --notices` in the native application to read the bundled terms. The Python zip application uses your interpreter. Versions of system libraries can vary by build host.

| Component | Use and terms |
| --- | --- |
| [CPython](https://docs.python.org/3/license.html) | Native interpreter and standard library. [PSF and historical terms](licenses/Python.txt). The project packages the runtime without intentional interpreter modifications. |
| [PyInstaller](https://pyinstaller.org/en/stable/license.html) | Bootloader and packaging. [GPL with a distribution exception](licenses/PyInstaller.txt). This exception does not cover all dependencies. |
| [OpenSSL](https://openssl-library.org/source/license/) | TLS and hashing. [Apache 2.0](licenses/OpenSSL.txt). Copyright The OpenSSL Project Authors. |
| [libffi](licenses/libffi.txt), [zlib](licenses/zlib.txt), [bzip2](licenses/bzip2.txt) | Foreign function and compression libraries. See linked permissive license texts. |
| [liblzma](https://tukaani.org/xz/) | Compression. Upstream has historically identified the core as public domain or 0BSD depending on version. Check the exact build before redistribution. |
| [PyAudioWPatch](licenses/PyAudioWPatch.txt) | Windows playback monitoring. Copyright 2022 S0D3S, Apache 2.0. [Apache terms](licenses/OpenSSL.txt). Based on [PyAudio](licenses/PyAudio.txt). |
| [PortAudio](licenses/PortAudio.txt) | Windows audio backend. Copyright Ross Bencina and Phil Burk. See linked permissive terms. |
| [Microsoft runtime](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files) | Starting with 2.5.1, the Windows package relies on the system Universal CRT and separately installed Microsoft Visual C++ v14 x64 runtime. |

Fastfetch, tmux, Bash, Fish, Zsh, PowerShell, curl and PulseAudio or PipeWire tools are separate user installations. Pillow, FFmpeg and development tools are not application dependencies. Media and fonts require their own rights review.

## Artwork

Spying Eye is an unofficial project. Naruto, Demon Slayer, Jujutsu Kaisen, Code Geass, Tokyo Ghoul, Oshi no Ko and Cyberpunk: Edgerunners names and character designs belong to their respective owners. Terminal renditions, previews and the use of those names have not been cleared for redistribution. The original source images are not distributed. No project code license conveys third-party artwork rights.
