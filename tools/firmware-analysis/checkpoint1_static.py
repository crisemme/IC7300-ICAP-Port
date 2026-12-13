# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""Evidenze indipendenti da Ghidra: branch ARM, word, tabelle, stringhe e puntatori."""
import json
from pathlib import Path
import struct
import argparse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('stock_body', type=Path)
parser.add_argument('analysis_dir', type=Path, help='local scratch directory containing the checkpoint evidence')
args = parser.parse_args()
OUT = args.analysis_dir

BASE=0x20005000
body=args.stock_body.read_bytes()
def word(a): return struct.unpack_from('<I',body,a-BASE)[0]
def words(a,n): return [word(a+4*i) for i in range(n)]
def text(a):
    if not BASE<=a<BASE+len(body): return None
    b=body[a-BASE:a-BASE+256].split(b'\0')[0]
    return b.decode('ascii',errors='backslashreplace')
def bl(a):
    w=word(a)
    assert w>>24==0xeb
    imm=w&0xffffff
    if imm&0x800000: imm-=1<<24
    return a+8+(imm<<2)

hooks=[]
for site,target,expected,name in [(0x20052f64,0x20011384,'06f9feeb','idle'),
 (0x20052f24,0x2002fca8,'5f73ffeb','input'),(0x200606d8,0x2005fb28,'12fdffeb','RX_audio')]:
    raw=body[site-BASE:site-BASE+4].hex()
    assert raw==expected and bl(site)==target
    hooks.append(dict(name=name,site=hex(site),stock_target=hex(target),raw_hex=raw,
                      evidence='byte attesi upstream + decode BL A32 indipendente; GNU nel file gnu_arm.txt'))
count,lst,flags=words(0x20199500,3)
assert count==8 and lst==0x201990bc
sd_rows=[]
for i in range(count):
    raw=word(lst+4*i); kind=raw&255; val=raw>>16
    row=dict(index=i,entry=hex(lst+4*i),raw=hex(raw),type=kind,val=val)
    if kind==3:
        a=0x2018ed48+20*val
        action,query,ff,en,jp=words(a,5)
        row.update(catalog_record=hex(a),action=hex(action),query=hex(query),flags=hex(ff),
                   label_pointer=hex(en),label=text(en))
    elif kind==1:
        a=0x2018fe24+24*(val-0x13)
        row.update(descriptor=hex(a),render=hex(word(a)),label_pointer=hex(word(a+12)),label=text(word(a+12)))
    sd_rows.append(row)
screens=[]
for name,index in [('SD_CARD',0x2f),('PLAYER_SET',0x63)]:
    a=0x2018fe24+24*(index-0x13)
    screens.append(dict(name=name,index=hex(index),descriptor=hex(a),render=hex(word(a)),
                        title_pointer=hex(word(a+8)),title=text(word(a+8))))
assert screens[0]['title']=='SD CARD' and screens[1]['title']=='PLAYER SET'
quick=[]
for index in [1,2,3,4,11,12,13,14]:
    a=0x2018f0ec+72*index
    pointers={hex(off):hex(word(a+off)) for off in [4,8,12,16,20,24,32,48,52,68]}
    quick.append(dict(index=index,record=hex(a),pointers=pointers,title=text(word(a+48)),subtitle=text(word(a+52))))
dialog=0x2018b8f0+16*0x66
item=body[dialog-BASE:dialog-BASE+16]
record=0x2032c91c+0x4c*item[6]
assert item[0]==1 and item[6]==0x53
popup=dict(item=hex(dialog),type=item[0],message_id=hex(item[6]),record=hex(record),
           en=[dict(pointer=hex(word(record+4+4*i)),text=text(word(record+4+4*i))) for i in range(9)])
