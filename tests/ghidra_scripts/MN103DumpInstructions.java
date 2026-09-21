/*
 * Headless regression helper for the MN10300 processor module.
 *
 * Linear-disassembles every executable memory block and writes a deterministic
 * tab-separated record for each decoded instruction or undecodable byte.
 *
 * @category MN10300
 */

import java.io.File;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;

import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.lang.CompilerSpec;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.pcode.PcodeOp;

public class MN103DumpInstructions extends GhidraScript {

    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length != 1) {
            throw new IllegalArgumentException("usage: MN103DumpInstructions <output-directory>");
        }

        File outputDirectory = new File(args[0]);
        if (!outputDirectory.isDirectory() && !outputDirectory.mkdirs()) {
            throw new IllegalArgumentException("cannot create output directory: " + outputDirectory);
        }

        File output = new File(outputDirectory, safeName(currentProgram.getName()) + ".ghidra.tsv");
        try (PrintWriter writer = new PrintWriter(output, StandardCharsets.UTF_8)) {
            CompilerSpec compiler = currentProgram.getCompilerSpec();
            writer.printf("#program\t%s%n", clean(currentProgram.getName()));
            writer.printf("#language\t%s%n", currentProgram.getLanguageID());
            writer.printf("#compiler\t%s%n", compiler.getCompilerSpecID());
            writer.println("#address\tbytes\tlength\tmnemonic\toperands\tassembly\tflow\tpcode");

            Memory memory = currentProgram.getMemory();
            Listing listing = currentProgram.getListing();
            for (MemoryBlock block : memory.getBlocks()) {
                if (!block.isExecute() || !block.isInitialized()) {
                    continue;
                }
                linearDisassemble(block, listing, writer);
            }
        }
        println("MN103_DUMP=" + output.getAbsolutePath());
    }

    private void linearDisassemble(MemoryBlock block, Listing listing, PrintWriter writer)
            throws Exception {
        Address address = block.getStart();
        Address end = block.getEnd();
        AddressSet blockSet = new AddressSet(address, end);

        while (address != null && address.compareTo(end) <= 0) {
            monitor.checkCancelled();

            Instruction containing = listing.getInstructionContaining(address);
            if (containing != null && !containing.getAddress().equals(address)) {
                address = containing.getMaxAddress().next();
                continue;
            }

            Instruction instruction = listing.getInstructionAt(address);
            if (instruction == null) {
                DisassembleCommand command = new DisassembleCommand(address, blockSet, true);
                command.applyTo(currentProgram, monitor);
                instruction = listing.getInstructionAt(address);
            }

            if (instruction == null) {
                byte value = currentProgram.getMemory().getByte(address);
                writer.printf("%s\t%02x\t1\t<UNDEFINED>\t\t<UNDEFINED>\tINVALID\t%n",
                    address, value & 0xff);
                address = address.next();
                continue;
            }

            writer.printf("%s\t%s\t%d\t%s\t%s\t%s\t%s\t%s%n",
                instruction.getAddress(), bytes(instruction.getBytes()), instruction.getLength(),
                clean(instruction.getMnemonicString()), operands(instruction), clean(instruction.toString()),
                clean(instruction.getFlowType().toString()), pcode(instruction));
            address = instruction.getMaxAddress().next();
        }
    }

    private static String operands(Instruction instruction) {
        StringBuilder result = new StringBuilder();
        for (int i = 0; i < instruction.getNumOperands(); ++i) {
            if (i != 0) {
                result.append(',');
            }
            result.append(instruction.getDefaultOperandRepresentation(i));
        }
        return clean(result.toString());
    }

    private static String pcode(Instruction instruction) {
        StringBuilder result = new StringBuilder();
        for (PcodeOp operation : instruction.getPcode()) {
            if (result.length() != 0) {
                result.append(" | ");
            }
            result.append(operation);
        }
        return clean(result.toString());
    }

    private static String bytes(byte[] values) {
        StringBuilder result = new StringBuilder(values.length * 2);
        for (byte value : values) {
            result.append(String.format("%02x", value & 0xff));
        }
        return result.toString();
    }

    private static String clean(String value) {
        return value.replace('\t', ' ').replace('\r', ' ').replace('\n', ' ');
    }

    private static String safeName(String value) {
        return value.replaceAll("[^A-Za-z0-9._-]", "_");
    }
}
