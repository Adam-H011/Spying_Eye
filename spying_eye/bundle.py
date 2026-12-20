"""A self-contained Python zip app for both the download and profile install."""

import io
import zipfile
from pathlib import Path


def license_bytes(root):
    if (root / "LICENSE").is_file() and (root / "pyproject.toml").is_file():
        return (root / "LICENSE").read_bytes()
    # Wheels carry the license in dist-info, outside the Python package.
    from importlib.metadata import distribution

    for item in distribution("spying-eye").files or ():
        if item.name == "LICENSE" and any(
            part.endswith(".dist-info") for part in item.parts
        ):
            return item.locate().read_bytes()
    raise FileNotFoundError("Spying Eye license missing from installation")


def portable():
    loader = globals().get("__loader__")
    if hasattr(loader, "archive"):
        return Path(loader.archive).read_bytes()
    root = Path(__file__).resolve().parent.parent
    output = io.BytesIO()
    output.write(b"#!/usr/bin/env python3\n")
    with zipfile.ZipFile(output, "w") as z:
        z.writestr(zipfile.ZipInfo("LICENSE"), license_bytes(root))
        for p in [
            root / "eye.py",
            *sorted((root / "spying_eye").glob("*.py")),
        ]:
            z.writestr(zipfile.ZipInfo(p.relative_to(root).as_posix()), p.read_bytes())
        z.writestr(zipfile.ZipInfo("__main__.py"), b"from eye import entry\nentry()\n")
    return output.getvalue()


if __name__ == "__main__":
    dst = Path("dist/spying-eye.pyz")
    dst.parent.mkdir(exist_ok=True)
    dst.write_bytes(portable())
    dst.chmod(0o755)
