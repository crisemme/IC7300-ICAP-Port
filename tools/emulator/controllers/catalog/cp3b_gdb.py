# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""GDB phase for a single headless catalog test run. No app is executed."""
import gdb
import hashlib
import json
import os
from pathlib import Path
import struct

OUT=Path(os.environ['CP3B_RUN_DIR'])
PHASE=os.environ['CP3B_PHASE']
ROOT=Path(os.environ['E3_CATALOG_WORKSPACE']).resolve()
SYMS=json.loads((ROOT/'docs/checkpoint3b/symbols.json').read_text())
inf=gdb.selected_inferior()
CAT=0x2018ed48;CURSOR=0x20390222;ROWS=0x203da12e
def read(a,n):return bytes(inf.read_memory(a,n))
def u32(a):return struct.unpack('<I',read(a,4))[0]
def cstr(a):return read(a,40).split(b'\0')[0].decode('ascii')
def reg(n):return int(gdb.parse_and_eval('$'+n))&0xffffffff
def put(n,v):gdb.execute('set $'+n+' = '+str(v),to_string=True)
def reach(a):
    bp=gdb.Breakpoint('*'+hex(a),type=gdb.BP_HARDWARE_BREAKPOINT,temporary=True,internal=True)
    gdb.execute('continue',to_string=True)
    assert reg('pc')==a,hex(reg('pc'))

reach(0x20052f24)
result={'phase':PHASE,'screen':read(0x203de17f,1)[0]}
if PHASE=='boot':
    assert read(0x20041430,4)==bytes.fromhex('0cfd16eb')
    assert read(SYMS['hb_catalog_flags_index'],12)==bytes.fromhex('b200d1e1000180e01eff2fe1')
    result.update(patch_loaded=True,screen=result['screen'])
else:
    names=['r'+str(i) for i in range(13)]+['sp','lr','pc','cpsr']
    saved={n:reg(n) for n in names}
    old_cursor=read(CURSOR,2);old_row=read(ROWS,4)
    stackbase=0x2060e000;old_stack=read(stackbase,0x1000)
    low_before=read(CAT,256*20)
    records=[]
    def invoke(pc,arg=0):
        # Isolated synchronous UI-thread call, IRQ/FIQ masked only for this probe.
        # The surrounding VM, live menu rows and catalog records are genuine.
        for n in names:
            if n not in ['pc','sp','lr','cpsr']:put(n,saved[n])
        put('cpsr',(saved['cpsr']|0xc0)&~0x20)
        put('sp',stackbase+0x1000);put('lr',0x20052f24);put('r0',arg);put('pc',pc)
        reach(0x20052f24)
        assert reg('sp')==stackbase+0x1000
        assert all(reg('r'+str(i))==saved['r'+str(i)] for i in range(4,12))
        return reg('r0')
    def check_row(cursor,index):
        inf.write_memory(CURSOR,struct.pack('<H',cursor))
        ptr=invoke(0x200413c4)
        expected=CAT+index*20+9
        assert ptr==expected,(hex(index),hex(ptr),hex(expected))
        byte=read(ptr,1)[0]
        assert byte==7,(hex(index),byte)
        bits=[invoke(0x20041448,cmd) for cmd in [0x14,0x15,0x16]]
        assert bits==[1,1,1],(hex(index),bits)
        records.append(dict(index=hex(index),cursor=cursor,flags_pointer=hex(ptr),flags_byte=byte,command_results=bits))
    try:
        if PHASE=='homebrew':
            assert result['screen']==0x2f
            assert u32(ROWS+8*4)==3|(0x881<<16)
            check_row(8,0x881)
        elif PHASE=='picker':
            assert result['screen']==0x63
            count=u32(0x201993e0+0x40*12);lst=u32(0x201993e0+0x40*12+4)
            assert count==14,count
            labels=[]
            for i,index in enumerate(range(0x882,0x890)):
                assert u32(lst+i*4)==3|(index<<16)
                assert u32(ROWS+i*4)==3|(index<<16)
                labels.append(cstr(u32(CAT+index*20+12)))
                check_row(i,index)
            assert labels==[f'A{i:02}' for i in range(1,15)],labels
            result['labels']=labels
            # Narrow regression: same complete flags consumer, all 39 stock IDs.
            regression=[]
            inf.write_memory(CURSOR,bytes(2))
            for index in range(39):
                inf.write_memory(ROWS,struct.pack('<I',3|(index<<16)))
                ptr=invoke(0x200413c4)
                assert ptr==CAT+index*20+9,(index,hex(ptr))
                regression.append(index)
            # Type 0 leaves catalog sentinel 0x27. It must still return NULL.
            inf.write_memory(ROWS,bytes(4))
            assert invoke(0x200413c4)==0
            # Type 2 must keep the original setting path and pointer.
            inf.write_memory(ROWS,struct.pack('<I',2|(325<<16)))
            assert invoke(0x200413c4)==0x20190ecc+325*64+29
            result.update(stock_indices_passed=regression,sentinel_null_pass=True,type2_pass=True)
        assert read(CAT,256*20)==low_before
    finally:
        inf.write_memory(CURSOR,old_cursor);inf.write_memory(ROWS,old_row)
        inf.write_memory(stackbase,old_stack)
        put('cpsr',saved['cpsr'])
        for n in names:
            if n!='cpsr':put(n,saved[n])
        for bp in gdb.breakpoints() or []:
            if not getattr(bp,'cp3b_barrier',False):bp.delete()
    result.update(rows=records,registers_stack_restored=True,low_catalog_unchanged=True)
(OUT/(PHASE+'.json')).write_text(json.dumps(result,indent=2)+'\n')
print('CP3B_'+PHASE.upper()+'_OK',len(result.get('rows',[])))
if os.environ.get('CP3B_PERSISTENT')!='1':gdb.execute('detach')
