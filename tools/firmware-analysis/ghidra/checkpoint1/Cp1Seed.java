// Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
// SPDX-License-Identifier: MIT
// Simboli upstream recuperati con provenienza nel JSON; solo progetto derivato.
//@category IC7300.Checkpoint1
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.symbol.SourceType;
import ghidra.program.model.data.DWordDataType;
import java.math.BigInteger;
import java.nio.file.*;

public class Cp1Seed extends GhidraScript {
    public void run() throws Exception {
        var context=currentProgram.getProgramContext();
        var tmode=context.getRegister("TMode");
        for (int i=0;i<8;i++) {
            Address a=toAddr(0x20005000L+i*4);
            if (getInstructionAt(a)==null) context.setValue(tmode,a,a,BigInteger.ZERO);
            disassemble(a);
            addEntryPoint(a);
        }
        for (int i=0;i<8;i++) {
            Address a=toAddr(0x20005020L+i*4);
            if (getDataAt(a)==null && getInstructionAt(a)==null) createData(a,DWordDataType.dataType);
        }
        for (String line:Files.readAllLines(Path.of(getScriptArgs()[0]))) {
            monitor.checkCancelled();
            String[] p=line.split("\t");
            Address a=toAddr(Long.decode(p[0]));
            createLabel(a,p[1],true,SourceType.USER_DEFINED);
            if (!currentProgram.getMemory().contains(a)) {println("EXTERNAL_LABEL_UNMAPPED "+line);continue;}
            setPlateComment(a,"Checkpoint 1; "+p[2]+" "+p[3]+"; upstream attribution or descriptive alias. " +
                "See docs/checkpoint1/symbols_upstream.json for exact provenance. Static evidence only.");
            if (p[2].equals("function") || p[2].equals("hook")) {
                // A32 riconosciuto separatamente da GNU objdump; non forzare l'intera immagine.
                var existing=getInstructionContaining(a);
                var mode=context.getValue(tmode,a,false);
                if (existing==null) context.setValue(tmode,a,a,BigInteger.ZERO);
                else if (!existing.getAddress().equals(a) || mode==null || mode.intValue()!=0)
                    throw new Exception("Mode conflict requiring independent bounded repair: "+a+" "+existing+" TMode="+mode);
                disassemble(a);
                if (p[2].equals("function")) {
                    var f=getFunctionAt(a);
                    if (f==null) f=createFunction(a,p[1]);
                    else f.setName(p[1],SourceType.USER_DEFINED);
                    println("SEED "+a+" "+p[1]+" function="+(f!=null));
                }
            }
        }
        addEntryPoint(toAddr(0x20005050L));
        println("CP1_SEED_OK");
    }
}
