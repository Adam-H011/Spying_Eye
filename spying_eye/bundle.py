"""A self-contained Python zip app for both the download and profile install."""

import io
import zipfile
from pathlib import Path


def portable():
    loader = globals().get("__loader__")
    if hasattr(loader, "archive"):
        return Path(loader.archive).read_bytes()
    root = Path(__file__).resolve().parent.parent
    output = io.BytesIO()
    output.write(b"#!/usr/bin/env python3\n")
    with zipfile.ZipFile(output, "w") as z:
        for p in [root / "eye.py", *sorted((root / "spying_eye").glob("*.py"))]:
            z.writestr(zipfile.ZipInfo(p.relative_to(root).as_posix()), p.read_bytes())
        z.writestr(zipfile.ZipInfo("__main__.py"), b"from eye import entry\nentry()\n")
    return output.getvalue()


if __name__ == "__main__":
    dst = Path("dist/spying-eye.pyz")
    dst.parent.mkdir(exist_ok=True)
    dst.write_bytes(portable())
    dst.chmod(0o755)
