#!/usr/bin/env python3
# SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
"""Static verification of a homebrew loader firmware (ABI v5) against the stock 1.42 container.

Checks, all on the decompressed bodies:
  1. every byte that differs from stock lies in an expected patch: the call sites, the menu
     registry/gap data, or the appended loader (nothing else touched);
  2. each call site held the expected stock instruction and now holds a BL to the right
     loader symbol (A32, range checked); the Checkpoint 3B catalog fix is still there;
  4. (M2 A5, when the ELF has hb_rtx_*) the RTX task-table extension: 10 os_active_TCB and
     3 TCB-pool literals repointed at the loader arrays, os_maxtaskrun 11->12, mp_tcb_size
     0x248->0x27c, arrays 8-aligned, zero, disjoint and inside the blob, no residual literal
     to the old table/pool anywhere in the body, OS_PRIVCNT and the stack pool untouched;
  3. the appended blob equals the freshly compiled loader.bin, fits in its 64 KB window and
     ends below HB_APP_REGION; the wrappers' tail-call literals point at the stock functions.
Usage: verify_loader.py stock.dat loader.dat sdk/loader/build/loader.elf
"""
import struct, subprocess, sys
from pathlib import Path

SDK_TOOLS = Path(__file__).resolve().parents[2] / 'source/v1.0/homebrew/tools'
sys.path.insert(0, str(SDK_TOOLS))
from icom_fw.container import parse  # noqa: E402

BASE, LOADER, APP_REGION = 0x20005000, 0x20600000, 0x20610000
SITES = {  # site: (stock word, loader symbol, stock target)
    0x20052f64: (0xebfef906, 'hb_idle_hook', 0x20011384),
    0x20052f24: (0xebff735f, 'hb_input_hook', 0x2002fca8),
    0x200606d8: (0xebfffd12, 'hb_audio_hook', 0x2005fb28),
    0x20041430: (0xe0800100, 'hb_catalog_flags_index', None),
    0x2002120c: (0xebffc7a3, 'hb_spec_gate', 0x200130a0),
    0x20020e34: (0xeb00fbb5, 'hb_spec_count', 0x2005fd10),
    0x20020e4c: (0xeb00fbc3, 'hb_spec_read', 0x2005fd60),
    0x2009fc64: (0xeb003580, 'hb_spec_marker', 0x200ad26c),   # M2 B4: RTTY mark line
    0x2009fc78: (0xeb00357b, 'hb_spec_marker', 0x200ad26c),   # M2 B4: RTTY space line
    0x20020cc4: (0xe3005145, 'hb_spec_bin_lo', None),         # M2 B4: movw r5,#325 -> BL
    0x20020d6c: (0xe30001ad, 'hb_spec_bin_hi', None),         # M2 B4: movw r0,#429 -> BL
}
DATA_WINDOWS = [(0x20199500, 0x20199508),            # SD CARD registry count + list
                (0x2018ed48 + 0x881 * 20, 0x201998cc)]  # catalog record, list, label (padding gap)

RTX_MAXTASKRUN, RTX_TCB_SIZE, RTX_STACKINFO = 0x2033602c, 0x2033604c, 0x20336030
RTX_OLD_TABLE, RTX_OLD_POOL, RTX_STACK_POOL = 0x204201a4, 0x20415c20, 0x20415e68
RTX_TABLE_LITS = (0x20186c70, 0x201874a4, 0x20187568, 0x2018765c, 0x20187fc0,
                  0x201881cc, 0x20188344, 0x20188480, 0x20188980, 0x201889a0)
RTX_POOL_LITS = (0x20187fcc, 0x201881c8, 0x2018834c)


def check_rtx(stock, new, sym, blob, w, fails):
    """M2 A5 checks; returns the extra byte windows the patch is allowed to change."""
    table, pool = sym['hb_rtx_active_tcb'], sym['hb_rtx_tcb_pool']
    n_old, n_new = 11, 12
    h = lambda img, a: struct.unpack_from('<H', img, a - BASE)[0]
    if h(stock, RTX_MAXTASKRUN) != n_old or h(new, RTX_MAXTASKRUN) != n_new:
        fails.append(f'os_maxtaskrun {h(stock, RTX_MAXTASKRUN)} -> {h(new, RTX_MAXTASKRUN)}, expected 11 -> 12')
    if w(stock, RTX_TCB_SIZE) != 12 + 52 * n_old or w(new, RTX_TCB_SIZE) != 12 + 52 * n_new:
        fails.append(f'mp_tcb_size {w(stock, RTX_TCB_SIZE):#x} -> {w(new, RTX_TCB_SIZE):#x}')
    if w(new, RTX_STACKINFO) != w(stock, RTX_STACKINFO):
        fails.append('os_stackinfo (OS_PRIVCNT / default stack) changed')
    for lits, old, tgt in ((RTX_TABLE_LITS, RTX_OLD_TABLE, table), (RTX_POOL_LITS, RTX_OLD_POOL, pool)):
        for a in lits:
            if w(stock, a) != old or w(new, a) != tgt:
                fails.append(f'literal {a:#x}: {w(stock, a):#x} -> {w(new, a):#x}, expected {old:#x} -> {tgt:#x}')
    sizes = {table: 4 * n_new, pool: 12 + 52 * n_new}
    for a, n in sizes.items():
        off = a - LOADER
        if a % 8:
            fails.append(f'RTX array {a:#x} not 8-aligned')
        if off < 0 or off + n > len(blob):
            fails.append(f'RTX array {a:#x}+{n} outside the loader blob')
        elif any(blob[off:off + n]):
            fails.append(f'RTX array {a:#x} not zero in the image')
    if not (table + sizes[table] <= pool or pool + sizes[pool] <= table):
        fails.append('RTX arrays overlap')
    # residual references: any word in the patched body pointing into the old structures
    old = [(RTX_OLD_TABLE, RTX_OLD_TABLE + 4 * n_old), (RTX_OLD_POOL, RTX_OLD_POOL + 12 + 52 * n_old)]
    nw = (LOADER - BASE) // 4
    words = struct.unpack_from(f'<{nw}I', new[:nw * 4].ljust(nw * 4, b'\0'))
    resid = [BASE + 4 * i for i, v in enumerate(words) if any(lo <= v < hi for lo, hi in old)]
    if resid:
        fails.append(f'{len(resid)} residual literals to the old table/pool, first {resid[0]:#x}')
    if sum(1 for v in words if v == RTX_STACK_POOL) != sum(
            1 for i in range(0, len(stock) - 3, 4) if w(stock, BASE + i) == RTX_STACK_POOL):
        fails.append('default stack pool references changed')
    print(f'RTX: {n_new} tasks, table {table:#x}, pool {pool:#x}, '
          f'{len(RTX_TABLE_LITS) + len(RTX_POOL_LITS)} literals + 2 config fields checked')
    win = [(a, a + 4) for a in RTX_TABLE_LITS + RTX_POOL_LITS]
    return win + [(RTX_MAXTASKRUN, RTX_MAXTASKRUN + 2), (RTX_TCB_SIZE, RTX_TCB_SIZE + 4)]


