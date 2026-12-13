# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
import sys, json
from fup import *
s = STOCK.read_bytes(); m = MD4.read_bytes(); m5 = MD5.read_bytes()
size1 = struct.unpack_from('<I', s, 16)[0]; L = size1 - 0x10000
P = {"stock142": s[0x1002c:0x2c + size1], "md4": m[0x1002c:0x2c + size1], "md5": m5[0x1002c:0x2c + size1]}
BOOT = s[0x2c:0x1002c]
def ident(x):
    for k, v in P.items():
        if x == v: return k
    return 'erased' if x == b'\xff' * len(x) else 'OTHER'
def desc(f):
    return dict(boot='stock' if f[:0x10000] == BOOT else 'OTHER', slotA=ident(f[0x10000:size1]),
                slotB=ident(f[0x400000:0x400000 + L]), marker=f[0x7f0000:0x7f0010].hex(),
                active='B' if f[0x7f0000:0x7f0010] == s[0x4f2c:0x4f3c] else 'A',
                rest_ff=all(f[a:b] == b'\xff' * (b - a) for a, b in ((size1, 0x400000), (0x400000 + L, 0x7f0000), (0x7f0010, 0x800000))))
def blocks(a, b):
    n = min(len(a), len(b)); assert a[n:] in (b'', b'\xff' * (len(a) - n)), 'beyond 8 MiB not erased'
    ch = [x for x in range(0, n, 0x10000) if a[x:x + 0x10000] != b[x:x + 0x10000]]
    if not ch: return 'none'
    runs = []; st = pv = ch[0]
    for x in ch[1:]:
        if x == pv + 0x10000: pv = x
        else: runs.append((st, pv)); st = pv = x
    runs.append((st, pv))
    return ', '.join(f'{x:#x}-{y + 0xffff:#x} ({(y - x) // 0x10000 + 1} blk)' for x, y in runs)
for c in sys.argv[1:]:
    d = W / c; a = (d / 'flash_before.bin').read_bytes()
    b = (d / 'flash_after_update.bin').read_bytes() if (d / 'flash_after_update.bin').exists() else a
    e = json.loads((d / 'evidence.json').read_text())
    print('==', c, '| dat', e['dat_sha'][:16], '| flash_in', e['flash_in_sha'][:16])
    print('   before:', desc(a)); print('   after :', desc(b)); print('   changed 64K blocks:', blocks(a, b))
    print('   after-update sha', sha(d / 'flash_after_update.bin') if (d / 'flash_after_update.bin').exists() else '-')
    for k in ('before', 'after_restart_in_process', 'cold_boot'): print('  ', k, e.get(k))
    print('   fu_reachable_screen', e.get('fu_reachable_screen'), 'cold_flash_changed', e.get('cold_flash_changed'), 'start', e.get('started_s'), 'quiet', e.get('flash_quiet_s'))
