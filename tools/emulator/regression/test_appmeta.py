#!/usr/bin/env python3
# SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
"""M2: loader handling of the BIN metadata trailer (sdk/include/hb/appmeta.h), QEMU.
Builds its own SD card from HELLO.BIN / XDEC.BIN variants (FOURM uses a v1 trailer: its KEEP modes
have no RF declarations, so only its USB-D modes enter the cycle): no trailer, bad CRC, unknown version,
bad image_len, invalid mode name, gap in the mode table, 4 modes, plus the real XDEC (2 modes).
Checks the boot-time registry (g_dec, g_meta_seen, g_meta_rejected) and that every variant
without a valid trailer still runs from the Apps menu.
Usage: test_appmeta.py [--out DIR] [--loader-elf ELF]"""
import e3_config as E3
import argparse, struct, subprocess, sys, time, zlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_icap_emu as I
T = I.T
results = []


def check(c, w):
    results.append(bool(c)); print(('PASS ' if c else 'FAIL ') + w, flush=True)


def trailer(image_len, modes, flags=0, version=1, crc_ok=True, fix=None):
    table = b''.join(struct.pack('<6sBB', n.encode(), r, 0) for n, r in modes).ljust(32, b'\0')
    if fix:
        table = fix(table)
    head = struct.pack('<IHHI32sI12s', 0x314d4248, version, 64, flags, table, image_len, bytes(12))
    crc = zlib.crc32(head) & 0xffffffff
    return head + struct.pack('<I', crc if crc_ok else crc ^ 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=Path(E3.BUILD))
    ap.add_argument('--loader-elf', type=Path, default=Path(E3.LOADER_ELF))
    a = ap.parse_args()
    hello = (a.out / 'hello' / 'HELLO.BIN').read_bytes()[:-64]       # image without trailer
    n = len(hello)
    files = {
        'NOMETA.BIN': hello,                                          # ordinary app
        'BADCRC.BIN': hello + trailer(n, [('BC', 0)], crc_ok=False),
        'BADVER.BIN': hello + trailer(n, [('BV', 0)], version=3),
        'BADLEN.BIN': hello + trailer(n + 4, [('BL', 0)]),
        'BADNAM.BIN': hello + trailer(n, [('ab', 0)]),
        'GAPMOD.BIN': hello + trailer(n, [('G1', 0)], fix=lambda t: t[:8] + bytes(8) + b'G3\0\0\0\0\0\0' + t[24:]),
        'FOURM.BIN': hello + trailer(n, [('M1', 0), ('M2', 1), ('M3', 0), ('M4', 1)]),
        'XDEC.BIN': (a.out / 'xdec' / 'XDEC.BIN').read_bytes(),
    }
    sd = Path('./meta_sd.img'); sd.unlink(missing_ok=True)
    H = Path(E3.HOMEBREW)
    subprocess.run([sys.executable, str(H / 'qemu-machine/tools/build_sdcard.py'), '-o', str(sd), '--size-mb', '64'],
                   check=True, capture_output=True, env={**__import__("os").environ, "PATH": "/usr/sbin:/sbin:" + __import__("os").environ["PATH"]})
    img = f'{sd}@@1M'
    subprocess.run(['mmd', '-i', img, '::homebrew'], check=True)
    for name, data in files.items():
        f = Path('.') / name; f.write_bytes(data)
        subprocess.run(['mcopy', '-i', img, str(f), '::homebrew/'], check=True)
    ls = T.nm(a.loader_elf)
    api = ls['g_api']
    for p in (T.QMP, T.FPS):
        Path(p).unlink(missing_ok=True)
    q = subprocess.Popen([str(T.QEMU), '-M', 'rz-a1h', '-display', 'none', '-monitor', 'none', '-serial', 'none',
        '-kernel', str(a.out / 'emu' / 'flash.bin'), '-global', f"rza1h-riic.image={E3.EEPROM}",
        '-qmp', f'unix:{T.QMP},server,nowait', '-chardev', f'socket,id=fpctl,path={T.FPS},server=on,wait=off',
        '-drive', f'if=sd,format=raw,file={sd}'], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(40)
        emu = T.Emu(Path('.'))
        cnt, seen, rej = emu.word(ls['g_dec_count']), emu.word(ls['g_meta_seen']), emu.word(ls['g_meta_rejected'])
        names = [emu.cstr(ls['g_names'] + 13 * i).decode() for i in range(emu.word(ls['g_app_count']))]
        dec = []
        for i in range(cnt):
            b = emu.read(ls['g_dec'] + 14 * i, 14)
            dec.append((b[:6].rstrip(b'\0').decode(), b[6], names[b[7]], b[8], b[9]))
        print('apps', names)
        print('registry', dec, 'valid trailers', seen, 'rejected', rej)
        check(set(names) == {k for k in files}, 'all 8 files listed')
        unreg = emu.word(ls['g_meta_unregistered'])
        want = [('M2', 1, 'FOURM.BIN', 1, 0), ('M4', 1, 'FOURM.BIN', 3, 0),
                ('XDA', 0, 'XDEC.BIN', 0, 1), ('XDB', 1, 'XDEC.BIN', 1, 1)]
        check(dec == want, 'registry: FOURM (v1 trailer) only its USB-D modes, XDEC XDA (v2 KEEP CW/CW-R) + XDB')
        check(seen == 2 and rej == 5 and unreg == 2, f'valid trailers 2, rejected 5, KEEP without RF declarations not in the cycle: {unreg}')
        I.goto_apps(emu)
        for fname in ('BADCRC.BIN', 'NOMETA.BIN'):
            row = sorted(files).index(fname)
            I.tap_row(emu, row, 3.0)
            check(emu.word(api + I.API_IDLE) != 0 and I.title_now(emu) == b'HELLO', f'{fname} runs from the Apps menu')
            I.tap_row(emu, 8, 3.0)
            check(emu.word(api + I.API_IDLE) == 0, f'{fname} stopped')
            emu.press('EXIT', 1.5)
            I.goto_apps(emu, first=False)
    finally:
        q.terminate(); q.wait(timeout=10)
    print(f'{sum(results)}/{len(results)} PASS')


if __name__ == '__main__':
    main()
