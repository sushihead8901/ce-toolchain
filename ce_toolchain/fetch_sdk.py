import hashlib
from pathlib import Path

import requests
from tqdm import tqdm

from . import config


def _sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_sdk(sdk_key: str = config.DEFAULT_SDK) -> Path:
    """Download (and checksum) an SDK MSI into downloads/; returns its path."""
    try:
        meta = config.SDKS[sdk_key]
    except KeyError:
        raise SystemExit(
            f"Unknown SDK '{sdk_key}'. Available: {', '.join(sorted(config.SDKS))}"
        )

    dest = config.DOWNLOADS / meta["filename"]
    if dest.exists():
        print(f"Already downloaded: {dest}")
    else:
        print(f"Downloading {meta['url']}")
        resp = requests.get(meta["url"], stream=True)
        resp.raise_for_status()
        total = int(resp.headers.get("content-length", 0))

        tmp = dest.with_suffix(dest.suffix + ".part")
        with open(tmp, "wb") as f, tqdm(total=total, unit="B", unit_scale=True) as bar:
            for chunk in resp.iter_content(chunk_size=1 << 16):
                f.write(chunk)
                bar.update(len(chunk))
        tmp.rename(dest)

    if meta["sha256"]:
        got = _sha256_of(dest)
        if got != meta["sha256"]:
            raise SystemExit(f"SHA256 mismatch for {dest.name}: {got}")
    else:
        got = _sha256_of(dest)
        print(
            f"WARNING: no recorded SHA256 for {sdk_key}; "
            f"computed: sha256:{got} (add it to config.SDKS)"
        )
    return dest
