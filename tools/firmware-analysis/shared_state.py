#!/usr/bin/env python3
# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""Dipendenze indirette dei servizi ICAP tramite stato condiviso (output di SvcMap.java: data_access.tsv).

Un servizio S dipende da un produttore H (hook UI/DSP, loader, TX) se S legge un indirizzo che H scrive
(livello exact_w) o se entrambi caricano la stessa base di struttura da literal pool (livello ptr_base,
più debole: va confermato sul disassembly). Le strutture sono raggruppate per base.
Uso: shared_state.py svc/data_access.tsv out.tsv
"""
import collections, csv, sys


def main(path, out):
    D = collections.defaultdict(lambda: collections.defaultdict(set))
    for r in csv.DictReader(open(path), delimiter='\t'):
        a, k = int(r['addr'], 16), r['kind']
        D[r['root']]['W' if 'WRITE' in k else ('P' if k == 'PTR' else 'R')].add(a)
    svc = sorted(x for x in D if x.startswith('svc.'))
    oth = sorted(x for x in D if not x.startswith('svc.'))
    rows = []
    for s in svc:
        reads = D[s]['R'] | D[s]['W'] | D[s]['P']
        for h in oth:
            ex = sorted(reads & D[h]['W'])
            pb = sorted(D[s]['P'] & D[h]['P'])
            if ex:
                rows.append((s, h, 'exact_w', ex))
            if pb:
                rows.append((s, h, 'ptr_base', pb))
    with open(out, 'w') as f:
        f.write('service\tproducer\tlevel\tn\taddrs\n')
        for s, h, lv, xs in rows:
            f.write(f"{s}\t{h}\t{lv}\t{len(xs)}\t{' '.join(hex(x) for x in xs[:16])}\n")
    agg = collections.defaultdict(set)
    for s, h, lv, xs in rows:
        if lv == 'exact_w':
            agg[s].add(h)
    for s in svc:
        print(f"{s:20s} produttori(exact_w): {' '.join(sorted(agg.get(s, []))) or '-'}")


if __name__ == '__main__':
    main(*sys.argv[1:3])
