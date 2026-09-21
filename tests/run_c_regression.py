#!/usr/bin/env python3
"""Compile freestanding C fixtures and decompile them with Ghidra."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

from support import (
    ROOT,
    install_test_extension,
    isolated_ghidra_environment,
    locate_ghidra,
    locate_toolchain,
)


def run(command: list[str], *, env: dict[str, str] | None = None) -> None:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, check=True, env=env)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ghidra", type=Path)
    parser.add_argument("--toolchain-bin", type=Path)
    args = parser.parse_args()

    ghidra = locate_ghidra(args.ghidra)
    toolchain = locate_toolchain(args.toolchain_bin, ("mn10300-elf-gcc",))
    gcc = toolchain / "mn10300-elf-gcc"

    results = ROOT / "build" / "tests" / "decompiler"
    objects = results / "elf"
    decompiled = results / "decompiled"
    project = results / "projects"
    home = results / "home"
    shutil.rmtree(results, ignore_errors=True)
    for directory in (objects, decompiled, project, home):
        directory.mkdir(parents=True, exist_ok=True)

    for source in sorted((ROOT / "tests" / "c").glob("*.c")):
        for opt in ("0", "1", "2", "s"):
            output = objects / f"{source.stem}-O{opt}.elf"
            run([str(gcc), f"-O{opt}", "-g", "-ffreestanding", "-fno-inline",
                 "-nostdlib", "-Wl,-Ttext=0x10000,-e,_add2",
                 "-o", str(output), str(source)])

    install_test_extension(ghidra, home)
    env = isolated_ghidra_environment(home)

    run([str(ghidra / "support" / "analyzeHeadless"), str(project), "mn103-c",
         "-deleteProject", "-import", str(objects), "-recursive",
         "-scriptPath", str(ROOT / "tests" / "ghidra_scripts"),
         "-postScript", "MN103DecompileFunctions.java", str(decompiled)], env=env)

    outputs = sorted(decompiled.glob("*.c"))
    properties = {}
    for line in (ghidra / "Ghidra" / "application.properties").read_text(
            encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            properties[key.strip()] = value.strip()
    ghidra_version = properties["application.version"]
    ghidra_major = int(ghidra_version.split(".", 1)[0])

    common_required = [
        "uint32_t add2(uint32_t a,uint32_t b)",
        "uint64_t add64(uint64_t a,uint64_t b)",
        "uint32_t add4(uint32_t a,uint32_t b,uint32_t c,uint32_t d)",
        "uint32_t * return_pointer(uint32_t *p)",
        "/* function: make_triple @",
    ]
    optimized_required = [
        "return a + b;",
        "add4(x,2,3,4)",
    ]
    if ghidra_major >= 12:
        aggregate_required = [
            "__return_storage_ptr__ triple_u32 * D0:4 (auto)",
            "__return_storage_ptr__->a =",
        ]
        decompiler_profile = "ghidra-12"
    else:
        # Ghidra 11 loads the same hidden-return model rule but its decompiler
        # renders the storage pointer as an implicit D0 input.  Ghidra 12 fixed
        # this without requiring a compiler-spec change.
        aggregate_required = [
            "/* return: triple_u32 * A0:4 */",
            "triple_u32 * make_triple(uint32_t a,uint32_t b,uint32_t c)",
            "in_D0->a =",
        ]
        decompiler_profile = "ghidra-11"

    failures: dict[str, list[str]] = {}
    if len(outputs) != 4:
        failures["<suite>"] = [f"expected 4 outputs, found {len(outputs)}"]
    for output in outputs:
        text = output.read_text(encoding="utf-8")
        required = common_required + aggregate_required
        if "-O0." not in output.name:
            required += optimized_required
        missing = [snippet for snippet in required if snippet not in text]
        if "DECOMPILE_ERROR" in text:
            missing.append("no DECOMPILE_ERROR markers")
        if missing:
            failures[output.name] = missing
    report = {
        "schema": 2,
        "ghidra_version": ghidra_version,
        "decompiler_profile": decompiler_profile,
        "toolchain_bin": str(toolchain),
        "outputs": len(outputs),
        "common_required_snippets": common_required,
        "optimized_required_snippets": optimized_required,
        "aggregate_required_snippets": aggregate_required,
        "failures": failures,
    }
    (results / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"decompiled outputs: {len(outputs)}; failures: {len(failures)}")
    if failures:
        for name, missing in failures.items():
            print(f"{name}: missing {missing}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
