import os
import shutil
import subprocess
from pathlib import Path

from . import config
from .util import run

JOBS = str(os.cpu_count() or 4)


def _toolchain_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = f"{config.PREFIX / 'bin'}:{env['PATH']}"
    return env


def _stamp(name: str) -> Path:
    return config.BUILD_DIR / f".{name}-done"


def ensure_repo(repo: str, ref: str, dest: Path) -> None:
    if dest.exists():
        run(["git", "-C", str(dest), "fetch", "--depth", "1", "origin", ref])
        run(["git", "-C", str(dest), "checkout", "FETCH_HEAD"])
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    run(["git", "clone", "--depth", "1", "--branch", ref, repo, str(dest)])


def build_binutils() -> None:
    if _stamp("binutils").exists():
        print("binutils already built")
        return
    src = config.SRC_DIR / "binutils"
    build = config.BUILD_DIR / "binutils"
    ensure_repo(config.BINUTILS_REPO, config.BINUTILS_REF, src)

    build.mkdir(parents=True, exist_ok=True)
    run(
        [
            f"{src}/configure",
            f"--target={config.TARGET}",
            f"--prefix={config.PREFIX}",
            "--disable-nls",
            "--disable-werror",
            "--disable-unit-tests",
            # binutils-gdb monorepo ships gdb + deps; their bundled readline
            # does not survive modern compilers and we do not need any of it.
            "--disable-gdb",
            "--disable-sim",
            "--disable-gdbserver",
            "--disable-libdecnumber",
            "--disable-readline",
        ],
        cwd=build,
    )
    run(["make", f"-j{JOBS}"], cwd=build)
    run(["make", "install"], cwd=build)
    _stamp("binutils").touch()


def build_gcc() -> None:
    if _stamp("gcc").exists():
        print("gcc already built")
        return
    if not _stamp("binutils").exists():
        raise SystemExit("binutils not installed yet; run build-toolchain first")

    src = config.SRC_DIR / "gcc"
    build = config.BUILD_DIR / "gcc"
    ensure_repo(config.GCC_REPO, config.GCC_REF, src)

    # --disable-multilib: the t-wince-pe fragment declares an mfloat-abi=hard
    # variant the backend cannot compile ("sorry, unimplemented"), and WinCE is
    # soft-float anyway.  libgcc is installed by hand below (libgcc.a only);
    # PE/COFF targets get ctor/dtor lists synthesized by ld, so no crtbegin/crtend.
    # --disable-__cxa_atexit matches upstream cegcc-build: this fork's libgcc
    # provides no __cxa_atexit/__dso_handle, so the compiler must not emit refs.
    configure_args = [
        f"{src}/configure",
        f"--target={config.TARGET}",
        f"--prefix={config.PREFIX}",
        "--with-gnu-as",
        "--with-gnu-ld",
        "--enable-languages=c,c++",
        "--disable-multilib",
        "--disable-shared",
        "--disable-threads",
        "--disable-nls",
        "--disable-win32-registry",
        "--disable-libssp",
        "--disable-libgomp",
        "--without-newlib",
        "--disable-__cxa_atexit",
        "--with-pkgversion=ce-toolchain",
    ]

    build.mkdir(parents=True, exist_ok=True)
    run(configure_args, cwd=build, env=_toolchain_env())
    run(["make", f"-j{JOBS}", "all-gcc"], cwd=build, env=_toolchain_env())
    run(["make", "install-gcc"], cwd=build, env=_toolchain_env())

    run(["make", f"-j{JOBS}", "configure-target-libgcc"], cwd=build, env=_toolchain_env())
    libgcc_dir = build / config.TARGET / "libgcc"
    run(["make", f"-j{JOBS}", "libgcc.a"], cwd=libgcc_dir, env=_toolchain_env())

    gcc = config.PREFIX / "bin" / f"{config.TARGET}-gcc"
    version = subprocess.run(
        [str(gcc), "-dumpversion"], check=True, capture_output=True, text=True
    ).stdout.strip()
    install_dir = config.PREFIX / "lib" / "gcc" / config.TARGET / version
    install_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(libgcc_dir / "libgcc.a", install_dir / "libgcc.a")
    _stamp("gcc").touch()


def build_targetlibs() -> None:
    """Full libgcc (incl. crtbegin/crtend) + libstdc++, built after the runtime.

    crtbegin compiles cygming-crtbegin.c which needs windows.h, hence the
    runtime dependency.  libstdc++ gives device C++ (STL, streams, exceptions).
    """
    if _stamp("targetlibs").exists():
        print("targetlibs already built")
        return
    for step in ("binutils", "gcc", "w32api", "mingwrt"):
        if not _stamp(step).exists():
            raise SystemExit(f"{step} not installed yet; run build-toolchain first")

    build = config.BUILD_DIR / "gcc"
    env = _toolchain_env()
    run(["make", f"-j{JOBS}", "all-target-libgcc"], cwd=build, env=env)
    run(["make", "install-target-libgcc"], cwd=build, env=env)
    run(["make", f"-j{JOBS}", "configure-target-libstdc++-v3"], cwd=build, env=env)
    run(["make", f"-j{JOBS}", "all-target-libstdc++-v3"], cwd=build, env=env)
    run(["make", "install-target-libstdc++-v3"], cwd=build, env=env)
    _stamp("targetlibs").touch()


