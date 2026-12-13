#!/usr/bin/env python3
# SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
"""M2 B3: native DECODE surface for an app decoder (QEMU, card ./mode_sd.img). XDA (XDEC,
KEEP CW/CW-R) selected from CW: decode lines reach the DECODE; HOLD holds them; EXIT leaves the
DECODE while the decoder and the app stay; the third MENU icon reopens the DECODE; a decoder
deselection (FM) stops the app and gives the screen back.
Usage: test_decode_ui.py [--out DIR] [--loader-elf ELF]"""
import e3_config as E3
import argparse, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_icap_emu as I
T = I.T
results = []


def check(c, w):
    results.append(bool(c)); print(('PASS ' if c else 'FAIL ') + w, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=Path(E3.BUILD))
    ap.add_argument('--loader-elf', type=Path, default=Path(E3.LOADER_ELF))
    a = ap.parse_args()
    L = T.nm(a.loader_elf); api = L['g_api']
    X = T.nm(a.out / 'xdec' / 'xdec.elf')
    for p in (T.QMP, T.FPS):
        Path(p).unlink(missing_ok=True)
    q = subprocess.Popen([str(T.QEMU), '-M', 'rz-a1h', '-display', 'none', '-monitor', 'none', '-serial', 'none',
        '-kernel', str(a.out / 'emu' / 'flash.bin'), '-global', f"rza1h-riic.image={E3.EEPROM}",
        '-qmp', f'unix:{T.QMP},server,nowait', '-chardev', f'socket,id=fpctl,path={T.FPS},server=on,wait=off',
        '-drive', 'if=sd,format=raw,file=./mode_sd.img'], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shots = a.out / 'shots-decode'; shots.mkdir(exist_ok=True)
    try:
        time.sleep(40)
        emu = T.Emu(shots)
        b = lambda x: emu.read(x, 1)[0]
        btn = lambda xy, st=2.5: (emu.touch(100, 15, 1.5), emu.touch(*xy, st))
        RTTY, CW, FM = (320, 185), (195, 185), (195, 240)
        dq = lambda: (emu.word(X['dq_head']), emu.word(X['dq_tail']))
        btn(CW)
        for _ in range(3):
            btn(RTTY)
            if (b(0x203902e8) >> 4) == 5:
                break
        btn(RTTY, 8.0); btn(RTTY, 6.0)                   # SKIM, then XDA
        check(emu.word(L['g_sel']) == 2 and b(0x203de17f) == 10, 'XDA selected, native DECODE open')
        h1, t1 = dq(); time.sleep(3.0); h2, t2 = dq()
        emu.shot('xda-decode')
        check(h2 > h1 and t2 == h2, f'decode lines published to the DECODE ({h1}->{h2})')
        emu.touch(145, 255, 1.0)                          # HOLD
        h3, t3 = dq(); time.sleep(3.0); h4, t4 = dq()
        check(b(0x2039005c) & 2 and h4 > h3 and t4 == t3, f'HOLD: queue held ({t3}={t4}) while lines arrive')
        emu.touch(145, 255, 2.0)
        check(dq()[1] == dq()[0], 'HOLD off: held lines flushed')
        emu.shot('xda-decode-noBanner')
        r0 = emu.word(L['g_txmem_refused'])
        emu.touch(335, 255, 2.5)                          # TX MEM
        print('     TX MEM with app decoder: scr', b(0x203de17f), 'refused', emu.word(L['g_txmem_refused']) - r0)
        check(b(0x203de17f) == 10 and emu.word(L['g_txmem_refused']) == r0 + 1 and (b(0x203902d4) >> 7) == 0,
              'TX MEM refused while the app decoder owns the DECODE (no RTTY MEMORY screen, no TX)')
        emu.press('EXIT', 2.0)
        print('     after EXIT: scr', b(0x203de17f), 'sel', emu.word(L['g_sel']), 'idle', emu.word(api + 8) != 0)
        check(b(0x203de17f) != 10 and emu.word(L['g_sel']) == 2 and emu.word(api + 8) != 0, 'EXIT: DECODE closed, decoder and app stay')
        emu.press('MENU', 1.5); emu.touch(240, 80, 2.0)
        check(b(0x203de17f) == 10, 'third MENU icon reopens the native DECODE for the app decoder')
        btn(FM, 6.0)
        print('     FM: scr', b(0x203de17f), 'sel', emu.word(L['g_sel']), 'idle', emu.word(api + 8) != 0, 'spec', emu.word(api + 20))
        check(emu.word(L['g_sel']) == 0 and emu.word(api + 8) == 0 and emu.word(api + 20) == 0 and b(0x203de17f) != 10,
              'FM: decoder deselected, app stopped, spectrum off, DECODE given back')
        btn(RTTY, 2.5)                                   # stock RTTY (nothing selected)
        emu.press('MENU', 1.5); emu.touch(240, 80, 2.0)
        r0 = emu.word(L['g_txmem_refused'])
        emu.touch(335, 255, 2.5)
        print('     stock TX MEM: scr', b(0x203de17f))
        check(b(0x203de17f) == 12 and emu.word(L['g_txmem_refused']) == r0, 'no app decoder: TX MEM stock again (RTTY MEMORY screen)')
        emu.press('EXIT', 1.5)
    finally:
        q.terminate(); q.wait(timeout=10)
    print(f'{sum(results)}/{len(results)} PASS')


if __name__ == '__main__':
    main()
