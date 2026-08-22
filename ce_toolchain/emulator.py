"""Microsoft Device Emulator 3.0 under Wine: download, install, launch.

The emulator executable is not part of the WM5 SDK MSI; the standalone
installer (vs_emulator.exe) comes from the archived MS Download Center.
We never run that installer: it is a bootstrapper around an MSI, and both
layers extract fine with 7z + msiextract (see fetch/extract of the SDK).
"""

import hashlib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import config

EMU_INSTALLER_NAME = "vs_emulator.exe"
EMU_SHA1 = "a0de78a04e0af037027512f9c89c4a4d18896132"
# Wayback snapshot ("id_" = serve original bytes) of the MS Download Center file.
EMU_URL = (
    "https://web.archive.org/web/20080121000000id_/"
    "https://download.microsoft.com/download/8/7/c/"
    "87c1f761-6deb-4cf4-90e5-65363f7bb7da/vs_emulator.exe"
)

DEFAULT_WINE_PREFIX = Path.home() / ".wine-ce"
EMU_DIR_WIN = "C:\\Program Files\\Microsoft Device Emulator\\1.0"
SHARED_FOLDER_HOST = config.ROOT / "build" / "device-storage"

def _staged_images() -> list[Path]:
    images: list[Path] = []
    for emu_dir in config.SYSROOT_BASE.glob("*/emulator"):
        if emu_dir.is_dir():
            images.extend(
                p for p in sorted(emu_dir.iterdir()) if p.is_file() and p.suffix.lower() == ".bin"
            )
    return images

def find_os_image(preferred: str | None = None) -> Path:
    """Pick an emulator OS image from the staged sysroots.

    `preferred` is an image name ("PPC_USA.BIN" - exact case wins) optionally
    flavor-qualified ("wm6-professional/PPC_USA.BIN") when flavors carry
    same-named images.
    """
    images = _staged_images()
    if not images:
        raise SystemExit(
            "No emulator OS images staged. Run e.g.:\n"
            "  ce-toolchain install-sysroot wm5-pocketpc-arm"
        )

    def listing(paths: list[Path]) -> str:
        return "\n".join(f"  {p.parent.parent.name}/{p.name}" for p in paths)

    def matches_flavor(path: Path, name: str) -> bool:
        flavor = path.parent.parent.name
        if flavor == name:
            return True
        return config.sdk_by_flavor(flavor) == name

    if preferred:
        if "/" in preferred:
            flavor_part, _, name_part = preferred.partition("/")
            candidates = [
                p
                for p in images
                if matches_flavor(p, flavor_part) and p.name.lower() == name_part.lower()
            ]
        else:
            exact = [p for p in images if p.name == preferred]
            candidates = exact or [
                p for p in images if p.name.lower() == preferred.lower()
            ]
        if not candidates:
            raise SystemExit(
                f"No staged image matches '{preferred}'. Available:\n{listing(images)}"
            )
        if len(candidates) > 1:
            raise SystemExit(
                f"'{preferred}' matches several staged images; qualify it as"
                f" flavor/name:\n{listing(candidates)}"
            )
        return candidates[0]

    # flavor default recorded at stage time, then PPC_USA*, then first
    for sysroot in sorted(config.SYSROOT_BASE.glob("*")):
        manifest = sysroot / "emulator.json"
        if manifest.exists():
            import json

            name = json.loads(manifest.read_text()).get("default_image")
            match = next((p for p in images if p.name == name), None)
            if match:
                return match
    fallback = [p for p in images if p.name.upper() == "PPC_USA.BIN"]
    return (fallback or images)[0]


def _sha1_of(path: Path) -> str:
    h = hashlib.sha1()
    h.update(path.read_bytes())
    return h.hexdigest()


def _require_tools() -> None:
    missing = [t for t in ("wine", "wineserver", "7z", "msiextract") if not shutil.which(t)]
    if missing:
        raise SystemExit(
            f"Missing required tools: {', '.join(missing)}\n"
            "(debian: wine p7zip-full msitools; fedora: wine p7zip-plugins msitools)"
        )

def installer_path() -> Path:
    return config.DOWNLOADS / EMU_INSTALLER_NAME

