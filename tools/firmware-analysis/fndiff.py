#!/usr/bin/env python3
# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""Diff semantico fra una funzione stock e la sua copia modificata (es. SQ6EMM), A32 o Thumb.

Disassembla entrambe con arm-none-eabi-objdump, normalizza i target di branch/literal
(stesso offset relativo all'inizio della funzione -> 'L+off'; target fuori funzione -> 'EXT:addr')
e stampa solo i blocchi diversi con contesto. Serve a isolare la modifica da riprodurre
sulla funzione omologa di un altro firmware.
Uso: fndiff.py stock.bin patched.bin base orig_start orig_len copy_start copy_len [--thumb] [--ctx N]
"""
import argparse, difflib, re, subprocess


def disasm(path, base, start, length, thumb):
    cmd = ['arm-none-eabi-objdump', '-D', '-b', 'binary', '-m', 'arm', f'--adjust-vma={base:#x}',
           f'--start-address={start:#x}', f'--stop-address={start + length:#x}', path]
    if thumb:
        cmd[6:6] = ['-M', 'force-thumb']
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    rows = []
    for line in out.splitlines():
        m = re.match(r'\s*([0-9a-f]+):\s+([0-9a-f ]+?)\s{2,}(\S.*)$', line)
        if m:
            rows.append((int(m.group(1), 16), m.group(3).split(';')[0].strip()))
    return rows


def norm(rows, start, length, other_ranges):
    out = []
    for a, ins in rows:
        def rep(mm):
            v = int(mm.group(0), 16)
            if start <= v < start + length:
                return f'L+{v - start:#x}'
            for lo, hi, tag in other_ranges:
                if lo <= v < hi:
                    return f'{tag}+{v - lo:#x}'
            return f'EXT:{v:#x}' if v >= 0x20000000 else mm.group(0)
        out.append(re.sub(r'0x[0-9a-f]{6,8}\b', rep, re.sub(r'\s*@.*$', '', ins)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stock'); ap.add_argument('patched'); ap.add_argument('base', type=lambda x: int(x, 0))
    ap.add_argument('ostart', type=lambda x: int(x, 0)); ap.add_argument('olen', type=lambda x: int(x, 0))
    ap.add_argument('cstart', type=lambda x: int(x, 0)); ap.add_argument('clen', type=lambda x: int(x, 0))
    ap.add_argument('--thumb', action='store_true'); ap.add_argument('--ctx', type=int, default=2)
    a = ap.parse_args()
    ro = disasm(a.stock, a.base, a.ostart, a.olen, a.thumb)
    rc = disasm(a.patched, a.base, a.cstart, a.clen, a.thumb)
    # nella copia, i salti verso la funzione originale vanno letti come L+off (stesso punto logico)
    no = norm(ro, a.ostart, a.olen, [])
    nc = norm(rc, a.cstart, a.clen, [(a.ostart, a.ostart + a.olen, 'ORIG')])
    # offset interni diversi per via delle inserzioni: si confronta solo "salto interno" (L)
    mask = lambda x: re.sub(r'\[pc, #-?\d+\]', '[pc]', re.sub(r'(?:L|ORIG)\+0x[0-9a-f]+', 'L', x))
    no = [mask(x) for x in no]
    nc = [mask(x) for x in nc]
    sm = difflib.SequenceMatcher(None, no, nc, autojunk=False)
    print(f'stock {len(no)} istr, copia {len(nc)} istr, ratio {sm.ratio():.3f}')
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            continue
        print(f'--- {tag}: stock[{i1}:{i2}] @ {ro[i1][0] if i1 < len(ro) else 0:#x}  copia[{j1}:{j2}] @ {rc[j1][0] if j1 < len(rc) else 0:#x}')
        for k in range(max(0, i1 - a.ctx), min(len(no), i2 + a.ctx)):
            print(f'  - {ro[k][0]:#x} {no[k]}' if i1 <= k < i2 else f'    {ro[k][0]:#x} {no[k]}')
        for k in range(j1, j2):
            print(f'  + {rc[k][0]:#x} {nc[k]}')


if __name__ == '__main__':
    main()
