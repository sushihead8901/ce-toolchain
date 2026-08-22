"""Stage an SDK MSI into sysroot/<flavor>: headers, import libs, emulator images.

Extraction is ephemeral (temp dir) - only sysroot/ is durable.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from . import config
from .fetch_sdk import fetch_sdk


def _find_dir_containing(root: Path, marker_filename: str) -> Path:
    """Locate the SDK dir holding marker_filename, preferring ARM variants.

    Generic CE SDKs ship several architectures (Armv4i, Mipsiv, x86, ...);
    our toolchain targets Armv4i, so filter to those when present.
    """
    matches = list(root.rglob(marker_filename))
    if not matches:
        raise SystemExit(f"Could not find {marker_filename} anywhere under {root}")
    arm = [p for p in matches if p.parent.name.lower().startswith("armv")]
    chosen_pool = arm or matches
    if len(arm) < len(matches):
        picked = chosen_pool[0].parent
        print(
            f"NOTE: multiple architectures contain {marker_filename}; "
            f"using {picked.name}"
        )
    if len(chosen_pool) > 1:
        print(f"WARNING: multiple matches for {marker_filename}, using first:")
        for m in chosen_pool:
            print(f"  {m}")
    return chosen_pool[0].parent


def _case_variant_siblings(primary: Path) -> list[Path]:
    """MSI directory tables often contain case-duplicate arch dirs (Armv4i +
    ARMV4I); msiextract splits files across them on case-sensitive filesystems,
    leaving stragglers in the variant we did not pick.  Return all of them."""
    siblings = []
    for d in sorted(primary.parent.iterdir()):
        if d.is_dir() and d.name.lower() == primary.name.lower() and d != primary:
            siblings.append(d)
    return siblings


def _stage_emulator_images(extracted: Path, dst: Path) -> int:
    """Copy emulator OS images (*.bin under any Deviceemulation* dir)."""
    count = 0
    for img in extracted.rglob("*"):
        if not img.is_file() or img.suffix.lower() != ".bin":
            continue
        if "deviceemulation" not in "/".join(p.name.lower() for p in img.parents):
            continue
        target = dst / img.name
        if target.exists():
            continue
        shutil.copy2(img, target)
        count += 1
    return count


def stage_sdk(sdk_key: str = config.DEFAULT_SDK) -> Path:
    """Extract the SDK to a temp dir; stage include/lib/emulator into sysroot."""
    try:
        meta = config.SDKS[sdk_key]
    except KeyError:
        raise SystemExit(
            f"Unknown SDK '{sdk_key}'. Available: {', '.join(sorted(config.SDKS))}"
        )

    # legacy layout: extraction used to live in extracted-sdk/ permanently
    legacy = config.ROOT / "extracted-sdk"
    if legacy.exists():
        shutil.rmtree(legacy)
        print(f"Removed obsolete {legacy}")

    flavor = meta["flavor"]
    sysroot = config.SYSROOT_BASE / flavor
    include_dst = sysroot / "include"
    lib_dst = sysroot / "lib"
    emu_dst = sysroot / "emulator"

    msi = fetch_sdk(sdk_key)
    with tempfile.TemporaryDirectory(prefix="ce-sdk-") as tmp:
        extracted = Path(tmp)
        subprocess.run(
            ["msiextract", "-C", str(extracted), str(msi)],
            check=True,
            stdout=subprocess.DEVNULL,
        )

        include_primary = _find_dir_containing(extracted, "windows.h")
        lib_primary = _find_dir_containing(extracted, "coredll.lib")
        include_sets = [include_primary] + _case_variant_siblings(include_primary)
        lib_sets = [lib_primary] + _case_variant_siblings(lib_primary)

        shutil.rmtree(include_dst, ignore_errors=True)
        shutil.rmtree(lib_dst, ignore_errors=True)

        for primary, extras, dst in (
            (include_primary, include_sets[1:], include_dst),
            (lib_primary, lib_sets[1:], lib_dst),
        ):
            shutil.copytree(primary, dst)
            print(f"Staged {primary} -> {dst}")
            for extra in extras:
                merged = 0
                for f in extra.rglob("*"):
                    if not f.is_file():
                        continue
                    target = dst / f.relative_to(extra)
                    if target.exists():
                        continue
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, target)
                    merged += 1
                if merged:
                    print(f"Merged {merged} stray file(s) from case-variant dir {extra}")

        emu_dst.mkdir(parents=True, exist_ok=True)
        n_images = _stage_emulator_images(extracted, emu_dst)

    manifest = {
        "sdk": sdk_key,
        "flavor": flavor,
        "description": meta["description"],
        "images": sorted(
            p.name for p in emu_dst.iterdir() if p.is_file() and p.suffix.lower() == ".bin"
        ),
    }
    default_image = meta.get("default_image") or (
        next(iter(manifest["images"]), None)
    )
    if default_image:
        manifest["default_image"] = default_image
    (sysroot / "emulator.json").write_text(json.dumps(manifest, indent=2))
    # consumed by cmake/arm-wince-mingw32ce.cmake for _WIN32_WCE gating
    (sysroot / "CE_VERSION").write_text(meta["ce_version"] + "\n")

    print(f"Staged {n_images} emulator image(s) -> {emu_dst}")
    print(f"Sysroot ready: {sysroot}")
    return sysroot


if __name__ == "__main__":
    stage_sdk(sys.argv[1] if len(sys.argv) > 1 else config.DEFAULT_SDK)