strings=[]
for query in ['QUICK MENU','MEMORY MENU','SD CARD','PLAYER SET','vgStartUp','GRP_FS:',
              'The USB SEND','C:\\IC-7300\\']:
    needle=query.encode(); offset=0; hits=[]
    while True:
        offset=body.find(needle,offset)
        if offset<0:break
        hits.append(dict(address=hex(BASE+offset),text=text(BASE+offset)));offset+=1
    strings.append(dict(query=query,count=len(hits),hits=hits[:30],truncated=len(hits)>30))
symbols=json.loads((OUT/'symbols_upstream.json').read_text())
raw_pointers={}
for s in symbols:
    a=int(s['address'],16); needle=struct.pack('<I',a); hits=[];off=0
    while True:
        off=body.find(needle,off)
        if off<0:break
        hits.append(hex(BASE+off));off+=1
    raw_pointers[s['name']]=dict(exact_word_hits=hits,aligned_word_hits=[x for x in hits if int(x,16)%4==0],
                                note='Candidati dati/literal; non equivalgono a xref eseguibili.')
out=dict(hooks=hooks,sd_registry=dict(address='0x20199500',count=count,list=hex(lst),flags=hex(flags),rows=sd_rows),
         screen_descriptors=screens,quick_widget=quick,popup=popup,strings=strings,raw_pointers=raw_pointers)
(OUT/'static_evidence.json').write_text(json.dumps(out,indent=2)+'\n')
pointer_fields={}
def ptr(a,why): pointer_fields[a]=why
for r in quick:
    a=int(r['record'],16)
    for off in [4,8,12,16,20,24,32,48,52,68]:ptr(a+off,'generic_widget_record')
for cat in [0x18,0x40]:ptr(0x201993e0+cat*12+4,'settings_category.list')
for r in sd_rows:
    if r['type']==3:
        a=int(r['catalog_record'],16)
        for off in [0,4,12,16]:ptr(a+off,'settings_catalog')
for r in screens:
    a=int(r['descriptor'],16)
    for off in [0,8,12,16,20]:ptr(a+off,'screen_descriptor')
for i in range(18):ptr(record+4+4*i,'message_record.string')
ptr(dialog+8,'dialog_item.hook');ptr(dialog+12,'dialog_item.on_activate')
for a,why in [(0x20064dc0,'frontpanel_literal'),(0x20060700,'RX_ring_literal'),
              (0x2001a04c,'dialog_state_literal'),(0x201988ac,'SD_RPC_task_entry')]:ptr(a,why)
(OUT/'typed_pointers.tsv').write_text(''.join(f'{hex(a)}\t{why}\n' for a,why in sorted(pointer_fields.items())))
straddrs={int(h['address'],16) for s in strings for h in s['hits'] if s['query'] in ['QUICK MENU','MEMORY MENU','SD CARD','PLAYER SET','vgStartUp']}
straddrs.update(int(p['pointer'],16) for p in popup['en'] if p['text'])
(OUT/'strings.tsv').write_text(''.join(hex(a)+'\n' for a in sorted(straddrs)))
# Prove mirate sui callback cui le vecchie note attribuiscono erroneamente Thumb.
import subprocess
with (OUT/'gnu_mode_probes.txt').open('w') as f:
    for a,mode in [(0x2004f748,'arm'),(0x2004f754,'arm'),(0x2004f760,'arm'),(0x2004f76c,'arm'),(0x200fe2ec,'thumb')]:
        argv=['arm-none-eabi-objdump','-D','-b','binary','-m','arm','-EL','--adjust-vma='+hex(BASE),
              '--start-address='+hex(a),'--stop-address='+hex(a+16)]
        if mode=='thumb':argv.append('-Mforce-thumb')
        argv.append(str(args.stock_body))
        r=subprocess.run(argv,capture_output=True,text=True,check=True)
        f.write(f'\nMODE {mode}\n'+r.stdout)
print(json.dumps(dict(hooks=hooks,sd_menu=[r.get('label',f'type{r["type"]}:{r["val"]}') for r in sd_rows],
                     screens=screens,strings=[(s['query'],s['count']) for s in strings]),indent=2))
