# MN10300 Ghidra Module Research Ledger

This is the live implementation and evidence ledger.  Tick an item only when the
corresponding artifact or reproducible test exists in the repository.

## Current baseline

- [x] Confirm all three language specifications compile with every supported
  Ghidra generation through 12.1.3.
- [x] Confirm an MN10300 bare-metal GCC can build suitable test ELFs.
- [x] Establish durable project instructions and backlog.

Current findings (2026-09-21):

- The module now exposes separately gated base MN103, AM33, and AM33-2 languages.
- All three languages compile with Ghidra 11.0.3 through 12.1.3. Current
  diagnostics are 47
  display-only/empty register-list constructors, 10 (base) or 13 (AM33 variants)
  unnecessary conversions, and a small set of unused immediate/address tables.
- The decoder regression matches exactly (2138/2138): 2120 public GNU fixtures
  (base 363, AM33 463, and AM33-2 1294) plus 18 checked-in semantic fixtures.
  There are no extra Ghidra instruction records, assembly failures, or
  semantic-p-code assertion failures.
- Base p-code bugs in memory widths/addressing, carry/borrow, logical/bit flags,
  shifts/rotates, divide, register-list handling, and call/return modeling have
  been corrected and covered by targeted assertions. AM33 integer/DSP and
  AM33-2 floating operations now emit p-code without `mn_todo` placeholders.
- Generic CPU state no longer contains the predecessor module's device-specific
  MMIO map.
- The GCC ABI compiler specs are validated by linked debug C ELFs at `-O0`,
  `-O1`, `-O2`, and `-Os`, including scalar, pointer, 64-bit, stack-argument, and
  hidden structure returns.
- GCC 10.2 and its target support are installed persistently locally at
  `/usr/local/mn10300-elf`; the full decode and C suites pass against that path.
- A complete MN103E instruction reference is now available locally as Panasonic
  Pub. No. 13350-020E; the supplied Pub. No. 23301-020E is the complementary
  MN103E010H/040H LSI/device manual.
- The checked-in `.sla` files are generated with Ghidra 11.0.3, whose language
  format is accepted unchanged by every tested Ghidra release through 12.1.3.
  Newer generated formats are not readable by 11.0. Ghidra 10.4 cannot load the
  compiler spec because its schema lacks the model-rule and hidden-return API;
  retaining the correct ABI makes Ghidra 11.0 the deliberate support boundary.
- A no-recompile matrix on Ghidra 11.0.3, 11.1.2, 11.2.1, 11.3.2, 11.4.3,
  12.0.4, 12.1.2, and 12.1.3 passes all 2,138 decoder comparisons, all semantic
  p-code assertions, and all four C optimization profiles on every release.
- Gradle 8.14.3 successfully builds and archive-smoke-tests the extension against
  every release in that matrix. Gradle 9.4.1 remains incompatible with Ghidra's
  build script and is not supported.
- GitHub-shaped repository ZIPs install directly through Ghidra's extension
  mechanism on both 11.0.3 and 12.1.3. After restart, each endpoint discovers
  the checked-in language and imports the MN103 semantic fixture successfully;
  no maintainer-published release archive is required.
## Milestone 1: reproducible harness

- [x] Add a single documented test entry point.
- [x] Pin or discover a durable MN10300 assembler, linker, objdump, and C compiler.
- [x] Add a Ghidra-side instruction dump script reporting address, bytes, length,
  mnemonic, operands, and flow type.
- [x] Add objdump/Ghidra normalization and comparison tooling.
- [x] Save a machine-readable baseline report for each ISA variant.
- [x] Add p-code inspection/assertion tooling independent of printed disassembly.
- [x] Add C fixtures covering calls, switches, loops, signed/unsigned arithmetic,
  structures, byte/halfword access, indirect calls, and prologue/epilogue forms.

## Milestone 2: language architecture

- [x] Decide and document supported variants and exact naming.
- [x] Split common definitions from base MN103, AM33, and AM33-2 constructors.
- [x] Add separate `.slaspec`, `.sla`, and `.ldefs` entries per supported variant.
- [ ] Correct register sizes, overlaps, aliases, groups, and status-bit definitions.
- [ ] Replace opaque/reused token layout with documented instruction-format tokens.
- [x] Remove generic-CPU dependence on device-specific MMIO declarations.
- [x] Add valid ELF opinions for EM_MN10300 and external-tool mappings.

## Milestone 3: base MN103 decode and semantics

- [x] Match the base GNU assembler/disassembler corpus for encodings and lengths.
- [x] Correct all load/store widths and effective-address forms.
- [x] Correct moves and special-register transfers.
- [x] Correct add/subtract/compare, carry, overflow, zero, and negative flags.
- [x] Correct logical, bit-test, bit-set, and bit-clear operations.
- [x] Correct shifts, rotates, sign/zero extension, saturation, and bit search.
- [x] Correct multiply/divide and extended accumulator behavior.
- [x] Correct all conditional/unconditional branch flow.
- [x] Correct calls, returns, traps, interrupts, loops, and link registers.
- [x] Decode GNU `break`/Panasonic `PI` and model its terminal TBR+8 exception
  flow and saved stack frame.
- [x] Fully model register-list push/pop ordering and stack deltas.
- [x] Remove every base `mn_todo` placeholder.

## Milestone 4: AM33 and AM33-2

- [x] Match AM33 GNU corpus for encodings, lengths, and variant gating.
- [x] Implement all AM33 general-register and extended-register operations.
- [x] Implement AM33 addressing, post-increment, RI-indexed, and absolute forms.
- [x] Implement multiply-accumulate and dual multiply/accumulate families.
- [x] Match AM33-2 GNU corpus, including parallel/combined operations.
- [x] Implement floating-point register model, FPCR, operations, conversions,
  comparisons, and exception-relevant state supported by the architecture.
- [ ] Document any architecturally undefined/custom Panasonic opcodes separately.
- [x] Remove every AM33/AM33-2 `mn_todo` placeholder.

## Milestone 5: ABI and decompiler quality

- [x] Derive GCC ABI parameter, return, stack, alignment, clobber, and preserved
  register rules from GCC source and generated examples.
- [x] Implement GCC compiler spec and validate it at `-O0`, `-O1`, `-O2`, and `-Os`.
- [ ] Determine whether the Panasonic firmware ABI differs; implement a separate
  compiler spec only where firmware evidence supports it.
- [x] Verify stack recovery across `movm`, `call`, `calls`, `ret`, `retf`, and
  `rets` families.
- [x] Verify decompiled parameters, scalar/pointer returns, indirect calls,
  switch recovery, and stack locals on the C fixtures.

## Milestone 6: release

- [x] Replace the unfinished README with supported variants, limitations, install,
  build, test, and firmware-import documentation.
- [x] Make SLEIGH diagnostics free of unexplained conflicts and release-blocking
  warnings.
- [x] Provide reproducible extension archive builds for Ghidra 11.0 through
  12.1.3.
- [x] Install the archive into an isolated Ghidra user environment and smoke-test
  language discovery, ELF import, analysis, listing, p-code, and decompiler.
- [x] Run the complete non-firmware regression suite from isolated
  checkout-equivalent trees across the supported-version matrix.
- [x] Audit `git diff`, generated artifacts, and repository cleanliness.

## Completion gate

The project is complete only when all release items and all applicable ISA/ABI
items above are checked, with test evidence. Any intentionally unsupported
instruction or architectural feature must be explicitly scoped, justified, and
represented by a failing/skip test and a documented limitation; “decodes most
inputs” is not sufficient.
