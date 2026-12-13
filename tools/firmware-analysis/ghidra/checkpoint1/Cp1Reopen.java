// Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
// SPDX-License-Identifier: MIT
// Verifica read-only sul progetto riaperto: byte, funzioni, hook e modalità.
//@category IC7300.Checkpoint1
import ghidra.app.script.GhidraScript;
import com.google.gson.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.HexFormat;

public class Cp1Reopen extends GhidraScript {
    public void run() throws Exception {
        byte[] raw=new byte[3738392];currentProgram.getMemory().getBytes(toAddr(0x20005000L),raw);
        String hash=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(raw));
        if(!hash.equals("4686728c9d1f7249b6278a29686a40b8fa5e527bd2428a76a33cd9395178c9a4")) throw new Exception("Project memory hash mismatch");
        int n=0;
        for(String line:Files.readAllLines(Path.of(getScriptArgs()[0]))) {
            String[] p=line.split("\t");var a=toAddr(Long.decode(p[0]));
            if(p[2].equals("function")) {
                var f=getFunctionAt(a);
                if(f==null || !f.getName().equals(p[1])) throw new Exception("Function mismatch: "+line);
                var mode=currentProgram.getProgramContext().getValue(currentProgram.getRegister("TMode"),a,false);
                if(mode==null || mode.intValue()!=0 || getInstructionAt(a).getLength()!=4) throw new Exception("A32 mismatch: "+a);
                n++;
            }
        }
        for(long[] h:new long[][]{{0x20052f24L,0x2002fca8L},{0x20052f64L,0x20011384L},{0x200606d8L,0x2005fb28L}}) {
            boolean ok=false;
            for(var r:getInstructionAt(toAddr(h[0])).getReferencesFrom())
                if(r.getReferenceType().isCall() && r.getToAddress().getOffset()==h[1])ok=true;
            if(!ok)throw new Exception("Hook reference mismatch");
        }
        var mode=currentProgram.getProgramContext().getValue(currentProgram.getRegister("TMode"),toAddr(0x200fe2ecL),false);
        if(mode==null || mode.intValue()!=1)throw new Exception("Thumb interwork probe mismatch");
        var trunc=getInstructionAt(toAddr(0x2003fe28L));
        if(trunc==null || getInt(toAddr(0x2003fe28L))!=0xe5d47002 ||
           !trunc.getMnemonicString().equals("ldrb")) throw new Exception("Catalog truncation probe mismatch");
        JsonObject out=new JsonObject();out.addProperty("body_memory_sha256",hash);
        out.addProperty("functions_verified",n);out.addProperty("hook_calls_verified",3);
        out.addProperty("thumb_probe","200fe2ec:TMode=1");
        out.addProperty("project_reopened_read_only",true);
        out.addProperty("total_functions",currentProgram.getFunctionManager().getFunctionCount());
        out.addProperty("catalog_index_truncation_site","2003fe28");
        out.addProperty("catalog_index_truncation_instruction",trunc.toString());
        Files.writeString(Path.of(getScriptArgs()[1]),new GsonBuilder().setPrettyPrinting().create().toJson(out));
        println("CP1_REOPEN_OK functions="+n+"; memory SHA256 unchanged; 3 hook calls; ARM/Thumb verified");
    }
}
