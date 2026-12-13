// Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
// SPDX-License-Identifier: MIT
// Chiusura per radice nel codice SQ6EMM e riferimenti esterni per radice.
// Uso: -process 705sq-main.bin -noanalysis -postScript SvcMap.java <roots.tsv> <outdir> <tbl_lo_hex> <tbl_hi_hex>
// roots.tsv: nome<TAB>addr_hex (bit0=1 -> Thumb). Le radici rt.* seguono solo le CALL (niente puntatori a
// funzione), per non inglobare il loader attraverso le tabelle di callback.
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

public class SvcMap extends GhidraScript {
    long[][] NEW = {{0x2036a1a0L, 0x2037fc00L}, {0x202ef000L, 0x202ef510L}, {0x202f3238L, 0x202f77b8L}};
    boolean inNew(long a) { for (long[] r : NEW) if (a >= r[0] && a < r[1]) return true; return false; }
    boolean external(long a) { return (a >= 0x20005000L && a < 0x2036a1a0L && !inNew(a)) || (a >= 0x2037fc00L && a < 0x30000000L); }
    Address A(long v) { return currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(v); }

    Function ensure(long raw) throws Exception {
        boolean thumb = (raw & 1) == 1;
        Address d = A(raw & ~1L);
        Listing L = currentProgram.getListing();
        if (L.getInstructionAt(d) == null) {
            DisassembleCommand dc = new DisassembleCommand(d, null, true);
            dc.setInitialContext(new RegisterValue(currentProgram.getRegister("TMode"), BigInteger.valueOf(thumb ? 1 : 0)));
            dc.applyTo(currentProgram, monitor);
        }
        Function f = getFunctionAt(d);
        if (f == null && L.getInstructionAt(d) != null) {
            new CreateFunctionCmd(d).applyTo(currentProgram, monitor);
            f = getFunctionAt(d);
        }
        return f;
    }

