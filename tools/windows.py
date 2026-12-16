"""Cross-build a portable console ZIP with the official CPython x64 runtime."""

import hashlib
import subprocess
import sys
import zipfile
from pathlib import Path


def build(runtime):
    checksum = "a93abe456ab01bd96d7a085b3cdb6566b3063f4241360d114142fbdb07f0a310"
    if hashlib.sha256(runtime.read_bytes()).hexdigest() != checksum:
        raise ValueError("Expected python-3.14.8-embed-amd64.zip from python.org")
    root = Path.cwd()
    (root / "dist").mkdir(exist_ok=True)
    work = root / "build" / "win"
    work.mkdir(exist_ok=True, parents=True)

    def run(*cmd):
        subprocess.run(cmd, cwd=work, check=True)

    libs = {
        "kernel32": ["GetCommandLineW", "ExitProcess"],
        "shell32": ["CommandLineToArgvW"],
        "python314": ["Py_Main"],
    }
    for dll, names in libs.items():
        (work / (dll + ".def")).write_text(
            "LIBRARY " + dll + ".dll\nEXPORTS\n" + "\n".join(names) + "\n"
        )
        run("llvm-dlltool", "-m", "i386:x86-64", "-d", dll + ".def", "-l", dll + ".lib")
    run(
        "clang",
        "-target",
        "x86_64-pc-windows-msvc",
        "-O2",
        "-c",
        root / "tools/windows.c",
        "-o",
        "start.obj",
    )
    run(
        "lld-link",
        "/entry:start",
        "/subsystem:console",
        "/nodefaultlib",
        "/out:Spying-Eye.exe",
        "start.obj",
        *[d + ".lib" for d in libs],
    )
    with (
        zipfile.ZipFile(runtime) as src,
        zipfile.ZipFile(
            root / "dist/Spying-Eye-Windows-x64.zip", "w", zipfile.ZIP_DEFLATED
        ) as out,
    ):
        for item in src.namelist():
            out.writestr(item, src.read(item))
        out.write(work / "Spying-Eye.exe", "Spying-Eye.exe")
        for p in [Path("eye.py"), *Path("spying_eye").glob("*.py")]:
            out.write(p)
        out.writestr(
            "START.txt",
            "Extract all files together. Run Spying-Eye.exe from a terminal. Keep this folder for PowerShell integration. Run Spying-Eye.exe --uninstall before removing it. This portable build has not been run on Windows.\n",
        )


if __name__ == "__main__":
    build(Path(sys.argv[1]))
