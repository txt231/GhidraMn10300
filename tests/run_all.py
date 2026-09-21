#!/usr/bin/env python3
"""Run the MN103 processor-module regression suites sequentially."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run(command: list[str]) -> int:
    print("+", " ".join(command), flush=True)
    return subprocess.run(command, cwd=ROOT).returncode


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true",
                        help="use the complete GNU GAS corpus instead of the smoke corpus")
    parser.add_argument("--ghidra", type=Path)
    parser.add_argument("--toolchain-bin", type=Path)
    parser.add_argument("--gas-tests", type=Path)
    parser.add_argument(
        "--use-compiled-languages", action="store_true",
        help="test the checked-in .sla files instead of rebuilding them",
    )
    args = parser.parse_args()

    common_ghidra = ["--ghidra", str(args.ghidra)] if args.ghidra else []
    common_toolchain = (["--toolchain-bin", str(args.toolchain_bin)]
                        if args.toolchain_bin else [])

    decode = [sys.executable, "tests/run_regression.py", *common_ghidra,
              *common_toolchain]
    if args.gas_tests:
        decode += ["--gas-tests", str(args.gas_tests)]
    if args.use_compiled_languages:
        decode.append("--use-compiled-languages")
    if not args.full:
        decode.append("--quick")

    suites: list[tuple[str, list[str]]] = [
        ("decode", decode),
        ("c", [sys.executable, "tests/run_c_regression.py", *common_ghidra,
               *common_toolchain]),
    ]
    statuses: dict[str, int] = {}
    for name, command in suites:
        statuses[name] = run(command)

    output = ROOT / "build" / "tests" / "suite.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"schema": 1, "suites": statuses}, indent=2) + "\n",
                      encoding="utf-8")
    print(f"suite report: {output}")
    return 0 if all(status == 0 for status in statuses.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
