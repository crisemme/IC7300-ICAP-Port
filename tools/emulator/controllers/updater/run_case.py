#!/usr/bin/env python3
# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""One native-update case: boot FLASH_IN with a card holding DAT, run SET > SD Card > Firmware Update
through the stock UI, let the firmware restart itself, then cold-restart QEMU from the saved flash.
Usage: run_case.py NAME FLASH_IN DAT SDNAME"""
import sys, json, time, shutil
from fup import *

def regions(a, b):
    out = []
    for blk in range(0, len(a), 0x10000):
        if a[blk:blk + 0x10000] != b[blk:blk + 0x10000]:
            out.append(hex(blk))
    return out

LD = {'md4': (E3.MD4_BUILD / 'loader-build/loader.bin').read_bytes()[:256],
      'md5': (E3.BUILD / 'loader-build/loader.bin').read_bytes()[:256]}

def evidence(emu, L):
    b = lambda x: emu.read(x, 1)[0]
    w = emu.word
    ram = emu.read(0x20600000, 256)
    lid = next((k for k, v in LD.items() if ram == v), 'none' if ram == bytes(256) else 'OTHER')
    return dict(running_loader=lid, loader_word0=hex(w(0x20600000)), abi=w(L['g_api']), sd_items=w(0x20199500),
                idle_site=emu.read(0x20052f64, 4).hex(), audio_site=emu.read(0x200606d8, 4).hex(),
                xip_marker=emu.read(0x187f0000, 16).hex(), screen=b(0x203de17f))

def nav_to_fu(emu):
    emu.press('MENU'); emu.touch(430, 180); emu.touch(448, 170); emu.touch(150, 117, 2.0)
    emu.touch(448, 170, 1.5); emu.touch(150, 117, 3.0)

def main():
    name, fin, dat, sdname = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
    d = W / name; d.mkdir(parents=True, exist_ok=False)
    L = T.nm(LOADER_ELF)
    ev = dict(case=name, flash_in=str(fin), flash_in_sha=sha(fin), dat=str(dat), dat_sha=sha(dat), sd_name=sdname)
    shutil.copy(fin, d / 'flash_before.bin')
    sd = d / 'sd.img'; sdcard(dat, sd, sdname)
    save = d / 'flash_after_update.bin'
    t0 = time.time()
    q = boot(d / 'flash_before.bin', sd, save)
    try:
        time.sleep(45); emu = T.Emu(d)
        ev['before'] = evidence(emu, L); emu.shot('00-booted')
        nav_to_fu(emu); emu.shot('01-fu-page1')
        emu.touch(448, 170, 2.0); emu.touch(215, 243, 2.5)          # agree YES
        emu.shot('02-backup-q'); emu.touch(357, 192, 3.0)          # backup? NO
        emu.shot('03-list'); emu.touch(150, 55, 3.0)               # pick the file
        emu.shot('04-confirm')
        emu.fp.touch(215, 243, 1.6); time.sleep(2.0)               # hold YES
        ev['started_s'] = round(time.time() - t0, 1)
        last, stable, n = None, 0, 0
        while time.time() - t0 < 900:
            time.sleep(10); n += 1
            if n <= 18: emu.shot(f'1{n:02d}-progress')
            m = save.stat().st_mtime if save.exists() else None
            stable = stable + 1 if (m is not None and m == last) else 0
            last = m
            if m is not None and stable >= 9:                       # no flash write for 90 s
                break
        ev['flash_quiet_s'] = round(time.time() - t0, 1)
        emu.shot('20-after-restart')
        ev['after_restart_in_process'] = evidence(emu, L)
    finally:
        q.terminate(); q.wait(timeout=10)
    a = (d / 'flash_before.bin').read_bytes(); b = save.read_bytes() if save.exists() else a
    ev['changed_64k_blocks'] = regions(a, b)
    ev['marker_before'] = a[0x7f0000:0x7f0010].hex(); ev['marker_after'] = b[0x7f0000:0x7f0010].hex()
    # cold restart from the saved flash
    shutil.copy(save if save.exists() else d / 'flash_before.bin', d / 'flash_cold.bin')
    q = boot(d / 'flash_cold.bin', sd, d / 'flash_cold_saved.bin')
    try:
        time.sleep(45); emu = T.Emu(d)
        ev['cold_boot'] = evidence(emu, L); emu.shot('30-cold-boot')
        nav_to_fu(emu); emu.shot('31-fu-reachable')
        ev['fu_reachable_screen'] = emu.read(0x203de17f, 1)[0]
        emu.press('EXIT', 1.5); emu.press('EXIT', 1.5); emu.press('EXIT', 1.5)
    finally:
        q.terminate(); q.wait(timeout=10)
    ev['cold_flash_changed'] = (d / 'flash_cold_saved.bin').exists()
    (d / 'evidence.json').write_text(json.dumps(ev, indent=1))
    print(json.dumps(ev, indent=1))

if __name__ == '__main__':
    main()