def download_installer(force: bool = False) -> Path:
    """Fetch vs_emulator.exe into downloads/, verifying the known SHA1."""
    dest = installer_path()
    if dest.exists() and not force:
        got = _sha1_of(dest)
        if got == EMU_SHA1:
            print(f"{dest} already present (sha1 ok)")
            return dest
        print(f"WARNING: {dest} has wrong sha1 ({got}), re-downloading")

    from urllib.request import urlretrieve

    print(f"Downloading {EMU_URL}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".part")
    urlretrieve(EMU_URL, tmp)
    tmp.rename(dest)
    got = _sha1_of(dest)
    if got != EMU_SHA1:
        raise SystemExit(f"Downloaded file sha1 mismatch: {got} != {EMU_SHA1}")
    return dest

def _run_wine(cmd: list[str], prefix: Path) -> None:
    env = dict(os.environ, WINEPREFIX=str(prefix), WINEARCH="win32")
    subprocess.run(cmd, env=env, check=True)
    
def setup_prefix(
    wine_prefix: Path = DEFAULT_WINE_PREFIX,
    force_download: bool = False,
    image: str | None = None,
) -> None:
    """Install DeviceEmulator.exe + staged WM OS images into a win32 prefix."""
    _require_tools()
    download_installer(force=force_download)

    chosen = find_os_image(image)
    flavor_dir = chosen.parent.parent  # sysroot/<flavor>/emulator/<img>.bin

    with tempfile.TemporaryDirectory(prefix="ceemu-") as tmp:
        work = Path(tmp)
        subprocess.run(
            ["7z", "x", "-y", f"-o{work}", str(installer_path())],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        files = work / "files"
        files.mkdir()
        subprocess.run(
            ["msiextract", "-C", str(files), str(work / "sde_vsd.msi")],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        emu_src = next(files.rglob("DeviceEmulator.exe")).parent

        if not (wine_prefix / "drive_c").exists():
            print(f"Creating win32 wine prefix at {wine_prefix}")
            _run_wine(["wineboot", "-i"], wine_prefix)
            _run_wine(["wineserver", "-w"], wine_prefix)

        dst = wine_prefix / "drive_c" / "Program Files" / "Microsoft Device Emulator" / "1.0"
        dst.mkdir(parents=True, exist_ok=True)
        for item in emu_src.iterdir():
            target = dst / item.name
            if item.is_dir():
                shutil.copytree(item, target, dirs_exist_ok=True)
            else:
                shutil.copy2(item, target)

        images_dir = wine_prefix / "drive_c" / "images"
        images_dir.mkdir(exist_ok=True)
        for img in chosen.parent.iterdir():
            # chosen lives in sysroot/<flavor>/emulator/
            if img.is_file() and img.suffix.lower() == ".bin":
                shutil.copy2(img, images_dir / img.name)
        (images_dir / ".default").write_text(chosen.name + "\n")

    print(f"Emulator installed in {wine_prefix}")
    print(f"Boot image: {chosen.name} (from {flavor_dir.name})")
    print("Launch it with: ce-toolchain emulator-run")


def run_emulator(
    wine_prefix: Path = DEFAULT_WINE_PREFIX,
    shared_folder: Path | None = SHARED_FOLDER_HOST,
    extra_args: list[str] | None = None,
    image: str | None = None,
) -> subprocess.Popen:
    """Start the emulator detached; returns the Popen handle."""
    shared_folder = shared_folder or SHARED_FOLDER_HOST
    shared_folder.mkdir(parents=True, exist_ok=True)
    # Wine maps the host root as Z:, so a Z:\... path reaches any host dir.
    storage_win = "Z:" + str(shared_folder).replace("/", "\\")

    images_dir = wine_prefix / "drive_c" / "images"
    staged: Path | None = None
    if image:
        # resolve through staged sysroots so 'flavor/name' works; sync the
        # file into the prefix if emulator-setup hasn't seen it yet
        try:
            staged = find_os_image(image)
        except SystemExit:
            if not (images_dir / image).exists():
                raise
            image_name = image
        else:
            image_name = staged.name
            if not (images_dir / image_name).exists():
                images_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(staged, images_dir / image_name)
    else:
        default_file = images_dir / ".default"
        if default_file.exists():
            image_name = default_file.read_text().strip()
        else:
            bins = sorted(p for p in images_dir.iterdir() if p.suffix.lower() == ".bin")
            if not bins:
                raise SystemExit(
                    f"No OS images in {images_dir}; run 'ce-toolchain emulator-setup' first."
                )
            image_name = bins[0].name
        # resolve the default image too, so its <name>.args sidecar applies
        try:
            staged = find_os_image(image_name)
        except SystemExit:
            staged = None

    exe = EMU_DIR_WIN + "\\DeviceEmulator.exe"
    cmd = [
        "wine",
        exe,
        f"C:\\images\\{image_name}",
        "/memsize",
        "128",
        "/funckey",
        "193",
    ]
    # per-image defaults live next to the staged image as <name>.args
    sidecar = (
        staged.with_suffix(staged.suffix + ".args")
        if staged
        else images_dir / (image_name + ".args")
    )
    if sidecar.exists():
        cmd += sidecar.read_text().split()
    cmd += ["/sharedfolder", storage_win]
    if extra_args:
        cmd += list(extra_args)

    env = dict(os.environ, WINEPREFIX=str(wine_prefix), WINEDLLOVERRIDES="mscoree=")
    proc = subprocess.Popen(
        cmd,
        cwd=wine_prefix / "drive_c",
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    print(f"Emulator starting (pid {proc.pid}); booting {image_name}")
    print(f"\\Storage Card = {shared_folder}")
    return proc
