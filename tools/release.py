"""Pin the public key at build time, sign only release-tag builds."""

import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from spying_eye import VERSION, trust
from spying_eye.update import LINUX, PYZ, REPO, WINDOWS, verify, version


def pin():
    modulus = os.environ.get("UPDATE_RSA_MODULUS", "").lower()
    if modulus:
        if not re.fullmatch("[89a-f][a-f0-9]{767}", modulus):
            raise ValueError("Invalid RSA-3072 public modulus")
        if modulus != trust.MODULUS.lower():
            raise ValueError("Release key differs from the pinned public key")
    elif os.environ.get("GITHUB_REF_TYPE") == "tag":
        raise ValueError("Missing release verification key")


def sign(folder, tag, key):
    version(VERSION)
    if tag != "v" + VERSION:
        raise ValueError("Release tag must equal v" + VERSION)
    lines = [f"# {REPO} {tag}"]
    for name in (LINUX, WINDOWS, PYZ):
        data = (folder / name).read_bytes()
        lines.append(f"{hashlib.sha256(data).hexdigest()}  {name}")
    data = ("\n".join(lines) + "\n").encode()
    sums = folder / "SHA256SUMS"
    sums.write_bytes(data)
    signature = subprocess.run(
        ["openssl", "dgst", "-sha256", "-sign", "/dev/stdin", str(sums)],
        input=key,
        check=True,
        capture_output=True,
    ).stdout
    verify(data, signature)
    (folder / "SHA256SUMS.sig").write_bytes(signature)


if __name__ == "__main__":
    if sys.argv[1] == "pin":
        pin()
    else:
        sign(
            Path("assets"),
            os.environ["GITHUB_REF_NAME"],
            os.environ["UPDATE_RSA_PRIVATE_KEY"].encode(),
        )
