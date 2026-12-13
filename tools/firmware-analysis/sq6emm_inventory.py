#!/usr/bin/env python3
# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""Inventario dei punti di innesto della patch SQ6EMM (formato JSON icom-custom-firmware).

Classifica ogni op rispetto al body stock (stesso load_address):
  - region: 'stock' (dentro l'immagine originale) o 'blob' (codice/dati aggiunti oltre la fine)
  - per op da 4 byte in zona stock: decodifica A32 BL/B e Thumb-2 BL/BLX (old -> new target)
  - op copy_from: copie di dati esistenti
Output: TSV completo + riepilogo su stdout. Solo lettura degli input.
"""
import argparse, json, struct, sys, hashlib, collections

def a32_branch(word, pc):
    cond, op = word >> 28, (word >> 24) & 0xF
    if op not in (0xA, 0xB):
        return None
    imm = word & 0xFFFFFF
    if imm & 0x800000:
        imm -= 1 << 24
    kind = ('BLX' if cond == 0xF else ('BL' if op == 0xB else 'B'))
    tgt = pc + 8 + imm * 4
    if cond == 0xF:
        tgt += ((word >> 24) & 1) * 2
    return kind, tgt

def t32_bl(b, pc):
    if len(b) < 4:
        return None
    h1, h2 = struct.unpack('<HH', b[:4])
    if (h1 & 0xF800) != 0xF000 or (h2 & 0xC000) != 0xC000:
        return None
    s = (h1 >> 10) & 1
    j1, j2 = (h2 >> 13) & 1, (h2 >> 11) & 1
    i1, i2 = 1 - (j1 ^ s), 1 - (j2 ^ s)
    imm = (s << 24) | (i1 << 23) | (i2 << 22) | ((h1 & 0x3FF) << 12) | ((h2 & 0x7FF) << 1)
    if s:
        imm -= 1 << 25
    blx = (h2 & 0x1000) == 0
    tgt = pc + 4 + imm
    if blx:
        tgt &= ~3
    return ('T-BLX' if blx else 'T-BL'), tgt

def describe(b, at):
    out = []
    if len(b) == 4:
        w = struct.unpack('<I', b)[0]
        r = a32_branch(w, at)
        if r:
            out.append(f'{r[0]}->{r[1]:#010x}')
        r = t32_bl(b, at)
        if r:
            out.append(f'{r[0]}->{r[1]:#010x}')
        if 0x20000000 <= w < 0x20400000:
            out.append(f'ptr={w:#010x}')
    return ' | '.join(out)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('patch'); ap.add_argument('stock'); ap.add_argument('tsv')
    a = ap.parse_args()
    d = json.load(open(a.patch))
    base = d['load_address']
    stock = open(a.stock, 'rb').read()
    if hashlib.md5(stock).hexdigest() != d['input']['main_md5']:
        sys.exit('stock main md5 non corrisponde')
    end = base + len(stock)
    rows, stat = [], collections.Counter()
    blob_ranges = []
    for o in d['ops']:
        at = int(o['at'], 16)
        if 'hex' in o:
            new = bytes.fromhex(o['hex']); n = len(new)
            region = 'stock' if at + n <= end else ('blob' if at >= end else 'cross')
            old = stock[at - base: at - base + n] if region == 'stock' else b''
            kind = 'hex'
            d_old = describe(old, at) if old else ''
            d_new = describe(new, at)
            if region != 'stock':
                blob_ranges.append((at, n))
            rows.append((f'{at:#010x}', region, kind, n, old.hex()[:16], new.hex()[:16], d_old, d_new))
        else:
            src = int(o['copy_from'], 16); n = o['len']
            region = 'stock' if at + n <= end else 'blob'
            rows.append((f'{at:#010x}', region, 'copy', n, f'from={src:#010x}', '', '', ''))
        stat[(region, kind if 'hex' in o else 'copy', 'n<=4' if n <= 4 else 'n>4')] += 1
    with open(a.tsv, 'w') as f:
        f.write('at\tregion\tkind\tlen\told\tnew\told_decoded\tnew_decoded\n')
        for r in rows:
            f.write('\t'.join(map(str, r)) + '\n')
    print(f'stock: {base:#x}-{end:#x}  image_size patch: {d["image_size"]:#x} -> fine {base + d["image_size"]:#x}')
    for k, v in sorted(stat.items()):
        print(k, v)
    blob = sorted(blob_ranges)
    if blob:
        print(f'blob hex: {len(blob)} op, {sum(n for _, n in blob)} byte, {blob[0][0]:#x}..{blob[-1][0] + blob[-1][1]:#x}')
    # hook in zona stock: branch che puntano nel blob
    hooks = [r for r in rows if r[1] == 'stock' and r[2] == 'hex' and r[3] == 4 and '->0x203' in r[7]]
    print(f'call-site stock deviati verso blob/area alta: {len(hooks)}')

if __name__ == '__main__':
    main()
