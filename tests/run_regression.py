#!/usr/bin/env python3
"""Build and compare the GNU MN10300 GAS corpus with this Ghidra language.

The GNU source corpus is consumed in place and is not copied into this project.
Results are deterministic TSV/JSON files under build/tests/ by default.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from support import (
    ROOT,
    install_test_extension,
    isolated_ghidra_environment,
    locate_gas_tests,
    locate_ghidra,
    locate_toolchain,
)


QUICK_FIXTURES = (
    "add.s", "bcc.s", "bit.s", "cmp.s", "ext.s", "extend.s", "logical.s",
    "loop.s", "mov1.s", "mov2.s", "mov3.s", "mov4.s", "movbu.s",
    "movhu.s", "movm.s", "muldiv.s", "other.s", "shift.s", "sub.s",
)
OBJDUMP_LINE = re.compile(
    r"^\s*([0-9a-fA-F]+):\s+((?:[0-9a-fA-F]{2}\s+)+)\s*(\S+)(?:\s+(.*?))?\s*$"
)
ALLOWED_MNEMONIC_ALIASES = {
    ("udf20", "putx"),
    ("udf15", "getx"),
    ("udf00", "mulq"),
    ("udf01", "mulqu"),
    ("udfu01", "mulqu"),
    ("udf04", "sat16"),
    ("udf05", "sat24"),
    ("udf07", "bsch"),
}


def check_semantic_pcode(records: list[dict[str, object]]) -> list[str]:
    """Assert high-value p-code properties independently of printed assembly."""
    by_mnemonic: dict[str, list[str]] = {}
    for record in records:
        by_mnemonic.setdefault(str(record["mnemonic"]), []).append(str(record["pcode"]))

    requirements = {
        "addc": ("INT_ADD", "INT_CARRY"),
        "subc": ("INT_SUB", "INT_LESS"),
        "and": ("INT_AND", "register, 0x50, 2"),
        "not": ("INT_NEGATE", "register, 0x50, 2"),
        "bclr": ("INT_NEGATE", "STORE"),
        "mul": ("INT_MULT", "register, 0x20, 4"),
        "div": ("INT_SDIV", "INT_SREM"),
        "divu": ("INT_DIV", "INT_REM"),
        "call": ("CALL", "STORE"),
        "ret": ("RETURN", "LOAD"),
        "retf": ("RETURN", "register, 0x20, 4"),
        "break": ("STORE", "BRANCHIND"),
    }
    failures: list[str] = []
    for mnemonic, fragments in requirements.items():
        candidates = by_mnemonic.get(mnemonic, [])
        if not candidates:
            failures.append(f"missing {mnemonic} fixture")
            continue
        for fragment in fragments:
            if not any(fragment in pcode for pcode in candidates):
                failures.append(f"{mnemonic} p-code lacks {fragment}")
    return failures


def run(command: list[str], *, env: dict[str, str] | None = None,
        capture: bool = False) -> subprocess.CompletedProcess[str]:
    print("+", " ".join(command), flush=True)
    return subprocess.run(
        command, cwd=ROOT, env=env, check=True, text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.STDOUT if capture else None,
    )


def parse_objdump(text: str) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    for line in text.splitlines():
        match = OBJDUMP_LINE.match(line)
        if not match:
            continue
        encoded = "".join(match.group(2).split()).lower()
        records.append({
            "address": int(match.group(1), 16),
            "bytes": encoded,
            "length": len(encoded) // 2,
            "mnemonic": match.group(3).lower(),
            "operands": (match.group(4) or "").strip(),
        })
    return records


def parse_ghidra(path: Path) -> tuple[dict[str, str], list[dict[str, object]]]:
    metadata: dict[str, str] = {}
    records: list[dict[str, object]] = []
    with path.open(newline="", encoding="utf-8") as source:
        raw_lines = list(source)
        for line in raw_lines:
            if not line.startswith("#"):
                continue
            fields = line.rstrip("\n").split("\t", 1)
            if len(fields) == 2 and fields[0] in {"#program", "#language", "#compiler"}:
                metadata[fields[0][1:]] = fields[1]
        lines = (line for line in raw_lines if not line.startswith("#"))
        for row in csv.reader(lines, delimiter="\t"):
            if len(row) < 8:
                continue
            records.append({
                "address": int(row[0].split(":")[-1], 16),
                "bytes": row[1].lower(),
                "length": int(row[2]),
                "mnemonic": row[3].lower(),
                "operands": row[4],
                "assembly": row[5],
                "flow": row[6],
                "pcode": row[7],
            })
    return metadata, records


def compare(expected: list[dict[str, object]], actual: list[dict[str, object]]) -> dict[str, object]:
    # Ghidra rebases ET_REL sections (normally .text to 0x10000), whereas
    # objdump reports section-relative addresses. Compare relative offsets.
    expected_base = min((int(record["address"]) for record in expected), default=0)
    actual_base = min((int(record["address"]) for record in actual), default=0)
    by_address = {
        int(record["address"]) - actual_base: record for record in actual
    }
    mismatches: list[dict[str, object]] = []
    aliases: list[dict[str, object]] = []
    for want in expected:
        relative_address = int(want["address"]) - expected_base
        got = by_address.get(relative_address)
        reasons: list[str] = []
        if got is None:
            reasons.append("missing")
        else:
            for field in ("bytes", "length"):
                if want[field] != got[field]:
                    reasons.append(field)
            names = (str(want["mnemonic"]), str(got["mnemonic"]))
            if names[0] != names[1]:
                if names in ALLOWED_MNEMONIC_ALIASES:
                    aliases.append({"gnu": names[0], "ghidra": names[1],
                                    "bytes": want["bytes"]})
                else:
                    reasons.append("mnemonic")
        if reasons:
            mismatches.append({"reasons": reasons, "gnu": want, "ghidra": got})
    expected_addresses = {
        int(record["address"]) - expected_base for record in expected
    }
    extras = [
        record for record in actual
        if int(record["address"]) - actual_base not in expected_addresses
    ]
    return {
        "gnu_base_address": expected_base,
        "ghidra_base_address": actual_base,
        "gnu_instruction_count": len(expected),
        "ghidra_instruction_count": len(actual),
        "matched_instruction_count": len(expected) - len(mismatches),
        "accepted_mnemonic_aliases": aliases,
        "mismatches": mismatches,
        "extra_ghidra_records": extras,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ghidra", type=Path)
    parser.add_argument("--gas-tests", type=Path)
    parser.add_argument("--toolchain-bin", type=Path)
    parser.add_argument("--output", type=Path,
                        default=ROOT / "build" / "tests" / "decode")
    parser.add_argument("--quick", action="store_true", help="run the base-ISA corpus only")
    parser.add_argument(
        "--use-compiled-languages", action="store_true",
        help="test the checked-in .sla files instead of rebuilding them",
    )
    args = parser.parse_args()

    ghidra = locate_ghidra(args.ghidra)
    gas_tests = locate_gas_tests(args.gas_tests)
    output = args.output.resolve()
    toolchain = locate_toolchain(
        args.toolchain_bin, ("mn10300-elf-as", "mn10300-elf-objdump")
    )

    if output.exists():
        shutil.rmtree(output)
    objects = output / "objects"
    dumps = output / "dumps"
    home = output / "home"
    projects = output / "projects"
    for directory in (objects, dumps, home, projects):
        directory.mkdir(parents=True, exist_ok=True)

    if not args.use_compiled_languages:
        run([str(ghidra / "support" / "sleigh"), "-a",
             str(ROOT / "data" / "languages")],
            env=isolated_ghidra_environment())

    sources = ([gas_tests / name for name in QUICK_FIXTURES] if args.quick else
               sorted(gas_tests.glob("*.s")))
    sources.append(ROOT / "tests" / "asm" / "semantics.s")
    # These exercise linker relaxation or expected assembler diagnostics rather
    # than a stable one-source instruction stream. movpc.s deliberately contains
    # invalid PC-to-data/general-register forms and is paired with movpc.l.
    sources = [path for path in sources if path.name not in {
        "movpc.s", "pr11973.s", "pr997.s", "relax.s",
    }]

    expected_by_name: dict[str, list[dict[str, object]]] = {}
    assembly_failures: dict[str, str] = {}
    assembler = toolchain / "mn10300-elf-as"
    objdump = toolchain / "mn10300-elf-objdump"
    for source in sources:
        destination = objects / f"{source.stem}.o"
        assembled = subprocess.run(
            [str(assembler), "-o", str(destination), str(source)],
            cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        if assembled.returncode:
            assembly_failures[source.name] = assembled.stdout
            continue
        dump = run([str(objdump), "-drw", str(destination)], capture=True).stdout
        (dumps / f"{source.stem}.gnu.txt").write_text(dump, encoding="utf-8")
        expected_by_name[destination.name] = parse_objdump(dump)

    if not expected_by_name:
        raise SystemExit("assembler produced no test objects")

    install_test_extension(ghidra, home)
    env = isolated_ghidra_environment(home)
    run([
        str(ghidra / "support" / "analyzeHeadless"), str(projects), "mn103-corpus",
        "-deleteProject", "-noanalysis", "-import", str(objects),
        "-recursive", "-scriptPath", str(ROOT / "tests" / "ghidra_scripts"),
        "-postScript", "MN103DumpInstructions.java", str(dumps),
    ], env=env)

    files: dict[str, object] = {}
    semantic_failures: list[str] = []
    for object_name, expected in sorted(expected_by_name.items()):
        ghidra_dump = dumps / f"{object_name}.ghidra.tsv"
        if ghidra_dump.is_file():
            metadata, actual = parse_ghidra(ghidra_dump)
            result = compare(expected, actual)
            result.update({
                "source": f"{Path(object_name).stem}.s",
                "object": object_name,
                "language": metadata.get("language", "unknown"),
                "compiler": metadata.get("compiler", "unknown"),
            })
            files[object_name] = result
            if object_name == "semantics.o":
                semantic_failures = check_semantic_pcode(actual)
        else:
            files[object_name] = {"error": "Ghidra dump missing"}

    total_expected = sum(len(records) for records in expected_by_name.values())
    total_matched = sum(
        int(result.get("matched_instruction_count", 0))
        for result in files.values() if isinstance(result, dict)
    )
    variants: dict[str, dict[str, int]] = {}
    for result in files.values():
        if not isinstance(result, dict) or "language" not in result:
            continue
        variant = variants.setdefault(str(result["language"]), {
            "file_count": 0,
            "gnu_instruction_count": 0,
            "ghidra_instruction_count": 0,
            "matched_instruction_count": 0,
            "mismatch_count": 0,
            "extra_ghidra_record_count": 0,
        })
        variant["file_count"] += 1
        variant["gnu_instruction_count"] += int(result["gnu_instruction_count"])
        variant["ghidra_instruction_count"] += int(result["ghidra_instruction_count"])
        variant["matched_instruction_count"] += int(result["matched_instruction_count"])
        variant["mismatch_count"] += len(result["mismatches"])
        variant["extra_ghidra_record_count"] += len(result["extra_ghidra_records"])
    report = {
        "schema": 1,
        "ghidra": str(ghidra),
        "toolchain_bin": str(toolchain),
        "gas_tests": str(gas_tests),
        "source_count": len(sources),
        "assembled_count": len(expected_by_name),
        "assembly_failures": assembly_failures,
        "gnu_instruction_count": total_expected,
        "matched_instruction_count": total_matched,
        "variants": variants,
        "semantic_pcode_failures": semantic_failures,
        "files": files,
    }
    report_path = output / "report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"report: {report_path}")
    print(f"GNU instructions: {total_expected}; exact address/bytes/mnemonic matches: {total_matched}")
    print(f"assembly failures: {len(assembly_failures)}")
    print(f"semantic p-code failures: {len(semantic_failures)}")
    return 0 if (total_matched == total_expected and not assembly_failures and
                 not semantic_failures) else 1


if __name__ == "__main__":
    sys.exit(main())
