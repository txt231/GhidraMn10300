// Decompile every discovered function and write stable text fixtures.
// @category MN103

import java.io.BufferedWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;

import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import ghidra.program.model.listing.Parameter;

public class MN103DecompileFunctions extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length != 1) {
            throw new IllegalArgumentException("usage: MN103DecompileFunctions.java OUTPUT_DIR");
        }

        Path outputDir = Paths.get(args[0]);
        Files.createDirectories(outputDir);
        String filename = currentProgram.getName().replaceAll("[^A-Za-z0-9_.-]", "_") + ".c";
        Path output = outputDir.resolve(filename);

        DecompInterface decompiler = new DecompInterface();
        decompiler.toggleCCode(true);
        decompiler.toggleSyntaxTree(true);
        if (!decompiler.openProgram(currentProgram)) {
            throw new IllegalStateException(decompiler.getLastMessage());
        }

        int functionCount = 0;
        int completedCount = 0;
        try (BufferedWriter writer = Files.newBufferedWriter(
                output, StandardCharsets.UTF_8)) {
            writer.write("/* program: " + currentProgram.getName() + " */\n");
            FunctionIterator functions = currentProgram.getFunctionManager().getFunctions(true);
            while (functions.hasNext() && !monitor.isCancelled()) {
                Function function = functions.next();
                functionCount++;
                writer.write("\n/* function: " + function.getName() + " @ " +
                    function.getEntryPoint() + " */\n");
                writer.write("/* return: " + function.getReturnType().getDisplayName() + " " +
                    function.getReturn().getVariableStorage() + " */\n");
                for (Parameter parameter : function.getParameters()) {
                    writer.write("/* parameter: " + parameter.getName() + " " +
                        parameter.getDataType().getDisplayName() + " " +
                        parameter.getVariableStorage() + " */\n");
                }
                DecompileResults result = decompiler.decompileFunction(function, 60, monitor);
                if (result.decompileCompleted() && result.getDecompiledFunction() != null) {
                    completedCount++;
                    writer.write(result.getDecompiledFunction().getC());
                    writer.write("\n");
                }
                else {
                    writer.write("/* DECOMPILE_ERROR: " + result.getErrorMessage() + " */\n");
                }
            }
        }
        finally {
            decompiler.dispose();
        }

        println("MN103_DECOMPILE=" + output + " functions=" + functionCount +
            " completed=" + completedCount);
    }
}
