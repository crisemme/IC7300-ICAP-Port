#!/usr/bin/env python3
# SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
"""M2 B2/B3 + ABI v6 + KEEP policy (QEMU). Card: FOURM.BIN (HELLO image + v2 trailer, 4 KEEP
modes F1..F4 compatible with CW/CW-R), SKIM.BIN (rf_compat CW/CW-R, activate CW), XDEC.BIN
(XDA keep CW/CW-R, XDB usbd), WORK.BIN (no trailer decoders) + SKIM data files.
Registry order (file name): F1 F2 F3 F4 SKIM XDA XDB.
Checks: stock MODE buttons and RTTY/RTTY-R untouched; sequence from CW: RTTY -> RTTY-R -> F1
(MD5: the wrap must land on normal RTTY, the title of SKIM is its manifest decoder_title)
(back to CW: previous mode), cycle through all 7 decoders with launch_mode 1..4 for FOURM and
icap_mode() for XDEC, XDB switches to USB-D, wrap -> stock RTTY; SKIM: DECODE screen, spectrum,
CW <-> CW-R keeps it, FM deselects and stops it; MENU third icon stock when nothing selected.
Usage: test_mode_cycle.py [--out DIR] [--loader-elf ELF]"""
import e3_config as E3
import argparse, os, struct, subprocess, sys, time, zlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_icap_emu as I
T = I.T
results = []
RF = {0: 'LSB', 1: 'USB', 2: 'CW', 3: 'CW-R', 4: 'RTTY', 5: 'RTTY-R', 6: 'AM', 7: 'FM', 9: 'USB-D'}


def check(c, w):
    results.append(bool(c)); print(('PASS ' if c else 'FAIL ') + w, flush=True)


