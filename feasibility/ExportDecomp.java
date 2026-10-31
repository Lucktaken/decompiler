import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import java.io.*;
import java.util.Iterator;

public class ExportDecomp extends GhidraScript {
    public void run() throws Exception {
        String outPath = System.getenv("DECOMP_OUT");
        if (outPath == null) { outPath = "/tmp/decomp_out.c"; }
        DecompInterface ifc = new DecompInterface();
        ifc.openProgram(currentProgram);
        PrintWriter out = new PrintWriter(new FileWriter(outPath));
        Iterator<Function> it = currentProgram.getFunctionManager().getFunctions(true);
        int count = 0;
        while (it.hasNext()) {
            Function f = it.next();
            if (f.isThunk()) { continue; }
            DecompileResults res = ifc.decompileFunction(f, 120, monitor);
            out.println("/*FUNC " + f.getName() + " */");
            if (res != null && res.getDecompiledFunction() != null) {
                out.println(res.getDecompiledFunction().getC());
            } else {
                out.println("/* FAILED */");
            }
            count++;
        }
        out.close();
        println("EXPORTED " + count + " functions to " + outPath);
    }
}
