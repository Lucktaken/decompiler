//@category SI670
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.stream.Stream;

/** The evaluation supplies exactly a function address, including for stripped objects. */
public class ExportTarget extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        Path manifest = Path.of(args[0]);
        Path output = Path.of(args[1]);
        String binary = currentProgram.getName();
        Path source = output.resolve(binary + ".c");
        Path status = output.resolve(binary + ".status");
        Path started = output.resolve(binary + ".start");
        long relative;
        try (Stream<String> lines = Files.lines(manifest)) {
            relative = lines.map(line -> line.split("\t")).filter(parts -> parts[0].equals(binary))
                .findFirst().map(parts -> Long.parseUnsignedLong(parts[1], 16)).orElseThrow();
        }
        Address address = currentProgram.getImageBase().add(relative);
        if (args[2].equals("seed")) {
            Files.writeString(started, Long.toString(System.currentTimeMillis()));
            if (getFunctionAt(address) == null) {
                disassemble(address);
                createFunction(address, null);
            }
            return;
        }
        long time = Files.exists(started) ? Long.parseLong(Files.readString(started)) : System.currentTimeMillis();
        Function target = getFunctionAt(address);
        if (target == null) {
            writeStatus(status, "not_found", time);
            return;
        }
        DecompInterface decompiler = new DecompInterface();
        try {
            if (!decompiler.openProgram(currentProgram)) {
                writeStatus(status, "decompiler_error", time);
                return;
            }
            DecompileResults result = decompiler.decompileFunction(target, Integer.parseInt(args[3]), monitor);
            if (result == null || !result.decompileCompleted() || result.getDecompiledFunction() == null) {
                writeStatus(status, "decompiler_error", time);
                return;
            }
            Files.writeString(source, "/*FUNC " + target.getName() + " */\n" + result.getDecompiledFunction().getC());
            writeStatus(status, "ok", time);
        } finally {
            decompiler.dispose();
        }
    }

    private void writeStatus(Path path, String status, long started) throws IOException {
        Files.writeString(path, status + "\t" + (System.currentTimeMillis() - started) + "\n");
    }
}
