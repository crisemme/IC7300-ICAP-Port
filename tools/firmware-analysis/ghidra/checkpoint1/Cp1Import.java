// Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
// SPDX-License-Identifier: MIT
// Checkpoint 1: import raw soltanto; metadati e vettori, nessuna patch.
//@category IC7300.Checkpoint1
import ghidra.app.script.GhidraScript;
import ghidra.program.model.mem.MemoryBlock;
import com.google.gson.*;
import java.nio.file.*;

public class Cp1Import extends GhidraScript {
    public void run() throws Exception {
        JsonObject out = new JsonObject();
        out.addProperty("program", currentProgram.getName());
        out.addProperty("language", currentProgram.getLanguageID().toString());
        out.addProperty("image_base", currentProgram.getImageBase().toString());
        JsonArray blocks = new JsonArray();
        for (MemoryBlock b : currentProgram.getMemory().getBlocks()) {
            JsonObject x = new JsonObject();
            x.addProperty("name",b.getName()); x.addProperty("start",b.getStart().toString());
            x.addProperty("end_inclusive",b.getEnd().toString()); x.addProperty("size",b.getSize());
            x.addProperty("read",b.isRead()); x.addProperty("write",b.isWrite());
            x.addProperty("execute",b.isExecute()); x.addProperty("initialized",b.isInitialized());
            blocks.add(x);
        }
        out.add("blocks",blocks);
        JsonArray vectors = new JsonArray();
        for (int i=0;i<8;i++) {
            long a=0x20005000L+4*i;
            long word=Integer.toUnsignedLong(getInt(toAddr(a)));
            if (word!=0xe59ff018L) throw new Exception("Unexpected vector opcode");
            long literal=a+8+0x18;
            long target=Integer.toUnsignedLong(getInt(toAddr(literal)));
            JsonObject v=new JsonObject();
            v.addProperty("site",Long.toHexString(a));v.addProperty("literal",Long.toHexString(literal));
            v.addProperty("target",Long.toHexString(target));vectors.add(v);
        }
        out.add("vectors",vectors);
        if (currentProgram.getMemory().getMinAddress().getOffset()!=0x20005000L ||
            currentProgram.getMemory().getMaxAddress().getOffset()!=0x20395b17L)
            throw new Exception("Raw map mismatch");
        Files.writeString(Path.of(getScriptArgs()[0]),new GsonBuilder().setPrettyPrinting().create().toJson(out));
        println("CP1_IMPORT_OK: ARM:LE:32:v7; raw 20005000..20395b17; 8 vectors verified");
    }
}
