#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Independent ELF/header/disassembly/stack/size checks; no execution."""
import json, pathlib, re, struct, subprocess, sys
if len(sys.argv) != 2:
    sys.exit('Usage: checkpoint5b_verify.py APP_DIRECTORY')
app=pathlib.Path(sys.argv[1])
out=app/'build/7300'
def command(*args):
    return subprocess.check_output(list(map(str,args)),text=True)
disasm=command('arm-none-eabi-objdump','-d','-m','armv7',out/'skim.elf')
(out/'disassembly.txt').write_text(disasm)
mnemonics=[]
for line in disasm.splitlines():
    fields=line.split('\t')
    if len(fields)>=3 and re.fullmatch(r'\s*[0-9a-f]+:',fields[0]):
        mnemonic=fields[2].strip()
        if mnemonic and not mnemonic.startswith('.'):
            mnemonics.append(mnemonic.split()[0])
assert mnemonics
assert '<UNDEFINED>' not in disasm
fp=[x for x in mnemonics if x.startswith('v') or x.startswith('f')]
assert not fp, sorted(set(fp))
elf=(out/'skim.elf').read_bytes()
assert elf[:6]==b'\x7fELF\x01\x01'
flags=struct.unpack_from('<I',elf,36)[0]
assert flags & 0x200 and not flags & 0x400
section_offset=struct.unpack_from('<I',elf,32)[0]
section_size,section_n,strings_index=struct.unpack_from('<HHH',elf,46)
sections=[struct.unpack_from('<10I',elf,section_offset+i*section_size) for i in range(section_n)]
strings_section=sections[strings_index]
strings=elf[strings_section[4]:strings_section[4]+strings_section[5]]
named={strings[s[0]:].split(b'\0')[0].decode():s for s in sections}
text=named['.text']; bss=named['.bss']; stack=named['.stack']
header=struct.unpack_from('<4I',elf,text[4])
symbols=command('arm-none-eabi-nm','-n',out/'skim.elf')
sym={n:int(a,16) for a,t,n in (line.split() for line in symbols.splitlines() if len(line.split())==3)}
assert header[0]==0x31304248 and header[1]==4
assert header[2]==sym['_hb_start'] and header[2]%4==0
assert header[3]==sym['__hb_image_end'] and header[3]-0x20610000<=0x100000
assert not command('arm-none-eabi-nm','-u',out/'skim.elf').strip()
attrs={p.name:command('arm-none-eabi-readelf','-A',p) for p in out.glob('*.o')}
assert all('Tag_ABI_VFP_args: VFP registers' not in a and 'Tag_FP_arch:' not in a for a in attrs.values())
(out/'attributes.json').write_text(json.dumps(attrs,indent=2)+'\n')
stack_rows=[]
for p in out.glob('*.su'):
    for row in p.read_text().splitlines():
        name,bytes_,kind=row.split('\t')
        stack_rows.append(dict(function=name.rsplit(':',1)[-1],bytes=int(bytes_),kind=kind))
result=dict(elf_flags=hex(flags),header=[hex(x) for x in header],text_bytes=text[5],
            bss_bytes=bss[5],stack_section_bytes=stack[5],ram_bytes=header[3]-0x20610000,
            stack_bytes=sym['__hb_stack_top']-sym['__hb_stack_bottom'],
            icap_heap_bytes=384*1024,heap_reserved_end=hex(0x20790000+8+384*1024),
            machine_instructions=len(mnemonics),fp_instructions=fp,unresolved=[],
            all_c_frames_total=sum(x['bytes'] for x in stack_rows),
            largest_stack_frames=sorted(stack_rows,key=lambda x:x['bytes'],reverse=True)[:12])
assert result['stack_bytes']==65536
assert header[3] <= 0x20710000 < 0x20790000 < 0x20800000
assert bytes((app/'SKIM.BIN').read_bytes()[:16]) == bytes(elf[text[4]:text[4]+16])
assert (app/'SKIM.BIN').stat().st_size == text[5]
(out/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
(out/'readelf.txt').write_text(command('arm-none-eabi-readelf','-h','-S',out/'skim.elf'))
print(json.dumps(result,indent=2))
