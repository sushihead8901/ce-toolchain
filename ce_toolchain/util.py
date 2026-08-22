import hashlib
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str], **kwargs) -> None:
    print(f"$ {' '.join(cmd)}")
    subprocess.run(cmd, check=True, **kwargs)

def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def verify_sha256(path: Path, expected: str | None) -> None:
    actual = sha256_of(path)
    if expected is None:
        print(f"NOTE: no expected checksum set yet. Computed sha256:\n  {actual}")
        print("Paste this into config.SDK_SHA256 to lock it in.")
        return
    if actual != expected:
        sys.exit(
            f"Checksum mismatch for {path}\n"
            f"  expected: {expected}\n"
            f"  actual:   {actual}\n"
            "Microsoft may have updated the installer, verify manually before updating config.py."
        )
    print("Checksum OK :)")