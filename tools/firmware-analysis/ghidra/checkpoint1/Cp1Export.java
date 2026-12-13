// Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
// SPDX-License-Identifier: MIT
// Export selettivo strutturato, non dump del disassemblato.
//@category IC7300.Checkpoint1
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import ghidra.app.decompiler.*;
import com.google.gson.*;
import java.nio.file.*;
import java.util.*;

public class Cp1Export extends GhidraScript {
    private JsonArray refs(Address a) {
        JsonArray arr=new JsonArray();
        var it=currentProgram.getReferenceManager().getReferencesTo(a);
        while(it.hasNext() && arr.size()<500) {
            var r=it.next();JsonObject x=new JsonObject();
            x.addProperty("from",r.getFromAddress().toString());x.addProperty("type",r.getReferenceType().toString());
            var f=getFunctionContaining(r.getFromAddress());
            if(f!=null) {x.addProperty("function",f.getName());x.addProperty("entry",f.getEntryPoint().toString());}
            arr.add(x);
        }
        return arr;
    }
    public void run() throws Exception {
        JsonObject root=new JsonObject();JsonArray selected=new JsonArray();
        var listing=currentProgram.getListing();
        Set<String> decompNames=Set.of("fw_ui_input_poll_tick","FUN_200640c8","FUN_20064944",
            "fw_ssif_rx0L_ring_push36","ssif0_rx_pump_dx_rec","settings_list_activate_row",
            "fw_file_open","fw_file_read","fw_dir_read","settings_list_row_label_ptr",
            "fw_ui_show_message_dialog","file_rpc_post_command");
        DecompInterface dec=new DecompInterface();dec.openProgram(currentProgram);
        for(String line:Files.readAllLines(Path.of(getScriptArgs()[0]))) {
            monitor.checkCancelled();String[] p=line.split("\t");Address a=toAddr(Long.decode(p[0]));
            JsonObject s=new JsonObject();s.addProperty("address",a.toString());s.addProperty("name",p[1]);
            s.addProperty("kind",p[2]);s.addProperty("subsystem",p[3]);s.add("xrefs_to",refs(a));
            s.addProperty("mapped",currentProgram.getMemory().contains(a));
            var f=getFunctionContaining(a);
            if(f!=null && (p[2].equals("function") || p[2].equals("hook"))) {
                s.addProperty("function_entry",f.getEntryPoint().toString());s.addProperty("function_name",f.getName());
                s.addProperty("body_size",f.getBody().getNumAddresses());
                s.addProperty("body_ranges",f.getBody().toString());
                JsonArray instructions=new JsonArray();var it=listing.getInstructions(f.getBody(),true);
                int count=0;
                while(it.hasNext()) {
                    var ins=it.next();count++;if(instructions.size()>=512) continue;
                    JsonObject i=new JsonObject();i.addProperty("address",ins.getAddress().toString());
                    i.addProperty("length",ins.getLength());i.addProperty("text",ins.toString());
                    i.addProperty("mnemonic",ins.getMnemonicString());
                    i.addProperty("TMode",String.valueOf(currentProgram.getProgramContext().getValue(
                        currentProgram.getRegister("TMode"),ins.getAddress(),false)));
                    JsonArray rr=new JsonArray();
                    for(var r:ins.getReferencesFrom()) {JsonObject x=new JsonObject();
                        x.addProperty("to",r.getToAddress().toString());x.addProperty("type",r.getReferenceType().toString());
                        if(currentProgram.getMemory().contains(r.getToAddress()) &&
                           currentProgram.getMemory().contains(r.getToAddress().add(3)))
                            x.addProperty("word_le_at_target",Long.toHexString(Integer.toUnsignedLong(getInt(r.getToAddress()))));
                        rr.add(x);}
                    i.add("refs",rr);instructions.add(i);
                }
                s.addProperty("instruction_count",count);s.addProperty("instructions_truncated",count>512);
                s.add("instructions",instructions);
                if(decompNames.contains(p[1]) && f.getEntryPoint().equals(a)) {
                    var result=dec.decompileFunction(f,30,monitor);
                    s.addProperty("decompile_completed",result.decompileCompleted());
                    if(result.decompileCompleted()) s.addProperty("decompiled",result.getDecompiledFunction().getC());
                    else s.addProperty("decompile_error",result.getErrorMessage());
                }
            }
            selected.add(s);
        }
        dec.dispose();root.add("selected",selected);
        JsonArray probes=new JsonArray();
        for(long a:new long[]{0x2004f748L,0x2004f754L,0x2004f760L,0x2004f76cL,0x200fe2ecL}) {
            JsonObject p=new JsonObject();p.addProperty("address",Long.toHexString(a));
            JsonArray insns=new JsonArray();
            for(int offset=0;offset<16;) {
                var ins=getInstructionAt(toAddr(a+offset));if(ins==null)break;
                JsonObject i=new JsonObject();i.addProperty("address",ins.getAddress().toString());
                i.addProperty("length",ins.getLength());i.addProperty("text",ins.toString());
                i.addProperty("TMode",String.valueOf(currentProgram.getProgramContext().getValue(currentProgram.getRegister("TMode"),ins.getAddress(),false)));
                insns.add(i);offset+=ins.getLength();
            }
            p.add("instructions",insns);p.add("xrefs_to",refs(toAddr(a)));probes.add(p);
        }
        root.add("mode_probes",probes);
        root.addProperty("total_functions",currentProgram.getFunctionManager().getFunctionCount());
        JsonArray entries=new JsonArray();for(Address a:currentProgram.getSymbolTable().getExternalEntryPointIterator()) entries.add(a.toString());
        root.add("entry_points",entries);
        Files.writeString(Path.of(getScriptArgs()[1]),new GsonBuilder().setPrettyPrinting().create().toJson(root));
        println("CP1_EXPORT_OK selected="+selected.size()+" total_functions="+currentProgram.getFunctionManager().getFunctionCount());
    }
}
