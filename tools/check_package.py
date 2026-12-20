"""Check the actual PyInstaller archive before it leaves the build runner."""

import re
import sys
from pathlib import Path

from PyInstaller.archive.readers import CArchiveReader


def check(filename):
    archive = CArchiveReader(str(filename))
    names = {name.replace(chr(92), "/"): name for name in archive.toc}
    # Review every new DLL before allowing it into the Windows download.
    reviewed = {"python312.dll", "libcrypto-3.dll", "libssl-3.dll", "libffi-8.dll"}
    for name in names:
        if name.lower().endswith(".dll") and Path(name).name.lower() not in reviewed:
            raise ValueError(f"Unreviewed DLL {name}")
        if re.search(
            r"(?i)(?:references?/|refs/|\.env$|\.(?:pem|pfx|p12|key|jpg|jpeg|webp|png|gif|webm|mp4|svg)$)",
            name,
        ):
            raise ValueError(f"Unexpected bundled asset {name}")
    for path in [
        Path("LICENSE"),
        Path("THIRD_PARTY_NOTICES.md"),
        *Path("licenses").glob("*.txt"),
    ]:
        if archive.extract(names[path.as_posix()]) != path.read_bytes():
            raise ValueError(f"Missing or changed notice {path}")


if __name__ == "__main__":
    check(sys.argv[1])
