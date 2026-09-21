"""Shared discovery helpers for the lightweight regression scripts."""

from __future__ import annotations

import getpass
import os
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]


def locate_ghidra(explicit: Path | None) -> Path:
    candidates: list[Path] = []
    if explicit:
        candidates.append(explicit)
    if os.environ.get("GHIDRA_INSTALL_DIR"):
        candidates.append(Path(os.environ["GHIDRA_INSTALL_DIR"]))
    analyze_headless = shutil.which("analyzeHeadless")
    if analyze_headless:
        candidates.append(Path(analyze_headless).resolve().parents[1])

    for candidate in candidates:
        candidate = candidate.expanduser().resolve()
        if ((candidate / "support" / "analyzeHeadless").is_file() and
                (candidate / "support" / "sleigh").is_file()):
            return candidate
    raise SystemExit(
        "Ghidra was not found; pass --ghidra or set GHIDRA_INSTALL_DIR"
    )


def locate_toolchain(explicit: Path | None, required: tuple[str, ...]) -> Path:
    candidates: list[Path] = []
    if explicit:
        candidates.append(explicit)
    if os.environ.get("MN103_TOOLCHAIN_BIN"):
        candidates.append(Path(os.environ["MN103_TOOLCHAIN_BIN"]))
    found = shutil.which(required[0])
    if found:
        candidates.append(Path(found).parent)
    candidates.append(Path("/usr/local/mn10300-elf/bin"))

    for candidate in candidates:
        candidate = candidate.expanduser().resolve()
        if all((candidate / program).is_file() for program in required):
            return candidate
    names = ", ".join(required)
    raise SystemExit(
        f"MN103 toolchain programs not found ({names}); pass --toolchain-bin "
        "or set MN103_TOOLCHAIN_BIN"
    )


def locate_gas_tests(explicit: Path | None) -> Path:
    candidates: list[Path] = []
    if explicit:
        candidates.append(explicit)
    if os.environ.get("MN103_GAS_TESTS"):
        candidates.append(Path(os.environ["MN103_GAS_TESTS"]))
    if os.environ.get("BINUTILS_SOURCE_DIR"):
        candidates.append(
            Path(os.environ["BINUTILS_SOURCE_DIR"]) /
            "gas" / "testsuite" / "gas" / "mn10300"
        )

    for candidate in candidates:
        candidate = candidate.expanduser().resolve()
        if candidate.is_dir():
            return candidate
    raise SystemExit(
        "GNU GAS MN10300 tests were not found; pass --gas-tests, set "
        "MN103_GAS_TESTS, or set BINUTILS_SOURCE_DIR"
    )


def install_test_extension(ghidra: Path, home: Path) -> None:
    properties = {}
    for line in (ghidra / "Ghidra" / "application.properties").read_text(
            encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            properties[key.strip()] = value.strip()
    version = properties["application.version"]
    release = properties["application.release.name"]
    settings_name = f"ghidra_{version}_{release}"
    settings_dirs = (
        # Legacy layout used through Ghidra 11.0.
        home / ".ghidra" / f".{settings_name}",
        # User-prefixed XDG layout used by some Ghidra 11 launch modes.
        home / ".config" / f"{getpass.getuser()}-ghidra" / settings_name,
        # Current XDG layout used by Ghidra 11.1 and later.
        home / ".config" / "ghidra" / settings_name,
    )
    for settings in settings_dirs:
        extension = settings / "Extensions" / "GhidraMn10300"
        extension.parent.mkdir(parents=True, exist_ok=True)
        extension.symlink_to(ROOT, target_is_directory=True)


def isolated_ghidra_environment(home: Path | None = None) -> dict[str, str]:
    environment = os.environ.copy()
    # Old Ghidra launchers may initialize AWT even for command-line tools when
    # an unusable inherited display is present.
    environment.pop("DISPLAY", None)
    if home is not None:
        environment["HOME"] = str(home)
        environment["XDG_CONFIG_HOME"] = str(home / ".config")
        home_option = f"-Duser.home={home}"
        existing_options = environment.get("_JAVA_OPTIONS", "").strip()
        environment["_JAVA_OPTIONS"] = " ".join(
            option for option in (existing_options, home_option) if option
        )
        # Supported by newer launchers; harmless when an older launcher
        # ignores it because _JAVA_OPTIONS above is understood by the JVM.
        environment["GHIDRA_HEADLESS_JAVA_OPTIONS"] = home_option
    return environment
