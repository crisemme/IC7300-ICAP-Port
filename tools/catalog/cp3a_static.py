#!/usr/bin/env python3
# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""Reproducible, bounded loader audit. Reads stock/upstream; writes only audit evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('stock_dat', type=Path)
parser.add_argument('stock_body', type=Path)
parser.add_argument('stock_flash', type=Path)
parser.add_argument('loader_elf', type=Path)
parser.add_argument('report', type=Path, help='JSON report path in a local scratch directory')
args = parser.parse_args()
raw=args.stock_body.read_bytes()
BASE=0x20005000

def get(a,n):
    assert BASE<=a and a+n<=BASE+len(raw)
    return raw[a-BASE:a-BASE+n]

def word(a):return struct.unpack('<I',get(a,4))[0]
def hx(v):return hex(v)

def main():
    cat=0x2018ed48
    result={'body_sha256':hashlib.sha256(raw).hexdigest(),'catalog':[]}
    for i in range(0x881,0x890):
        high,low=cat+i*20,cat+(i&255)*20
        words=struct.unpack('<5I',get(low,20))
        flags_byte=get(low+9,1)[0]
        result['catalog'].append(dict(index=hx(i),high_address=hx(high),high_all_zero=get(high,20)==bytes(20),
            low_index=hx(i&255),low_address=hx(low),low_words=[hx(x) for x in words],
            flags_byte_address=hx(low+9),flags_byte=hx(flags_byte),
            cmd14_bit=(flags_byte>>2)&1,cmd15_bit=(flags_byte>>1)&1,cmd16_bit=flags_byte&1))
    # Direct A32 branches and raw pointer candidates are evidence, not a whole-program CFG.
    result['helper_direct_arm_branches']=[]
    result['helper_raw_words']=[]
    for off in range(0,len(raw)-3,4):
        a=BASE+off;w=struct.unpack_from('<I',raw,off)[0]
        if w==0x2003fd6c:result['helper_raw_words'].append(hx(a))
        if (w&0x0e000000)==0x0a000000:
            d=w&0xffffff
            if d&0x800000:d-=1<<24
            if a+8+4*d==0x2003fd6c:
                result['helper_direct_arm_branches'].append({'site':hx(a),'opcode':hx(w)})
    result['literal_bases']={hx(a):hx(word(a)) for a in [0x2003fab0,0x2004196c,0x20086674,0x2008abec,
        0x200408dc,0x200408e0,0x200408f0,0x200408f4,0x200050c0,0x20186274,0x2018627c]}
    dat=args.stock_dat.read_bytes()
    size1=struct.unpack_from('<I',dat,0x10)[0]
    flash=args.stock_flash.read_bytes()
    payload=dat[0x2c:0x2c+size1]
    result['flash_stock']={'size1':size1,'payload_equals_dat':flash[:size1]==payload,
                           'tail_erased':flash[size1:].count(255)==len(flash)-size1,
                           'payload_sha256':hashlib.sha256(payload).hexdigest()}
    regions=[('loader',0x20600000,0x20610000),('app',0x20610000,0x20710000),
             ('fb0',0x20710000,0x20710000+480*272*2),('fb1',0x20750000,0x20750000+480*272*2),
             ('heap',0x20790000,0x20800000)]
    result['regions']=[dict(name=n,start=hx(a),end_exclusive=hx(b),size=b-a) for n,a,b in regions]
    result['overlaps']=[(n,m) for j,(n,a,b) in enumerate(regions) for m,c,d in regions[j+1:] if a<d and c<b]
    result['padding']={'start':hx(cat+0x881*20),'end_exclusive':hx(0x201998cc),
         'all_zero':get(cat+0x881*20,0x201998cc-(cat+0x881*20)).count(0)==0x201998cc-(cat+0x881*20),
         'new_list':hx(cat+0x881*20+20*15),'new_label':hx(cat+0x881*20+20*15+36),
         'label_end_exclusive':hx(cat+0x881*20+20*15+36+len(b'Homebrew Apps\0'))}
    p=subprocess.run(['arm-none-eabi-nm','-S',str(args.loader_elf)],capture_output=True,text=True,check=True)
    result['loader_nm']=p.stdout
    with args.report.open('x') as report:
        report.write(json.dumps(result,indent=2)+'\n')
    print('flash_stock',result['flash_stock'])
    print('padding',result['padding'])
    for row in result['catalog']:
        print(row['index'],row['low_index'],row['low_address'],row['low_words'],row['flags_byte'],
              row['cmd14_bit'],row['cmd15_bit'],row['cmd16_bit'])
    print('helper_direct_arm_branches',result['helper_direct_arm_branches'])
    print('helper_raw_words',result['helper_raw_words'])
    print('region_overlaps',result['overlaps'])

if __name__=='__main__':main()
