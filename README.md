# GhidraMn10300

Ghidra processor module for the little-endian Matsushita/Panasonic MN103
family. It provides disassembly, control-flow analysis, p-code semantics, and
decompiler calling conventions for the base MN103 ISA and its AM33 extensions.

## Features

- Base MN1030/MN103S, AM33, and AM33-2 language variants
- Integer, DSP, and AM33-2 floating-point p-code semantics
- GNU ABI compiler specifications and DWARF register mappings
- Automatic selection for MN10300 ELF files (`EM_MN10300`)
- Explicit language selection for raw firmware images

The supported Ghidra language IDs are:

| CPU family | Ghidra language ID |
| --- | --- |
| MN1030/MN103S | `MN10300:LE:32:default` |
| MN103E/AM33 | `MN10300:LE:32:AM33` |
| AM33-2 | `MN10300:LE:32:AM33-2` |

## Ghidra compatibility

The module supports Ghidra 11.0 through 12.1.3, the latest stable release at
the time of testing.

| Ghidra versions | Support |
| --- | --- |
| 12.0–12.1 | Full support, including explicit hidden structure-return recovery |
| 11.0–11.4 | Full decoding and p-code; the older decompiler displays hidden structure-return storage as an implicit `D0` input |
| 10.4 and earlier | Unsupported: the compiler-spec parameter-rule API required by the GNU MN103 ABI is absent |

The checked-in `.sla` files use Ghidra 11.0's format, which every supported
11.x and 12.x release can read. This makes GitHub's repository ZIP directly
installable across the supported range.

## Installation

Simple repo-based installation:

1. On GitHub, click **Code → Download ZIP**. Do not unpack the downloaded file.
2. In Ghidra, choose **File → Install Extensions**.
3. Click the green **+**, select the ZIP, and confirm the installation.
4. Ghidra will report that the extension version is `@extversion@`; click
   **Install Anyway**.
5. Restart Ghidra.

`GhidraMn10300` should now appear in **File → Install Extensions…** and the
three language IDs above should be available when importing a raw binary.

If the extension manager is unavailable, extract the ZIP and move its single
`GhidraMn10300-*` directory into the `Extensions` directory below Ghidra's user
settings directory. That location is shown under **Help → Runtime Information
→ Application Layout → Settings Directory**. Restart Ghidra afterward.

### Build from source

Use a Gradle version accepted by the selected Ghidra installation; Gradle
8.14.3 is verified across the supported range. Ghidra extension archives carry
a release version, so build the ZIP against the Ghidra version that will install
it.

```sh
git clone https://github.com/txt231/GhidraMn10300.git
cd GhidraMn10300

export GHIDRA_INSTALL_DIR=/path/to/ghidra_12.1.3_PUBLIC
gradle distributeExtension
```

The installable ZIP is written to `dist/`. Install it with Ghidra's extension
manager as described above.

On Windows PowerShell, the equivalent build command is:

```powershell
gradle -PGHIDRA_INSTALL_DIR=C:\Path\To\ghidra_12.1.3_PUBLIC distributeExtension
```

## Usage

MN10300 ELF files are recognized automatically. For a raw ROM or firmware
image, select **Raw Binary** as the format and choose the appropriate language
ID from the table above. The base variant is the safest choice when the exact
core is unknown; select AM33 or AM33-2 only when the target implements those
extensions.

After import, run Ghidra's normal auto-analysis. On mixed code/data firmware,
start disassembly from verified reset vectors and function entry points instead
of treating the entire image as executable code.

## Building the language definitions

The repository includes compiled `.sla` files so an installed extension works
without a local SLEIGH compiler. During development, rebuild every language with:

```sh
"$GHIDRA_INSTALL_DIR/support/sleigh" -a data/languages
```

Then rebuild the extension ZIP.

Ghidra 11.1 introduced a compressed `.sla` format that Ghidra 11.0 cannot read.
Before committing compiled languages intended for the full supported range,
regenerate them with Ghidra 11.0.3. Newer Ghidra versions can read that format
without losing instruction or p-code semantics.

## Tests

The regression tests require Python 3, Ghidra, an `mn10300-elf` GNU toolchain,
and a binutils source checkout for its public GAS fixtures. Set the paths once:

```sh
export GHIDRA_INSTALL_DIR=/path/to/ghidra_12.1.3_PUBLIC
export MN103_TOOLCHAIN_BIN=/path/to/mn10300-elf/bin
export BINUTILS_SOURCE_DIR=/path/to/binutils-gdb

python3 tests/run_all.py --full
```

The suite compiles all SLEIGH variants, compares GNU and Ghidra decoding, and
compiles/decompiles freestanding C examples at `-O0`, `-O1`, `-O2`, and `-Os`.
Generated files stay under `build/tests/`. See [tests/README.md](tests/README.md)
for individual commands and accepted path options.

Add `--use-compiled-languages` to verify the checked-in `.sla` files without
recompiling them.

The current corpus contains 2,120 GNU instructions and 18 focused semantic
fixtures. All 2,138 match in address, encoding, length, and mnemonic, with no
p-code assertion failures.

## Known limitations

- Some Panasonic implementation-defined UDF operations are represented as
  named p-code user operations because their transformations are not publicly
  specified.
- Ghidra may need manually supplied entry points for firmware that mixes code
  and resources without symbols.
- Ghidra emits a small number of non-fatal SLEIGH warnings for
  display-only register-list constructors and unused format tables.

## Project layout

```text
data/languages/   SLEIGH sources, compiler specs, and compiled languages
ghidra_scripts/   Optional scripts shipped with the extension
tests/            Portable decoder and decompiler regression tests
```

The layout follows Ghidra's standard extension structure; `build.gradle`,
`Module.manifest`, and `extension.properties` are the extension metadata and
build entry points.

## References and provenance

The implementation was checked against:

- [Panasonic MN1030/MN103S Series Instruction Manual](https://www.bitsavers.org/components/panasonic/panaXseries/13250-040E_MN1030_MN103S_Series_Instruction_Manual.pdf)
- Panasonic MN103E Series Instruction Manual, publication 13350-020E
- [Panasonic MN103E010H/040H LSI User's Manual](https://datasheet4u.com/pdf-down/M/N/1/MN103E010H-Panasonic.pdf)
- [GNU binutils MN10300 opcode definitions](https://sourceware.org/git/?p=binutils-gdb.git;a=blob;f=opcodes/m10300-opc.c)
- [GNU MN10300 simulator descriptions](https://sourceware.org/git/?p=binutils-gdb.git;a=tree;f=sim/mn10300)
- GCC's `mn10300` backend and the Linux MN10300 port
- [shizmob/ghidra-mn102](https://github.com/shizmob/ghidra-mn102), which
  inspired the original module structure

GNU fixture sources are read from an external binutils checkout and are not
copied into this repository.