def v2_trailer(image_len, modes):
    table = b''.join(struct.pack('<6sBB', n.encode(), r, 0) for n, r, _, _ in modes).ljust(32, b'\0')
    compat = [c for _, _, c, _ in modes] + [0] * (4 - len(modes))
    act = [a for _, _, _, a in modes] + [0] * (4 - len(modes))
    head = struct.pack('<IHHI32sI4H4B', 0x314d4248, 2, 64, 0, table, image_len, *compat, *act)
    return head + struct.pack('<I', zlib.crc32(head) & 0xffffffff)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=Path(E3.BUILD))
    ap.add_argument('--loader-elf', type=Path, default=Path(E3.LOADER_ELF))
    a = ap.parse_args()
    hello = (a.out / 'hello' / 'HELLO.BIN').read_bytes()[:-64]
    cw = (1 << 2) | (1 << 3)
    files = {'SKIM.BIN': (a.out / 'skim' / 'SKIM.BIN').read_bytes(),
             'XDEC.BIN': (a.out / 'xdec' / 'XDEC.BIN').read_bytes(),
             'XQUAD.BIN': (a.out / 'xquad' / 'XQUAD.BIN').read_bytes(),
             'WORK.BIN': (a.out / 'work' / 'WORK.BIN').read_bytes()}
    sd = Path('./mode_sd.img'); sd.unlink(missing_ok=True)
    env = {**os.environ, 'PATH': '/usr/sbin:/sbin:' + os.environ['PATH']}
    subprocess.run([sys.executable, str(E3.HOMEBREW / 'qemu-machine/tools/build_sdcard.py'), '-o', str(sd),
                    '--size-mb', '64'], check=True, capture_output=True, env=env)
    img = f'{sd}@@1M'
    subprocess.run(['mmd', '-i', img, '::homebrew', '::homebrew/SKIM'], check=True)
    for n, data in files.items():
        f = Path('.') / n; f.write_bytes(data)
        subprocess.run(['mcopy', '-i', img, str(f), '::homebrew/'], check=True)
    ref = Path(E3.SKIM_DATA)
    subprocess.run(['mcopy', '-i', img, str(ref / 'SKIM.CFG'), str(ref / 'SKIMDICT.BIN'), '::homebrew/SKIM/'], check=True)
    L = T.nm(a.loader_elf)
    api = L['g_api']
    xs = T.nm(a.out / 'xdec' / 'xdec.elf')
    qs = T.nm(a.out / 'xquad' / 'xquad.elf')
    for p in (T.QMP, T.FPS):
        Path(p).unlink(missing_ok=True)
    q = subprocess.Popen([str(T.QEMU), '-M', 'rz-a1h', '-display', 'none', '-monitor', 'none', '-serial', 'none',
        '-kernel', str(a.out / 'emu' / 'flash.bin'), '-global', f"rza1h-riic.image={E3.EEPROM}",
        '-qmp', f'unix:{T.QMP},server,nowait', '-chardev', f'socket,id=fpctl,path={T.FPS},server=on,wait=off',
        '-drive', f'if=sd,format=raw,file={sd}'], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shots = a.out / 'shots-mode'; shots.mkdir(exist_ok=True)
    try:
        time.sleep(40)
        emu = T.Emu(shots)
        b = lambda addr: emu.read(addr, 1)[0]
        rf = lambda: RF.get((b(0x203902e8) >> 4) + (8 if b(0x203902e9) & 1 and (b(0x203902e8) >> 4) in (0, 1, 6, 7) else 0), '?')
        sel = lambda: emu.word(L['g_sel'])
        st = lambda: dict(rf=rf(), sel=sel(), run=emu.word(L['g_run_sel']), lm=emu.word(api + 40),
                          idle=emu.word(api + 8) != 0, spec=emu.word(api + 20), scr=b(0x203de17f))

        def mode_btn(x, y, settle=2.5):
            emu.touch(100, 15, 1.5); emu.touch(x, y, settle)
        RTTY, CW, SSB, FM = (320, 185), (195, 185), (70, 185), (195, 240)

        def to_rtty_r():
            # stock RTTY key from another mode lands on the last RTTY variant used (RTTY or RTTY-R)
            for _ in range(3):
                mode_btn(*RTTY)
                if rf() == 'RTTY-R':
                    return True
            return False
        n = emu.word(L['g_dec_count'])
        names = [emu.read(L['g_dec'] + 14 * i, 6).rstrip(b'\0').decode() for i in range(n)]
        print('registry', names, 'unregistered KEEP', emu.word(L['g_meta_unregistered']))
        check(names == ['SKIM', 'XDA', 'XDB', 'Q1', 'Q2', 'Q3', 'Q4'], 'cycle registry SKIM XDA XDB Q1..Q4')
        # stock preserved with nothing selected
        mode_btn(*SSB); s0 = rf()
        mode_btn(*RTTY); s1 = rf()
        mode_btn(*RTTY); s2 = rf()
        print('     SSB->RTTY->RTTY:', s0, s1, s2, st())
        check(s1 == 'RTTY' and s2 == 'RTTY-R' and sel() == 0, 'stock: SSB -> RTTY -> RTTY-R, nothing selected')
        mode_btn(*CW); check(rf() == 'CW' and sel() == 0, 'stock: other MODE buttons unchanged (RTTY-R -> CW)')
        emu.press('MENU', 1.5); emu.touch(240, 80, 2.0)
        check(b(0x203de17f) == 13, 'MENU third icon in CW with nothing selected: stock keyer screen (13)')
        emu.press('EXIT', 1.5); emu.press('EXIT', 1.5)
        print('     screen after EXITs', b(0x203de17f))
        # sequence from CW
        to_rtty_r()
        print('     CW->RTTY->RTTY-R:', st(), 'seq', b(L['g_seq']), 'prev', b(L['g_seq_prev']))
        check(rf() == 'RTTY-R' and b(L['g_seq']) == 1 and b(L['g_seq_prev']) == 2, 'sequence open, previous mode CW')
        mode_btn(*RTTY, 8.0)
        s = st(); print('     SKIM:', s)
        check(s['sel'] == 1 and s['rf'] == 'CW' and s['idle'] and s['lm'] == 1 and s['scr'] == 10 and s['spec'] == 1,
              'SKIM: back to CW (previous mode), launch_mode 1, native DECODE open, spectrum on')
        emu.shot('skim-decode-cw')
        title = emu.cstr(emu.word(0x2032b040))
        check(title == b'SKIM fork', f'DECODE title is the SKIM manifest title ({title!r})')
        mode_btn(*RTTY, 6.0)
        s = st(); line = emu.cstr(xs['lines'] + 48) if 'lines' in xs else b'?'; print('     XDA:', s, line)
        check(s['sel'] == 2 and s['rf'] == 'CW' and s['lm'] == 1 and line == b'mode: XDA', 'XDA in CW, launch_mode 1, icap_mode() = XDA')
        check(emu.cstr(emu.word(0x2032b040)) == b'XDA DECODE', 'XDA without decoder_title: default title "XDA DECODE" (MD4 behaviour)')
        mode_btn(*RTTY, 6.0)
        s = st(); line = emu.cstr(xs['lines'] + 48) if 'lines' in xs else b'?'; print('     XDB:', s, line)
        check(s['sel'] == 3 and s['rf'] == 'USB-D' and s['lm'] == 2 and line == b'mode: XDB', 'XDB: USB-D (original usbd semantics), launch_mode 2, icap_mode() = XDB')
        for i in range(1, 5):
            mode_btn(*RTTY, 6.0)
            s = st(); line = emu.cstr(qs['lines'] + 48) if 'lines' in qs else b'?'; print(f'     Q{i}:', s, line)
            check(s['sel'] == 3 + i and s['rf'] == 'CW' and s['lm'] == i and line == f'mode: Q{i}'.encode(),
                  f'Q{i}: back to CW from USB-D (sequence previous mode), launch_mode {i}, icap_mode() = Q{i}')
        mode_btn(*RTTY, 6.0)
        s = st(); print('     wrap:', s, 'seq', b(L['g_seq']))
        check(s['sel'] == 0 and not s['idle'] and s['spec'] == 0 and b(L['g_seq']) == 0 and s['rf'] == 'RTTY',
              'wrap (MD5): deselected, app stopped, spectrum off, sequence closed, normal RTTY (not RTTY-R)')
        check(emu.word(0x2032b040) == 0x2035e344, 'DECODE title back to the stock string')
        # SKIM: CW <-> CW-R keeps it, FM deselects
        mode_btn(*CW); to_rtty_r()
        mode_btn(*RTTY, 8.0)
        s = st(); print('     SKIM again:', s)
        check(s['sel'] == 1 and s['rf'] == 'CW', 'SKIM selected again from CW')
        mode_btn(*CW, 4.0)
        s = st(); print('     CW-R:', s)
        check(s['rf'] == 'CW-R' and s['sel'] == 1 and s['idle'], 'CW -> CW-R: SKIM stays')
        mode_btn(*FM, 6.0)
        s = st(); print('     FM:', s, 'deselect_rf', emu.word(L['g_deselect_rf']))
        check(s['rf'] == 'FM' and s['sel'] == 0 and not s['idle'] and s['spec'] == 0, 'FM: SKIM deselected and stopped, spectrum off')
        emu.press('MENU', 1.5); emu.touch(240, 80, 2.0)
        check(b(0x203de17f) != 10, 'MENU third icon after deselection: stock again')
    finally:
        q.terminate(); q.wait(timeout=10)
    print(f'{sum(results)}/{len(results)} PASS')


if __name__ == '__main__':
    main()
