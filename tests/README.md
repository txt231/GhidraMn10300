# Regression tests

Run the smoke suite with:

```sh
python3 tests/run_all.py
```

Add `--full` to use every applicable GNU GAS MN10300 fixture instead of the
smaller base-ISA smoke set:

```sh
python3 tests/run_all.py --full
```

The runners discover their dependencies through these environment variables:

- `GHIDRA_INSTALL_DIR` — unpacked Ghidra installation
- `MN103_TOOLCHAIN_BIN` — directory containing `mn10300-elf-*` programs
- `BINUTILS_SOURCE_DIR` — binutils source checkout

You can instead pass `--ghidra`, `--toolchain-bin`, and `--gas-tests` on the
command line. Test products and isolated Ghidra user directories are created
under `build/tests/`.

## Decoder and p-code suite

```sh
python3 tests/run_regression.py --quick
python3 tests/run_regression.py
```

The runner compiles every language definition, assembles the GNU fixtures in
place, imports the resulting relocatable ELFs, and compares instruction
addresses, bytes, lengths, and mnemonics. `tests/asm/semantics.s` adds focused
p-code assertions for arithmetic flags, memory access, calls, returns, and
exception flow.

Pass `--use-compiled-languages` to `run_regression.py` or `run_all.py` to test
the checked-in `.sla` files exactly as a release or repository ZIP will use
them. Without that option, the selected Ghidra installation recompiles the
languages first.

GNU objdump uses generic `udfXX` names for some MN103S/AM30 operations for
which GNU `as` accepts Panasonic names such as `putx`, `getx`, `mulq`, `sat16`,
and `bsch`. The report records these known aliases while still requiring exact
addresses, encodings, and instruction lengths.

## C/decompiler suite

```sh
python3 tests/run_c_regression.py
```

This compiles the freestanding C fixture at `-O0`, `-O1`, `-O2`, and `-Os`,
imports each ELF, and checks the decompiler output for the expected calling
convention, scalar and structure returns, pointers, and multi-argument calls.
The assertions account for Ghidra 11's older rendering of hidden structure
return storage while still requiring the underlying ABI locations and writes.
