from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOWNLOADS = ROOT / "downloads"
SYSROOT_BASE = ROOT / "sysroot"

# toolchain sources are Max Kellermann's WinCE forks; the WinCE patches live as
# branches in his repos rather than as separate .patch files.
BINUTILS_REPO = "https://github.com/MaxKellermann/binutils-gdb.git"
BINUTILS_REF = "ce-2.33.1"
GCC_REPO = "https://github.com/MaxKellermann/gcc.git"
GCC_REF = "ce-9.2.0"
MINGWRT_REPO = "https://github.com/MaxKellermann/mingwrt.git"
MINGWRT_REF = "master"
W32API_REPO = "https://github.com/MaxKellermann/w32api.git"
W32API_REF = "wip"

SRC_DIR = ROOT / "src"
BUILD_DIR = ROOT / "build"
PREFIX = ROOT / "toolchain" / "cegcc"

TARGET = "arm-wince-mingw32ce"

# known Microsoft SDKs. Each stages into sysroot/<flavor>/{include,lib} plus
# emulator OS images under sysroot/<flavor>/emulator/; nothing else is kept
# on disk (extraction happens in a temp dir).
# NOTE: there was never a dedicated WM6.1 SDK - WM6 Professional SDK Refresh
# headers/libs cover WM6 / 6.1 / 6.5 Classic+Professional devices.
SDKS: dict[str, dict] = {
    "wm5-pocketpc": {
        "flavor": "wm5-pocketpc-arm",
        "description": "Windows Mobile 5.0 Pocket PC (CE 5.1)",
        "ce_version": "5.1",
        "filename": "wm5-pocketpc-sdk.msi",
        "url": "https://download.microsoft.com/download/d/2/e/d2e43e33-53b0-45b6-ba70-fe6fdc4aa5bb/Windows%20Mobile%205.0%20Pocket%20PC%20SDK.msi",
        "sha256": "6733e2940e3d119577c32e518317b07cbb4702857ef6ba9dd460bb008cc39805",
        "default_image": "PPC_USA.bin",
    },
    "wm6-professional": {
        "flavor": "wm6-professional-arm",
        "description": "Windows Mobile 6 / 6.1 Professional (CE 5.2)",
        "ce_version": "5.2",
        "filename": "wm6-professional-sdk.msi",
        "url": "https://download.microsoft.com/download/f/2/3/f232f773-7edc-4300-be07-d3b76a5b3a91/Windows%20Mobile%206%20Professional%20SDK%20Refresh.msi",
        "sha256": "ff2bccc6d9618ff64d8172e9612f7fc46342f9e055bf99b407e689b74fad321b",
        "default_image": "PPC_USA.BIN",
    },
    # generic Windows CE 5 - no Windows Mobile phone/PIM/ActiveSync stack.
    "ce5-standard": {
        "flavor": "ce5-standard-arm",
        "description": "Windows CE 5.0 Standard SDK (generic CE, no Mobile)",
        "ce_version": "5.0",
        "filename": "ce5-standard-sdk.msi",
        "url": "https://download.microsoft.com/download/5/2/6/526ee919-6476-4e0a-8851-7bf39b9a56e4/STANDARD_SDK.msi",
        "sha256": "8a94831adb6cad7feac0e256aae65016d997f148f292bd1c8145e68721595d93",
        "default_image": None,
    },
}

DEFAULT_SDK = "wm5-pocketpc"

def sdk_by_flavor(flavor: str) -> str | None:
    for key, meta in SDKS.items():
        if meta["flavor"] == flavor:
            return key
    return None
