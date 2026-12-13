// Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
// SPDX-License-Identifier: MIT
// Per ogni indirizzo in input restituisce la funzione che lo contiene (entry, dimensione, modo).
// Uso: -process <prog> -readOnly -noanalysis -postScript FnOf.java <in.txt> <out.tsv>
//@category IC7300
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.lang.Register;
import ghidra.program.model.listing.Function;
import java.io.PrintWriter;
import java.math.BigInteger;
import java.nio.file.*;

public class FnOf extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] a = getScriptArgs();
        Register tm = currentProgram.getRegister("TMode");
        try (PrintWriter w = new PrintWriter(a[1])) {
            w.println("addr\tfunction\tsize\tthumb");
            for (String l : Files.readAllLines(Paths.get(a[0]))) {
                l = l.trim(); if (l.isEmpty() || l.startsWith("#")) continue;
                Address x = currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(Long.decode(l.split("\\s+")[0]));
                Function f = getFunctionContaining(x);
                if (f == null) { w.printf("%s\t-\t-\t-%n", x); continue; }
                BigInteger v = currentProgram.getProgramContext().getValue(tm, f.getEntryPoint(), false);
                w.printf("%s\t%s\t%d\t%d%n", x, f.getEntryPoint(), f.getBody().getNumAddresses(), v != null && v.signum() != 0 ? 1 : 0);
            }
        }
    }
}
