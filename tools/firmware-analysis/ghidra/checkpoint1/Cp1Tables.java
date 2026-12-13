// Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
// SPDX-License-Identifier: MIT
// Tipi limitati ai campi puntatore confermati dalle strutture upstream e dai byte.
//@category IC7300.Checkpoint1
import ghidra.app.script.GhidraScript;
import ghidra.program.model.data.PointerDataType;
import ghidra.program.model.data.Undefined;
import java.nio.file.*;

public class Cp1Tables extends GhidraScript {
    public void run() throws Exception {
        int n=0;
        for(String line:Files.readAllLines(Path.of(getScriptArgs()[0]))) {
            var a=toAddr(Long.decode(line.split("\t")[0]));
            if(getInstructionContaining(a)!=null) throw new Exception("Pointer/code conflict: "+a);
            clearListing(a,a.add(3));
            createData(a,PointerDataType.dataType);n++;
        }
        for(String line:Files.readAllLines(Path.of(getScriptArgs()[1]))) {
            var a=toAddr(Long.decode(line));
            if(getInstructionContaining(a)!=null) throw new Exception("String/code conflict: "+a);
            boolean occupied=false;
            for(int j=0;j<256;j++) {
                var at=a.add(j);var d=getDataContaining(at);
                if(getInstructionContaining(at)!=null || (d!=null && !Undefined.isUndefined(d.getDataType()))) occupied=true;
                if(getByte(at)==0)break;
            }
            if(!occupied)createAsciiString(a);
            else println("PRESERVE_EXISTING_STRING_DATA "+a);
        }
        for(long a:new long[]{0x2004f748L,0x2004f754L,0x2004f760L,0x2004f76cL}) {
            if(getInstructionAt(toAddr(a))==null) {
                currentProgram.getProgramContext().setValue(currentProgram.getRegister("TMode"),toAddr(a),toAddr(a),java.math.BigInteger.ZERO);
                disassemble(toAddr(a));
            }
        }
        var idle=getFunctionContaining(toAddr(0x20052f24L));
        if(idle==null || !idle.equals(getFunctionContaining(toAddr(0x20052f64L))) ||
           idle.getEntryPoint().getOffset()!=0x20052e30L) throw new Exception("Unexpected idle hook caller");
        idle.setName("main_idle_loop",ghidra.program.model.symbol.SourceType.USER_DEFINED);
        setPlateComment(idle.getEntryPoint(),"Upstream sdk/loader/README.md: both idle/input sites belong to main_idle_loop. " +
            "Entry 0x20052e30 recovered locally by Ghidra; GNU checked at both sites. Static attribution.");
        println("CP1_TABLES_OK pointer_fields="+n);
    }
}
