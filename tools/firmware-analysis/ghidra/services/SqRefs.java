// Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
// SPDX-License-Identifier: MIT
// Estrae i riferimenti dal codice SQ6EMM verso il firmware stock 705.
// Uso: -process 705sq-main.bin -noanalysis -postScript SqRefs.java <hooks.tsv> <outdir>
// hooks.tsv: dest<TAB>mode(A|T)<TAB>callsite[,callsite...]
//@category IC7300
import ghidra.app.script.GhidraScript;
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.cmd.function.CreateFunctionCmd;
import ghidra.program.model.address.*;
import ghidra.program.model.lang.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import java.io.*;
import java.math.BigInteger;
import java.nio.file.*;
import java.util.*;

public class SqRefs extends GhidraScript {
    long[][] NEW = {{0x2036a1a0L, 0x2037fc00L}, {0x202ef000L, 0x202ef510L}, {0x202f3238L, 0x202f77b8L}};
    long STOCK_LO = 0x20005000L, STOCK_HI = 0x2036a1a0L;

    boolean inNew(long a) { for (long[] r : NEW) if (a >= r[0] && a < r[1]) return true; return false; }
    boolean inStock(long a) { return a >= STOCK_LO && a < STOCK_HI && !inNew(a); }
    // RAM oltre l'immagine patchata (bss/heap stock): incluso come target esterno
    boolean external(long a) { return inStock(a) || (a >= 0x2037fc00L && a < 0x30000000L); }
    Address A(long v) { return currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(v); }

    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length != 2) { printerr("args: hooks.tsv outdir"); return; }
        Path out = Paths.get(args[1]); Files.createDirectories(out);
        Listing L = currentProgram.getListing();
        Register tmode = currentProgram.getRegister("TMode");
        List<String[]> hooks = new ArrayList<>();
        for (String line : Files.readAllLines(Paths.get(args[0]))) {
            if (line.isBlank() || line.startsWith("#")) continue;
            hooks.add(line.split("\t"));
        }
        int tx = currentProgram.startTransaction("sqrefs");
        try {
            for (String[] h : hooks) {
                Address d = A(Long.decode(h[0]));
                if (L.getInstructionAt(d) == null) {
                    AddressSet s = new AddressSet(d);
                    DisassembleCommand dc = new DisassembleCommand(d, null, true);
                    dc.setInitialContext(new RegisterValue(tmode, BigInteger.valueOf(h[1].equals("T") ? 1 : 0)));
                    dc.applyTo(currentProgram, monitor);
                }
                if (getFunctionAt(d) == null) new CreateFunctionCmd(d).applyTo(currentProgram, monitor);
            }
            analyzeChanges(currentProgram);
        } finally { currentProgram.endTransaction(tx, true); }

        // 1) hook: funzione stock che ospita il call site
        try (PrintWriter w = new PrintWriter(out.resolve("hooks_ctx.tsv").toFile())) {
            w.println("dest\tmode\tcallsite\thost_function\thost_entry\tdest_function_size");
            for (String[] h : hooks) {
                Function df = getFunctionAt(A(Long.decode(h[0])));
                long size = df == null ? -1 : df.getBody().getNumAddresses();
                for (String cs : h[2].split(",")) {
                    Function hf = getFunctionContaining(A(Long.decode(cs)));
                    w.printf("%s\t%s\t%s\t%s\t%s\t%d%n", h[0], h[1], cs,
                        hf == null ? "-" : hf.getName(), hf == null ? "-" : hf.getEntryPoint(), size);
                }
            }
        }
        // 2) riferimenti dal codice nuovo verso stock
        ReferenceManager rm = currentProgram.getReferenceManager();
        Map<Long, Set<String>> byTarget = new TreeMap<>();
        Map<Long, String> kind = new HashMap<>();
        int code = 0;
        for (long[] r : NEW) {
            InstructionIterator it = L.getInstructions(new AddressSet(A(r[0]), A(r[1] - 1)), true);
            while (it.hasNext()) {
                Instruction ins = it.next(); code++;
                for (Reference ref : rm.getReferencesFrom(ins.getAddress())) {
                    long t = ref.getToAddress().getOffset();
                    if (ref.getReferenceType().isRead() && ins.getMnemonicString().toLowerCase().startsWith("ldr")) {
                        try {
                            long v = currentProgram.getMemory().getInt(ref.getToAddress()) & 0xFFFFFFFFL;
                            if (external(v)) {
                                byTarget.computeIfAbsent(v, x -> new TreeSet<>()).add(ins.getAddress().toString());
                                kind.merge(v, "PTR", (x, y) -> x.contains(y) ? x : x + "+" + y);
                            }
                        } catch (Exception ex) { }
                    }
                    if (!external(t)) continue;
                    byTarget.computeIfAbsent(t, k -> new TreeSet<>()).add(ins.getAddress().toString());
                    String k = ref.getReferenceType().isCall() ? "CALL" : ref.getReferenceType().isFlow() ? "FLOW" :
                               ref.getReferenceType().isWrite() ? "WRITE" : ref.getReferenceType().isRead() ? "READ" : "DATA";
                    kind.merge(t, k, (a, b) -> a.contains(b) ? a : a + "+" + b);
                }
            }
        }
        try (PrintWriter w = new PrintWriter(out.resolve("sq_refs_to_stock.tsv").toFile())) {
            w.println("target\tkind\tis_function\tfunction\tn_from\tfrom_sample");
            for (Map.Entry<Long, Set<String>> e : byTarget.entrySet()) {
                Address t = A(e.getKey());
                Function f = getFunctionAt(t);
                Function c = f == null ? getFunctionContaining(t) : f;
                Iterator<String> fs = e.getValue().iterator();
                w.printf("%s\t%s\t%s\t%s\t%d\t%s%n", t, kind.get(e.getKey()), f != null,
                    c == null ? "-" : c.getName() + "@" + c.getEntryPoint(), e.getValue().size(), fs.next());
            }
        }
        long calls = kind.values().stream().filter(k -> k.contains("CALL")).count();
        println(String.format("SQREFS: istruzioni nuove disassemblate=%d target stock distinti=%d di cui call=%d",
            code, byTarget.size(), calls));
    }
}
