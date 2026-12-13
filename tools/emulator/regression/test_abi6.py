#!/usr/bin/env python3
# SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
"""M2: ABI v6 compatibility (QEMU). (1) v6 loader: a v5 app (M1 HELLO) runs from the Apps menu,
a v6 app started from the menu as a generic app reports no decoder mode (icap_mode -> "-", launch_mode 0).
Since the Homebrew-Apps decoder launch fix, XDEC (registered decoders) is routed to its decoder from
the menu; the generic case is XMENU (same source, KEEP mode without RF declarations: menu only).
(2) v5 loader (M1 flash): a v6 app is refused (never entered).
Usage: test_abi6.py [--out DIR] [--m1 DIR]"""
import e3_config as E3
import argparse, subprocess, sys, time, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_icap_emu as I
T = I.T
results = []


def check(c, w):
    results.append(bool(c)); print(('PASS ' if c else 'FAIL ') + w, flush=True)


def card(path, files):
    path.unlink(missing_ok=True)
    env = {**os.environ, 'PATH': '/usr/sbin:/sbin:' + os.environ['PATH']}
    subprocess.run([sys.executable, str(E3.HOMEBREW / 'qemu-machine/tools/build_sdcard.py'), '-o', str(path),
                    '--size-mb', '64'], check=True, capture_output=True, env=env)
    img = f'{path}@@1M'
    subprocess.run(['mmd', '-i', img, '::homebrew'], check=True)
    for name, src in files.items():
        dst = Path('.') / name
        dst.write_bytes(Path(src).read_bytes())
        subprocess.run(['mcopy', '-i', img, str(dst), '::homebrew/'], check=True)


def boot(flash, sd):
    for p in (T.QMP, T.FPS):
        Path(p).unlink(missing_ok=True)
    return subprocess.Popen([str(T.QEMU), '-M', 'rz-a1h', '-display', 'none', '-monitor', 'none', '-serial', 'none',
        '-kernel', str(flash), '-global', f"rza1h-riic.image={E3.EEPROM}",
        '-qmp', f'unix:{T.QMP},server,nowait', '-chardev', f'socket,id=fpctl,path={T.FPS},server=on,wait=off',
        '-drive', f'if=sd,format=raw,file={sd}'], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=Path(E3.BUILD))
    ap.add_argument('--m1', type=Path, default=Path(E3.ABI5_BUILD))
    a = ap.parse_args()
    files = {'HELLO5.BIN': a.m1 / 'hello' / 'HELLO.BIN', 'XMENU.BIN': a.out / 'xmenu' / 'XMENU.BIN'}
    sd = Path('./abi_sd.img'); card(sd, files)
    v6 = T.nm(Path(E3.LOADER_ELF))['g_api']
    q = boot(a.out / 'emu' / 'flash.bin', sd)
    try:
        time.sleep(35)
        emu = T.Emu(Path('.'))
        check(emu.word(v6) == 6, 'v6 loader reports abi_version 6')
        I.goto_apps(emu)
        I.tap_row(emu, 0, 3.0)
        check(emu.word(v6 + I.API_IDLE) != 0 and I.title_now(emu) == b'HELLO', 'v5 app (M1 HELLO) runs on the v6 loader')
        I.tap_row(emu, 8, 3.0); emu.press('EXIT', 1.5)
        I.goto_apps(emu, first=False)
        I.tap_row(emu, 1, 3.0)
        rows = I.labels_now(emu)
        print('     XMENU rows', rows[:2], 'launch_mode', emu.word(v6 + 40))
        check(emu.word(v6 + 40) == 0 and rows[1] == b'mode: -', 'v6 app from the Apps menu: launch_mode 0, icap_mode() empty')
        I.tap_row(emu, 8, 3.0)
    finally:
        q.terminate(); q.wait(timeout=10)
    v5 = T.nm(Path(E3.ABI5_ELF))['g_api']
    q = boot(a.m1 / 'emu' / 'flash.bin', sd)
    try:
        time.sleep(35)
        emu = T.Emu(Path('.'))
        check(emu.word(v5) == 5, 'M1 loader reports abi_version 5')
        I.goto_apps(emu)
        I.tap_row(emu, 1, 3.0)
        check(emu.word(v5 + I.API_IDLE) == 0, 'v6 app refused by the v5 loader (never entered)')
    finally:
        q.terminate(); q.wait(timeout=10)
    print(f'{sum(results)}/{len(results)} PASS')


if __name__ == '__main__':
    main()
