# MN10300 Ghidra Processor Module

## Objective

Deliver a production-usable Ghidra processor module for the Matsushita/Panasonic
MN103 family, with correct disassembly, control flow, p-code semantics, compiler
models, ELF selection, packaging, and regression tests.

Do not call the module complete merely because SLEIGH compiles or a sample binary
imports. Completion requires the acceptance checks in `agents/BACKLOG.md`.

## Workspace and tools

- Module repository: `./GhidraMn10300`
- GNU binutils 2.42 source: `/tmp/binutils-2.42`
- Persistent MN103 toolchain: `/usr/local/mn10300-elf/bin` (GCC 10.2,
  assembler/linker 2.42, and the previously installed binutils utilities)
- Public predecessor material supplied by the user:
  `./mn10300_ida4.9_module_src` and
  `./mn103_ida5.0_module_dll`
- Panasonic manuals:
  - `./manuals/13250-040E_MN1030_MN103S_Series_Instruction_Manual.pdf`
  - `./manuals/MN103E_Series_Instruction_Manual_AM33.pdf`
    (Pub. No. 13350-020E; AM33-1/AM33-2/AM33-2A/AM34-1)
  - `./manuals/MN103E040H.pdf`
    (Pub. No. 23301-020E; MN103E010H/040H device/LSI manual)

The `/tmp` source checkouts are reference/build inputs, not durable project state.
Copy any test sources, generators, or documentation needed for future reproduction
into this repository, while respecting their licenses.

## Authoritative references and precedence

1. Panasonic MN1030/MN103S instruction manual (Pub. No. 13250-040E) and
   MN103E instruction manual (Pub. No. 13350-020E) for architectural behavior.
2. GNU binutils opcode tables and assembler/disassembler tests for encodings and
   accepted syntax.
3. GNU simulator `.igen` descriptions for executable semantics.
4. GCC's `mn10300` backend for ABI, calling convention, prologues, epilogues, and
   compiler-generated instruction shapes.
5. The supplied Ghidra and IDA modules as useful prior art, never as proof of
   correctness.

When references disagree, record the discrepancy and the chosen behavior in
`agents/BACKLOG.md` or a dedicated design note, and add a regression fixture.

## Engineering rules

- Keep base MN103, AM33, and AM33-2 language variants distinct.  An instruction
  must not decode for a variant that does not implement it.
- Separate decoder validation from p-code validation.  Correct printed assembly
  does not imply correct decompilation semantics.
- Prefer small named SLEIGH macros/tables and documented register aliases over
  duplicated opaque constructors.
- No `mn_todo`-style semantic placeholders in a release language.  Architecturally
  implementation-defined operations may use named userops only when documented.
- Model branch/call/return flow in SLEIGH so Ghidra creates correct references and
  functions.  Do not write an architectural PC merely to express ordinary flow.
- Compiler specs must be justified by generated GCC examples. Any separate
  vendor ABI must also be justified by firmware call-site evidence.
- Keep device-specific MMIO symbols out of the generic processor specification.
  Put them in an optional device profile or loader script.
- Preserve user changes and keep generated build/cache files out of version
  control.
- Update `agents/BACKLOG.md` whenever a milestone, blocker, test count, or major design
  decision changes.

## Required validation loop

1. Compile every `.slaspec` with the oldest and newest supported Ghidra releases,
   enabling useful warnings during development. Generate checked-in `.sla` files
   with Ghidra 11.0.3 so every supported release can read them.
2. Assemble the GNU MN10300 GAS test corpus for the appropriate CPU variants.
3. Compare Ghidra instruction lengths, mnemonics, operands, and flow against GNU
   objdump, with a checked-in normalization policy for harmless syntax differences.
4. Exercise p-code for arithmetic flags, memory widths/addressing, register lists,
   calls, returns, and variant-specific operations.
5. Compile curated C fixtures at multiple optimization levels and inspect Ghidra
   decompiler output for recognizable control flow, parameters, return values, and
   stack variables.
6. Build and smoke-test installable extension archives against the oldest and
   newest supported Ghidra releases; run the full release matrix before a release.

## Compatibility and packaging environment

Ghidra 11.0 is the compatibility floor because 10.4 lacks the compiler-spec
model-rule and hidden-return API required for the GNU MN103 ABI. Ghidra 11's
decompiler renders hidden structure returns implicitly through D0; Ghidra 12
names the hidden return-storage parameter explicitly. Both forms are covered by
the C regression.

Gradle 8.14.3 is verified to produce and smoke-test archives for Ghidra 11.0.3
through 12.1.3. Gradle 9.4.1 is incompatible with Ghidra's
`support/buildExtension.gradle` and is not supported. Use a pinned Gradle 8.x
release for packaging and keep archives free of agent materials, tests, and
generated regression results.