def _build_target_module(repo: str, ref: str, name: str) -> None:
    if _stamp(name).exists():
        print(f"{name} already built")
        return
    src = config.SRC_DIR / name.replace("-", "_")
    build = config.BUILD_DIR / name
    ensure_repo(repo, ref, src)

    build.mkdir(parents=True, exist_ok=True)
    run(
        [
            f"{src}/configure",
            f"--host={config.TARGET}",
            f"--target={config.TARGET}",
            f"--prefix={config.PREFIX}",
        ],
        cwd=build,
        env=_toolchain_env(),
    )
    run(["make", f"-j{JOBS}"], cwd=build, env=_toolchain_env())
    run(["make", "install"], cwd=build, env=_toolchain_env())
    _stamp(name).touch()


def build_runtime() -> None:
    """mingw32ce C runtime (crt3.o, libmingw32, libmingwex, ...) + w32api headers.

    Both are hard requirements: the gcc driver's built-in specs always link
    crt3.o/-lmingw32/-lceoldname/-lmingwex, and the MS SDK headers do not
    compile under gcc (MSVC-isms like __int64 and /##/ comment pasting).
    """
    if not _stamp("gcc").exists():
        raise SystemExit("gcc not installed yet; run build-toolchain first")
    # Each module compiles against the other's SOURCE headers as a sibling
    # checkout (mingwrt: -I ../w32api/include, w32api libce: CRT headers),
    # so both must be cloned before either is built.
    ensure_repo(config.MINGWRT_REPO, config.MINGWRT_REF, config.SRC_DIR / "mingwrt")
    ensure_repo(config.W32API_REPO, config.W32API_REF, config.SRC_DIR / "w32api")
    _build_target_module(config.MINGWRT_REPO, config.MINGWRT_REF, "mingwrt")
    _build_target_module(config.W32API_REPO, config.W32API_REF, "w32api")


def install_sysroot(flavor: str = "wm5-pocketpc-arm") -> None:
    """Overlay an SDK flavor's import libraries onto the toolchain prefix.

    Headers come from mingwrt/w32api (gcc-clean); the SDK contributes the
    version-specific coredll/AYGShell/etc. import libraries.
    """
    key = config.sdk_by_flavor(flavor)
    if key is None and flavor in config.SDKS:
        key, flavor = flavor, config.SDKS[flavor]["flavor"]  # accepted an SDK key
    if key is None:
        raise SystemExit(
            f"Unknown flavor '{flavor}'. Known: "
            f"{', '.join(m['flavor'] for m in config.SDKS.values())}"
        )

    sysroot = config.SYSROOT_BASE / flavor
    lib_src = sysroot / "lib"
    if not lib_src.is_dir():
        from .extract_stage import stage_sdk

        print(f"{flavor} not staged yet; staging from its MSI")
        stage_sdk(key)
    lib_dst = config.PREFIX / config.TARGET / "lib"
    if not _stamp("w32api").exists():
        raise SystemExit("runtime not installed yet; run build-toolchain --components runtime")

    for obj in lib_dst.iterdir():
        # drop previously overlaid SDK libs so flavors don't mix
        if obj.suffix in {".lib", ".exp"}:
            obj.unlink()
    for obj in lib_src.iterdir():
        if obj.suffix in {".lib", ".exp"}:
            shutil.copy2(obj, lib_dst / obj.name)
    print(f"overlaid SDK import libs from {lib_src} onto {lib_dst}")


def active_flavor() -> str | None:
    """Detect which sysroot flavor's libs are currently overlaid on the prefix."""
    current = config.PREFIX / config.TARGET / "lib" / "coredll.lib"
    if not current.exists():
        return None
    import hashlib

    def digest(p: Path) -> str:
        h = hashlib.sha256()
        h.update(p.read_bytes())
        return h.hexdigest()

    want = digest(current)
    for sysroot in sorted(config.SYSROOT_BASE.glob("*")):
        candidate = sysroot / "lib" / "coredll.lib"
        if candidate.exists() and digest(candidate) == want:
            return sysroot.name
    return "unknown"


def smoke_test() -> None:
    examples = [
        (config.ROOT / "examples" / "hello-wince" / "main.c", "gcc"),
        (config.ROOT / "examples" / "hello-cpp" / "main.cpp", "g++"),
    ]
    out_dir = config.BUILD_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    for src, driver in examples:
        out = out_dir / f"{src.parent.name}.exe"
        cc = config.PREFIX / "bin" / f"{config.TARGET}-{driver}"
        run([str(cc), str(src), "-o", str(out)])


def build_toolchain(components: list[str]) -> None:
    steps = {
        "binutils": build_binutils,
        "gcc": build_gcc,
        "runtime": build_runtime,
        "targetlibs": build_targetlibs,
    }
    for name in components or ["binutils", "gcc", "runtime", "targetlibs"]:
        print(f"=== {name} ===")
        steps[name]()
