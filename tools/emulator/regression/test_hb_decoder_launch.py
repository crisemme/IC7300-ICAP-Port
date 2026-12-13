#!/usr/bin/env python3
# SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
"""M2: Homebrew Apps launch of decoder-class apps (QEMU). An app that owns registered decoders
(RF-declared KEEP or USB-D modes) tapped in SD CARD > Homebrew Apps is selected as a decoder, like
the MODE cycle, and started on the native DECODE with its launch_mode; apps without registered
decoders (HELLO, XMENU = KEEP mode without RF declarations) keep the generic window launch.
Card: ./mode_sd.img (test_mode_cycle.py) + HELLO.BIN + XMENU.BIN."""
import e3_config as E3
import argparse, os, shutil, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_icap_emu as I
from test_skim_cw import cw_wav
from test_md5_native import title_extent, SKIM_TITLE_X
T = I.T
res = []


def check(c, w):
    res.append(bool(c)); print(('PASS ' if c else 'FAIL ') + w, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=Path(E3.BUILD))
    ap.add_argument('--loader-elf', type=Path, default=Path(E3.LOADER_ELF))
    ap.add_argument('--cycles', type=int, default=3)
    a = ap.parse_args()
    sd = Path('./hbl_sd.img'); shutil.copy('./mode_sd.img', sd)
    for n, f in (('HELLO.BIN', a.out / 'hello' / 'HELLO.BIN'), ('XMENU.BIN', a.out / 'xmenu' / 'XMENU.BIN')):
        t = Path('.') / n; t.write_bytes(f.read_bytes())
        subprocess.run(['mcopy', '-o', '-i', f'{sd}@@1M', str(t), '::homebrew/'], check=True)
    L = T.nm(a.loader_elf); api = L['g_api']
    S = T.nm(a.out / 'skim' / 'skim.elf')
    wav = Path('./hbl_cw.wav'); cw_wav(wav, 'CQ CQ DE IZ0IEN IZ0IEN K')
    for p in (T.QMP, T.FPS):
        Path(p).unlink(missing_ok=True)
    q = subprocess.Popen([str(T.QEMU), '-M', 'rz-a1h', '-display', 'none', '-monitor', 'none', '-serial', 'none',
        '-kernel', str(a.out / 'emu' / 'flash.bin'), '-global', f"rza1h-riic.image={E3.EEPROM}",
        '-qmp', f'unix:{T.QMP},server,nowait', '-chardev', f'socket,id=fpctl,path={T.FPS},server=on,wait=off',
        '-drive', f'if=sd,format=raw,file={sd}'], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shots = a.out / 'shots-hbl'; shots.mkdir(exist_ok=True)
    try:
        time.sleep(40)
        emu = T.Emu(shots)
        b = lambda x: emu.read(x, 1)[0]
        RF = {2: 'CW', 3: 'CW-R', 4: 'RTTY', 5: 'RTTY-R', 7: 'FM'}
        st = lambda: dict(rf=RF.get(b(0x203902e8) >> 4, b(0x203902e8) >> 4), sel=emu.word(L['g_sel']),
                          lm=emu.word(api + 40), idle=emu.word(api + 8) != 0, spec=emu.word(api + 20), scr=b(0x203de17f))
        dname = lambda s: emu.read(L['g_dec'] + 14 * (s - 1), 6).split(b'\0')[0] if s else b''
        title = lambda: emu.cstr(emu.word(0x2032b040))
        btn = lambda xy, t=2.5: (emu.touch(100, 15, 1.5), emu.touch(*xy, t))
        CW, RTTY, FM = (195, 185), (320, 185), (195, 240)

        def picker(name, settle=8.0, first=True):
            if os.environ.get('HBL_DEBUG'):       # step-by-step trace of the menu path
                tr = [b(0x203de17f)]
                if first:
                    for k, xy in (('MENU', None), ('SET', (430, 180)), ('p2', (448, 170)), ('SD', (150, 117)), ('p2/3', (448, 170)), ('p3/3', (448, 170))):
                        emu.press('MENU') if xy is None else emu.touch(*xy)
                        tr.append((k, b(0x203de17f))); emu.shot(f'dbg-{name}-{len(tr)}-{k.replace("/", "_")}')
                emu.touch(150, 55, 3.0); tr.append(('HB', b(0x203de17f)))
                print('     trace', tr, flush=True)
            else:
                I.goto_apps(emu, first)
            labels = [x.strip(b'\0').decode() for x in I.labels_now(emu)]
            if name not in labels:
                print('     picker labels', labels, 'screen', b(0x203de17f), flush=True)
                emu.shot(f'picker-miss-{name}')
            I.tap_row(emu, labels.index(name), settle)

        def stop_by_fm(what):
            btn(FM, 6.0)
            s = st()
            check(s['sel'] == 0 and not s['idle'] and s['spec'] == 0 and s['scr'] != 10 and I.stock_screen_restored(emu),
                  f'{what}: FM -> decoder deselected, app STOP, spectrum off, DECODE given back, picker stock ({s})')

        btn(CW)
        # 1. SKIM from Homebrew Apps in CW
        picker('SKIM')
        s = st()
        check(dname(s['sel']) == b'SKIM' and s['lm'] == 1 and s['idle'] and s['spec'] == 1 and s['scr'] == 10
              and s['rf'] == 'CW' and title() == b'SKIM fork',
              f'SKIM from Homebrew Apps (CW): decoder SKIM, launch_mode 1, manifest title "SKIM fork", spectrum on, RF kept ({s})')
        sq = T.qmp_open(T.QMP)
        T.qmp_cmd(sq, 'human-monitor-command', **{'command-line': 'pmemsave 0x20397166 0x5ed "./hbl_text0.bin"'})
        time.sleep(1.0); sq.close()
        t0 = Path('./hbl_text0.bin').read_bytes().split(b'\0')[0].decode('latin-1')
        emu.shot('skim-first-open')
        check('RTTY Encode' not in t0 and 'EA5JLJ' not in t0 and 'porting' not in t0,
              f'first open (MD5): stock RTTY banner cleared, no credit line in the DECODE text ({t0[:60]!r})')
        sq = T.qmp_open(T.QMP)
        T.qmp_cmd(sq, 'qom-set', path='/machine/ssif', property='af-file', value=f'{wav},gain=1,loop'); sq.close()
        time.sleep(45)
        sq = T.qmp_open(T.QMP)
        T.qmp_cmd(sq, 'human-monitor-command', **{'command-line': 'pmemsave 0x20397166 0x5ed "./hbl_text.bin"'})
        T.qmp_cmd(sq, 'qom-set', path='/machine/ssif', property='af-file', value=''); sq.close()
        text = Path('./hbl_text.bin').read_bytes().split(b'\0')[0].decode('latin-1')
        emu.shot('after-skim-decode')
        check('CQ' in text and 'IZ0IEN' in text, f'CW decoded into the native DECODE: {text[-80:]!r}')
        r0 = emu.word(L['g_txmem_refused'])
        emu.touch(335, 255, 2.5)
        check(b(0x203de17f) == 10 and emu.word(L['g_txmem_refused']) == r0 + 1 and not b(0x203902d4) >> 7,
              'TX MEM refused while SKIM owns the DECODE (no TX)')
        emu.press('EXIT', 2.0)
        s = st()
        check(s['scr'] != 10 and s['idle'] and dname(s['sel']) == b'SKIM', f'EXIT: DECODE closed, SKIM stays ({s})')
        emu.press('MENU', 1.5); emu.touch(240, 80, 2.0)
        check(b(0x203de17f) == 10, 'third MENU icon reopens the SKIM-owned DECODE')
        stop_by_fm('SKIM')
        # 2. from an incompatible RF mode: rf_activate (CW) through the cycle's primitives
        picker('SKIM')
        s = st()
        emu.shot('after-skim-from-fm')
        lo, hi = title_extent(shots / 'after-skim-from-fm.png')
        check(lo is not None and abs(lo - SKIM_TITLE_X[0]) <= 2 and abs(hi - SKIM_TITLE_X[1]) <= 2,
              f'framebuffer after the launch from FM shows the SKIM DECODE title (x {lo}..{hi})')
        check(dname(s['sel']) == b'SKIM' and s['rf'] == 'CW' and s['scr'] == 10 and s['lm'] == 1,
              f'SKIM from Homebrew Apps in FM: radio to CW (rf_activate), DECODE open ({s})')
        stop_by_fm('SKIM from FM')
        # 3. repeated activation / termination (MD5: the framebuffer must show the SKIM DECODE title,
        # not only screen id 10: the RC1 display freeze kept the picker image on screen)
        def fb_ok(name):
            emu.shot(name); lo, hi = title_extent(shots / f'{name}.png')
            return lo is not None and abs(lo - SKIM_TITLE_X[0]) <= 2 and abs(hi - SKIM_TITLE_X[1]) <= 2
        ok = True
        for i in range(a.cycles):
            btn(CW); picker('SKIM')
            s1 = st(); f1 = fb_ok(f'cycle-{i}'); btn(FM, 6.0); s2 = st()
            ok &= dname(s1['sel']) == b'SKIM' and s1['scr'] == 10 and s1['idle'] and f1 and s2['sel'] == 0 and not s2['idle']
        check(ok, f'{a.cycles} repeated Homebrew Apps SKIM start/stop cycles')
        # 4. another decoder-class app: XDEC -> XDA in CW (first reachable decoder of the app)
        btn(CW); picker('XDEC', 5.0)
        s = st()
        check(dname(s['sel']) == b'XDA' and s['lm'] == 1 and s['scr'] == 10, f'XDEC from Homebrew Apps: decoder XDA, launch_mode 1 ({s})')
        stop_by_fm('XDEC')
        # 5. generic apps unchanged
        btn(CW); picker('HELLO', 4.0)
        s = st()
        emu.shot('hello-generic')
        check(s['sel'] == 0 and s['lm'] == 0 and s['idle'] and s['scr'] == 0x63 and I.title_now(emu) == b'HELLO',
              f'HELLO: generic window app (borrowed list, launch_mode 0) ({s})')
        I.tap_row(emu, 8, 3.0)
        check(emu.word(api + 8) == 0, 'HELLO STOP')
        emu.press('EXIT', 2.0)
        picker("XMENU", 4.0, first=False)   # EXIT from HELLO lands on the SD CARD page
        rows = I.labels_now(emu); s = st()
        check(s['sel'] == 0 and s['lm'] == 0 and s['scr'] == 0x63 and rows[1] == b'mode: -',
              f'XMENU (KEEP without RF declarations): generic launch, icap_mode "-" ({rows[1]!r})')
        I.tap_row(emu, 8, 3.0); emu.press('EXIT', 2.0)
        check(emu.word(api + 8) == 0 and I.stock_screen_restored(emu), 'XMENU STOP, original UI back')
        # 6. native MODE path unchanged
        for _ in range(4):                                  # leave the SET/SD CARD pages
            if b(0x203de17f) == 0:
                break
            emu.press('EXIT', 1.5)
        btn(CW)
        pre = st()['rf']                                    # CW or CW-R (the CW button toggles)
        for _ in range(3):
            btn(RTTY)
            if (b(0x203902e8) >> 4) == 5:
                break
        btn(RTTY, 8.0)
        s = st()
        check(dname(s['sel']) == b'SKIM' and s['rf'] == pre and s['lm'] == 1 and s['scr'] == 10,
              f'MODE cycle RTTY -> RTTY-R -> SKIM unchanged, back to the previous mode {pre} ({s})')
        stop_by_fm('MODE-cycle SKIM')
        check(emu.word(L['g_picker_sel']) == 3 + a.cycles, f"loader picker selections {emu.word(L['g_picker_sel'])}")
    finally:
        q.terminate(); q.wait(timeout=10)
    print(f'{sum(res)}/{len(res)} PASS')


if __name__ == '__main__':
    main()
