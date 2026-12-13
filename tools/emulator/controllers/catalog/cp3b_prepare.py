#!/usr/bin/env python3
# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""Prepare bounded catalog fixtures and prove the exact derived-body edit set."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from cp3b_run import run

ROOT=Path(os.environ['E3_CATALOG_WORKSPACE']).resolve();OUT=ROOT/'docs/checkpoint3b';WORK=ROOT/'emulator/checkpoint3b'
REPO=ROOT/'emulator/ic7300-homebrew'
sys.path.insert(0,str(REPO/'tools'))
from icom_fw.container import parse

def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    original=(ROOT/'firmware_original/7300_142.dat').read_bytes()
    stock=(ROOT/'firmware_decoded/142-checkpoint0-run1/body.bin').read_bytes()
    dat=(WORK/'hb_loader_142_catalog_fix.dat').read_bytes()
    fw=parse(dat);body=fw.body.decompressed
    (WORK/'body_catalog_fix.bin').write_bytes(body)
    nm=subprocess.check_output(['arm-none-eabi-nm',str(REPO/'sdk/loader/build/loader.elf')],text=True)
    syms={parts[2]:int(parts[0],16) for line in nm.splitlines() if len(parts:=line.split())==3}
    (OUT/'symbols.json').write_text(json.dumps(syms,indent=2)+'\n')
    allowed=[(0x20052f24,0x20052f28),(0x20052f64,0x20052f68),(0x200606d8,0x200606dc),
             (0x20041430,0x20041434),(0x20199500,0x20199508),(0x2019975c,0x201998ba)]
    changed=[0x20005000+i for i,(a,b) in enumerate(zip(stock,body)) if a!=b]
    assert all(any(a<=x<b for a,b in allowed) for x in changed)
    assert stock[0x2018ed48-0x20005000:0x2018ed48-0x20005000+256*20]==body[0x2018ed48-0x20005000:0x2018ed48-0x20005000+256*20]
    # Exactly three A32 instructions, checked independently of disassembler/symbol names.
    addr=syms['hb_catalog_flags_index'];thunk=body[addr-0x20005000:addr-0x20005000+12]
    assert thunk==struct.pack('<III',0xe1d100b2,0xe0800100,0xe12fff1e),thunk.hex()
    w=struct.unpack_from('<I',body,0x20041430-0x20005000)[0]
    disp=w&0xffffff
    if disp&0x800000:disp-=1<<24
    assert w>>24==0xeb and 0x20041430+8+disp*4==addr
    # Entire consumer unchanged except this one 4-byte instruction.
    a,b=0x200413c4-0x20005000,0x20041448-0x20005000
    candidate=bytearray(body[a:b]);candidate[0x6c:0x70]=stock[a+0x6c:a+0x70]
    assert bytes(candidate)==stock[a:b]
    size1=struct.unpack_from('<I',original,0x10)[0];digest_off=0x2c+size1
    assert dat[:0x1002c]==original[:0x1002c]
    assert dat[0x21002c:digest_off]==original[0x21002c:digest_off]
    assert dat[digest_off+16:]==original[digest_off+16:]
    assert hashlib.md5(dat[0x2c:digest_off]).digest()==dat[digest_off:digest_off+16]
    zeros=[i for i in range(39,256) if stock[0x2018ed48-0x20005000+i*20:0x2018ed48-0x20005000+(i+1)*20]==bytes(20)]
    result=dict(original_sha256=sha(original),derived_dat_sha256=sha(dat),body_sha256=sha(body),
                body_size=len(body),loader_bytes=(REPO/'sdk/loader/build/loader.bin').stat().st_size,
                low_zero_indices=zeros,low_catalog_256_unchanged=True,consumer_one_instruction_only=True,
                thunk_address=hex(addr),thunk_bytes=thunk.hex(),patched_bl=struct.pack('<I',w).hex(),
                stock_changed_bytes=len(changed),nonbody_preserved=True,checksum_valid=True)
    (OUT/'build_verification.json').write_text(json.dumps(result,indent=2)+'\n')
    # Sparse 128 MiB disposable SD image. Standard MBR, one FAT32 LBA partition.
    sd=WORK/'catalog_test_sd.img'
    assert not sd.exists(),'refusing to overwrite an existing SD fixture'
    mbr=bytearray(512);mbr[446:462]=struct.pack('<B3sB3sII',0,b'\xfe\xff\xff',0x0c,b'\xfe\xff\xff',2048,128*2048-2048);mbr[510:]=b'\x55\xaa'
    with sd.open('wb') as f:f.write(mbr);f.truncate(128*1024**2)
    image=str(sd)+'@@1M'
    assert run('sd_format',['mformat','-i',image,'-F','-N','73003b01','-v','CP3BCAT','::'],15)==0
    assert run('sd_homebrew',['mmd','-i',image,'::homebrew'],10)==0
    fixtures=WORK/'fixtures';fixtures.mkdir(exist_ok=True)
    # Directory fixtures only: 16 zero bytes, no valid entry or executable app.
    files=[]
    for i in range(1,15):
        p=fixtures/f'A{i:02}.BIN';p.write_bytes(bytes(16));files.append(str(p))
    assert run('sd_copy',['mcopy','-i',image,*files,'::homebrew/'],15)==0
    diff=subprocess.check_output(['git','-C',str(REPO),'diff','--','sdk/loader/build.py','sdk/loader/loader.c'])
    (OUT/'catalog_fix.patch').write_bytes(diff)
    print(json.dumps(result))

if __name__=='__main__':main()
