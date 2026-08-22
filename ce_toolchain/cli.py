import shutil
from pathlib import Path

import click

from . import builder, config, emulator
from .doctor import doctor as run_doctor
from .fetch_sdk import fetch_sdk as run_fetch_sdk


@click.group()
def cli():
    pass


@cli.command()
def doctor():
    run_doctor()


@cli.command(name="fetch-sdk")
@click.argument("sdk", default=config.DEFAULT_SDK)
def fetch_sdk(sdk: str):
    """Download + checksum one SDK MSI (see 'sdks' for available keys)."""
    run_fetch_sdk(sdk)


@cli.command()
def sdks():
    """List targetable Windows CE flavors and what is on disk."""
    active = builder.active_flavor()
    print(f"{'KEY':<20} {'FLAVOR':<24} {'MSI':<5} {'STAGED':<7} {'IMAGES':<7} TARGET OS")
    for key, meta in sorted(config.SDKS.items()):
        flavor = meta["flavor"]
        msi = "yes" if (config.DOWNLOADS / meta["filename"]).exists() else "no"
        sysroot = config.SYSROOT_BASE / flavor
        staged = "yes" if (sysroot / "lib").is_dir() else "no"
        emu_dir = sysroot / "emulator"
        images = (
            len([p for p in emu_dir.iterdir() if p.suffix.lower() == ".bin"])
            if emu_dir.is_dir()
            else 0
        )
        marker = "  <- active" if flavor == active else ""
        print(
            f"{key:<20} {flavor:<24} {msi:<5} {staged:<7} {images:<7} "
            f"{meta['description']}{marker}"
        )
    if active is None:
        print("\nNo SDK libs overlaid yet; pick one with: ce-toolchain install-sysroot <flavor>")


@cli.command(name="build-toolchain")
@click.option(
    "--components",
    default="binutils,gcc,runtime,targetlibs",
    show_default=True,
    help="comma separated subset to (re)build",
)
def build_toolchain(components: str):
    """Clone and build the WinCE binutils + gcc forks into ./toolchain/cegcc."""
    builder.build_toolchain([c.strip() for c in components.split(",") if c.strip()])


@cli.command(name="install-sysroot")
@click.argument("flavor", default="wm5-pocketpc-arm")
def install_sysroot(flavor: str):
    """Stage an SDK sysroot (if needed) and overlay its import libs.

    Accepts a flavor (wm5-pocketpc-arm) or SDK key (wm5-pocketpc).
    """
    builder.install_sysroot(flavor)


@cli.command()
def smoke_test():
    """Build examples/hello-wince with the freshly built toolchain."""
    builder.smoke_test()


@cli.command(name="emulator-setup")
@click.option(
    "--wine-prefix",
    type=click.Path(path_type=Path),
    default=emulator.DEFAULT_WINE_PREFIX,
    show_default=True,
)
@click.option("--force-download", is_flag=True, help="re-download even if sha1 matches")
@click.option("--image", default=None, help="OS image name to boot by default")
def emulator_setup(wine_prefix: Path, force_download: bool, image: str | None):
    """Install MS Device Emulator 3.0 + staged OS images into a win32 prefix.

    Downloads vs_emulator.exe from the Internet Archive if not already in
    downloads/, verifies its SHA1, extracts it statically (no installer run),
    and copies it plus the staged emulator images into the prefix.
    """
    emulator.setup_prefix(wine_prefix, force_download=force_download, image=image)


@cli.command(name="deploy")
@click.argument("files", nargs=-1, type=click.Path(exists=True, path_type=Path))
def deploy(files: tuple[Path, ...]):
    """Copy executables into build/device-storage (the emulator's \\Storage Card).

    With no arguments, deploys every exe in build/.
    """
    dest = emulator.SHARED_FOLDER_HOST
    dest.mkdir(parents=True, exist_ok=True)
    sources = list(files) or sorted((config.ROOT / "build").glob("*.exe"))
    if not sources:
        raise SystemExit("No executables found; run 'ce-toolchain smoke-test' first.")
    for src in sources:
        target = dest / src.name
        shutil.copy2(src, target)
        print(f"\\Storage Card\\{src.name}  <- {src}")


@cli.command(name="emulator-run")
@click.option(
    "--wine-prefix",
    type=click.Path(path_type=Path),
    default=emulator.DEFAULT_WINE_PREFIX,
    show_default=True,
)
@click.option("--image", default=None, help="OS image name to boot (overrides default)")
@click.option("--width", type=int, default=None, help="Screen width in pixels")
@click.option("--height", type=int, default=None, help="Screen height in pixels")
@click.option(
    "--bpp",
    type=click.IntRange(8, 32),
    default=16,
    show_default=True,
    help="Color depth for --width/--height",
)
@click.argument("extra_args", nargs=-1)
def emulator_run(
    wine_prefix: Path,
    image: str | None,
    width: int | None,
    height: int | None,
    bpp: int,
    extra_args: tuple[str, ...],
):
    """Launch the Device Emulator with \\Storage Card = build/device-storage."""
    extra = list(extra_args)
    if (width is None) != (height is None):
        raise SystemExit("--width and --height must be given together")
    if width is not None:
        extra += ["/video", f"{width}x{height}x{bpp}"]
    emulator.run_emulator(wine_prefix=wine_prefix, extra_args=extra, image=image)


if __name__ == "__main__":
    cli()