    @Override
    public void run() throws Exception {
        String[] a = getScriptArgs();
        Path out = Paths.get(a[1]); Files.createDirectories(out);
        long tlo = Long.decode(a[2]), thi = Long.decode(a[3]);
        List<String[]> roots = new ArrayList<>();
        for (String l : Files.readAllLines(Paths.get(a[0]))) if (!l.isBlank() && !l.startsWith("#")) roots.add(l.split("\t"));
        int tx = currentProgram.startTransaction("svcmap");
        try { for (String[] r : roots) ensure(Long.decode(r[1])); analyzeChanges(currentProgram); }
        finally { currentProgram.endTransaction(tx, true); }

        Listing L = currentProgram.getListing();
        ReferenceManager rm = currentProgram.getReferenceManager();
        Map<Long, Set<String>> extRoots = new TreeMap<>();
        Map<Long, String> extKind = new HashMap<>();
        PrintWriter da = new PrintWriter(out.resolve("data_access.tsv").toFile());
        da.println("root\taddr\tkind\tfrom");
        try (PrintWriter cw = new PrintWriter(out.resolve("closure.tsv").toFile())) {
            cw.println("root\tfunctions\tinstructions\tunresolved_indirect");
            for (String[] r : roots) {
                Function f0 = getFunctionAt(A(Long.decode(r[1]) & ~1L));
                Deque<Function> q = new ArrayDeque<>(); Set<Address> seen = new HashSet<>();
                if (f0 != null) { q.add(f0); seen.add(f0.getEntryPoint()); }
                int ni = 0, ind = 0;
                while (!q.isEmpty()) {
                    Function f = q.poll();
                    for (Instruction ins : L.getInstructions(f.getBody(), true)) {
                        ni++;
                        String mn = ins.getMnemonicString().toLowerCase();
                        if ((mn.startsWith("blx") || mn.startsWith("bx")) && ins.getNumOperands() == 1
                            && ins.getOpObjects(0).length > 0 && ins.getOpObjects(0)[0] instanceof Register
                            && !((Register) ins.getOpObjects(0)[0]).getName().equals("lr")) ind++;
                        for (Reference ref : rm.getReferencesFrom(ins.getAddress())) {
                            long t = ref.getToAddress().getOffset();
                            RefType rt = ref.getReferenceType();
                            List<Long> targets = new ArrayList<>(); List<String> kinds = new ArrayList<>();
                            targets.add(t); kinds.add(rt.isCall() ? "CALL" : rt.isFlow() ? "FLOW" : rt.isWrite() ? "WRITE" : rt.isRead() ? "READ" : "DATA");
                            if (rt.isRead() && mn.startsWith("ldr")) {
                                try { long v = currentProgram.getMemory().getInt(ref.getToAddress()) & 0xFFFFFFFFL;
                                      targets.add(v); kinds.add("PTR"); } catch (Exception e) { }
                            }
                            for (int k = 0; k < targets.size(); k++) {
                                long x = targets.get(k);
                                String kd = kinds.get(k);
                                if (!kd.equals("CALL") && !kd.equals("FLOW") && x >= 0x20000000L && x < 0x30000000L
                                    && !(kd.equals("PTR") && (x & 1) == 1 && inNew(x)))
                                    da.printf("%s\t%#x\t%s\t%s%n", r[0], x, kd, ins.getAddress());
                                if (inNew(x) && (kinds.get(k).equals("CALL") || kinds.get(k).equals("PTR") && (x & 1) == 1 && !r[0].startsWith("rt."))) {
                                    Function g = getFunctionAt(A(x & ~1L));
                                    if (g == null && kinds.get(k).equals("PTR")) {
                                        int t2 = currentProgram.startTransaction("ptr");
                                        try { g = ensure(x); } finally { currentProgram.endTransaction(t2, true); }
                                    }
                                    if (g != null && seen.add(g.getEntryPoint())) q.add(g);
                                } else if (external(x)) {
                                    extRoots.computeIfAbsent(x, z -> new TreeSet<>()).add(r[0]);
                                    String kk = kinds.get(k);
                                    extKind.merge(x, kk, (p, n) -> p.contains(n) ? p : p + "+" + n);
                                }
                                if (x >= tlo && x < thi && rt.isWrite())
                                    extRoots.computeIfAbsent(-x, z -> new TreeSet<>()).add(r[0] + "@" + ins.getAddress());
                            }
                        }
                    }
                }
                cw.printf("%s\t%d\t%d\t%d%n", r[0], seen.size(), ni, ind);
            }
        }
        da.close();
        try (PrintWriter w = new PrintWriter(out.resolve("ext_by_root.tsv").toFile());
             PrintWriter tw = new PrintWriter(out.resolve("table_writes.tsv").toFile())) {
            w.println("target\tkind\troots");
            tw.println("table_addr\twriters");
            for (Map.Entry<Long, Set<String>> e : extRoots.entrySet()) {
                if (e.getKey() < 0) tw.printf("%#x\t%s%n", -e.getKey(), String.join(",", e.getValue()));
                else w.printf("%#x\t%s\t%s%n", e.getKey(), extKind.get(e.getKey()), String.join(",", e.getValue()));
            }
        }
        // scrittori della tabella svc da qualsiasi punto del codice (riferimenti verso il range)
        try (PrintWriter tw = new PrintWriter(new FileWriter(out.resolve("table_refs_all.tsv").toFile()))) {
            for (Address x = A(tlo); x.getOffset() < thi; x = x.add(4))
                for (Reference ref : rm.getReferencesTo(x)) {
                    Function f = getFunctionContaining(ref.getFromAddress());
                    tw.printf("%s\t%s\t%s\t%s%n", x, ref.getFromAddress(), ref.getReferenceType(), f == null ? "-" : f.getEntryPoint());
                }
        }
        println("SVCMAP: radici=" + roots.size() + " esterni=" + extRoots.keySet().stream().filter(k -> k > 0).count());
    }
}