def bl_target(word, site):
    assert word >> 24 == 0xeb, f'{site:#x}: not an A32 BL ({word:#010x})'
    off = word & 0xffffff
    off -= (off & 0x800000) << 1
    return site + 8 + off * 4


def main(stock_dat, loader_dat, elf):
    stock = parse(Path(stock_dat).read_bytes()).body.decompressed
    new = parse(Path(loader_dat).read_bytes()).body.decompressed
    nm = subprocess.run(['arm-none-eabi-nm', elf], capture_output=True, text=True, check=True).stdout
    sym = {p[2]: int(p[0], 16) for p in (l.split() for l in nm.splitlines()) if len(p) == 3}
    w = lambda img, a: struct.unpack_from('<I', img, a - BASE)[0]
    fails = []
    for site, (orig, name, stock_tgt) in SITES.items():
        if name not in sym and site in (0x2009fc64, 0x2009fc78, 0x20020cc4, 0x20020d6c):
            continue                    # loaders before the M2 marker hooks
        if w(stock, site) != orig:
            fails.append(f'{site:#x}: stock word {w(stock, site):#010x} != {orig:#010x}')
        if stock_tgt is not None and bl_target(orig, site) != stock_tgt:
            fails.append(f'{site:#x}: stock BL target {bl_target(orig, site):#x} != {stock_tgt:#x}')
        got = bl_target(w(new, site), site)
        if got != sym[name]:
            fails.append(f'{site:#x}: BL -> {got:#x}, expected {name} {sym[name]:#x}')
    blob = Path(elf).with_suffix('.bin').read_bytes()
    windows = list(DATA_WINDOWS)
    # M2 B2/B3: command-table handler pointers -> loader (when the ELF has the hooks)
    for ptr, stock_h, name in ((0x2018dc2c, 0x20031890, 'hb_rtty_key'), (0x2018db9c, 0x20034564, 'hb_menu_decode'),
                                   (0x2018de0c, 0x20013fa8, 'hb_decode_txmem')):
        if name not in sym:
            continue
        if w(stock, ptr) != stock_h or w(new, ptr) != sym[name]:
            fails.append(f'cmd pointer {ptr:#x}: {w(stock, ptr):#x} -> {w(new, ptr):#x}, expected {stock_h:#x} -> {name}')
        else:
            print(f'cmd pointer {ptr:#x} -> {name} {sym[name]:#x}')
        windows.append((ptr, ptr + 4))
    if 'hb_rtx_active_tcb' in sym:
        windows += check_rtx(stock, new, sym, blob, w, fails)
    allowed = set()
    for site in SITES:
        allowed.update(range(site, site + 4))
    for lo, hi in windows:
        allowed.update(range(lo, hi))
    n = min(len(stock), len(new))
    stray = [BASE + i for i in range(n) if stock[i] != new[i] and BASE + i not in allowed]
    if stray:
        fails.append(f'{len(stray)} unexpected changed bytes, first {stray[0]:#x}')
    if any(new[len(stock):LOADER - BASE]):
        fails.append('padding before the loader is not zero')
    if new[LOADER - BASE:LOADER - BASE + len(blob)] != blob:
        fails.append('appended loader differs from loader.bin')
    if LOADER + len(blob) > APP_REGION:
        fails.append(f'loader overruns HB_APP_REGION ({len(blob)} bytes)')
    if len(new) != LOADER - BASE + len(blob):
        fails.append('trailing bytes after the loader')
    # literal targets of the three spectrum wrappers (ldr pc, =stock)
    lits = {struct.unpack_from('<I', blob, i)[0] for i in range(0, len(blob) - 3, 4)}
    for t in (0x200130a0, 0x2005fd10, 0x2005fd60):
        if t not in lits:
            fails.append(f'no literal {t:#x} in the loader (wrapper tail call)')
    print(f'loader {len(blob)} bytes at {LOADER:#x}, {len(SITES)} call sites checked, '
          f'{sum(1 for i in range(n) if stock[i] != new[i])} body bytes differ from stock')
    for f in fails:
        print('FAIL', f)
    print('OK' if not fails else f'{len(fails)} FAIL')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:4]))
