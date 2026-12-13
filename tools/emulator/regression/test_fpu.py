#!/usr/bin/env python3
# SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
"""ICAP opt-in FPU: context isolation in QEMU (MD4 firmware, unchanged). XFPU (fpu app, RTX task 12)
checks d0-d15/FPSCR across preemption while the stock RTTY DECODE scope -- VFP code on the UI task
(0x200211c4: vcvt/vmul.f64) -- runs on a steady 2125 Hz tone. Also: the stock lazy-VFP flag
(TCB+37 bit1) on task 12, scope output unchanged with/without XFPU, and fresh tasks on restart.
Usage: test_fpu.py --out BUILD_DIR_WITH_EMU --app XFPU_BUILD_DIR"""
import e3_config as E3
import argparse, math, shutil, struct, subprocess, sys, time, wave
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_icap_emu as I
T = I.T
res = []
def check(c, w):
    res.append(bool(c)); print(('PASS ' if c else 'FAIL ') + w, flush=True)

def tone(path, hz=2125, secs=4.0, rate=12000):
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(b''.join(struct.pack('<h', int(8000 * math.sin(2 * math.pi * hz * i / rate))) for i in range(int(secs * rate))))

SCOPE_BINS = 0x203a2bdc           # stock DECODE scope output: 105 bytes written by 0x200211c4's
                                 # VFP code (vmul/vdiv.f64, vcvt) on the UI task (0x20020c8c strb)
def bins_sig(emu, n=10):
    import statistics
    peaks, tops, floors = [], [], []
    for _ in range(n):
        v = list(emu.read(SCOPE_BINS, 105))
        peaks.append(v.index(max(v))); tops.append(max(v)); floors.append(statistics.median(v))
        time.sleep(1.0)
    return statistics.median(peaks), statistics.median(tops), statistics.median(floors)

def scope_sig(png):
    from PIL import Image
    im = Image.open(png).convert('L')
    box = im.crop((362, 160, 478, 238))           # DECODE scope + waterfall area
    w, h = box.size; px = box.load()
    cols = [sum(px[x, y] for y in range(h)) for x in range(w)]
    return cols.index(max(cols)), sum(cols) / w

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=Path(E3.MD4_BUILD))
    ap.add_argument('--app', type=Path, default=Path(E3.BUILD / 'diag/xfpu'))
    ap.add_argument('--loader-elf', type=Path, default=Path(E3.LOADER_ELF))
    ap.add_argument('--secs', type=int, default=40)
    a = ap.parse_args()
    W = Path('./fputest'); shutil.rmtree(W, ignore_errors=True); W.mkdir()
    shutil.copy(a.out / 'emu' / 'flash.bin', W / 'flash.bin')
    import os
    env = {**os.environ, 'PATH': '/usr/sbin:/sbin:' + os.environ['PATH']}
    subprocess.run([sys.executable, str(E3.HOMEBREW / 'qemu-machine/tools/build_sdcard.py'), '-o', str(W / 'sd.img'),
                    '--size-mb', '64'], check=True, capture_output=True, env=env)
    img = f'{W / "sd.img"}@@1M'
    subprocess.run(['mmd', '-i', img, '::homebrew', '::homebrew/XFPU'], check=True)   # XFPU only: one picker row
    subprocess.run(['mcopy', '-i', img, str(a.app / 'XFPU.BIN'), '::homebrew/'], check=True)
    wav = W / 'tone.wav'; tone(wav)
    X = T.nm(a.app / 'xfpu.elf'); L = T.nm(a.loader_elf)
    api = L['g_api']; table = L['hb_rtx_active_tcb']
    for p in (T.QMP, T.FPS): Path(p).unlink(missing_ok=True)
    q = subprocess.Popen([str(T.QEMU), '-M', 'rz-a1h', '-display', 'none', '-monitor', 'none', '-serial', 'none',
        '-kernel', str(W / 'flash.bin'), '-global', f"rza1h-riic.image={E3.EEPROM}",
        '-qmp', f'unix:{T.QMP},server,nowait', '-chardev', f'socket,id=fpctl,path={T.FPS},server=on,wait=off',
        '-drive', f'if=sd,format=raw,file={W / "sd.img"}'], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(45); emu = T.Emu(W)
        b = lambda x: emu.read(x, 1)[0]
        to_main = lambda: [emu.press('EXIT', 1.2) for _ in range(4) if b(0x203de17f) != 0]
        rd = lambda: {k: emu.word(X[k]) for k in ('xf_rounds', 'xf_reg_errors', 'xf_fpscr_errors', 'xf_calc_errors')}
        s = T.qmp_open(T.QMP); T.qmp_cmd(s, 'qom-set', path='/machine/ssif', property='af-file', value=f'{wav},gain=1,loop'); s.close()
        emu.touch(100, 15, 1.5); emu.touch(320, 185, 2.5)          # RTTY
        emu.press('MENU', 1.5); emu.touch(240, 80, 3.0)            # stock RTTY DECODE (scope: VFP on the UI task)
        time.sleep(a.secs)                                         # same settle time as with XFPU
        check(b(0x203de17f) == 10, 'stock RTTY DECODE open')
        emu.shot('a-scope-without'); sa = bins_sig(emu)
        to_main()
        for cycle in range(3):
            I.goto_apps(emu)
            labels = [x.strip(b'\0').decode() for x in I.labels_now(emu)]
            I.tap_row(emu, labels.index('XFPU'), 3.0)
            r0 = rd()
            emu.press('EXIT', 1.5); to_main()                      # window hidden, XFPU keeps running
            emu.press('MENU', 1.5); emu.touch(240, 80, 3.0)        # stock scope again, now with XFPU
            flags = []
            t0 = time.time()
            while time.time() - t0 < (a.secs if cycle == 0 else 12):
                tcb = emu.word(table + 11 * 4)
                if tcb: flags.append(b(tcb + 37))
                time.sleep(1.0)
            r1 = rd()
            if cycle == 0:
                emu.shot('b-scope-with'); sb = bins_sig(emu)
            n = r1['xf_rounds'] - r0['xf_rounds']
            check(n > 20 and r1['xf_reg_errors'] == 0 and r1['xf_fpscr_errors'] == 0 and r1['xf_calc_errors'] == 0,
                  f'cycle {cycle}: {n} XFPU rounds under preemption with the stock scope running, errors {r1}')
            check(b(0x203de17f) == 10 and any(f & 2 for f in flags),
                  f'cycle {cycle}: task 12 TCB+37 bit1 (stock lazy-VFP context) set ({sorted(set(flags))})')
            if cycle == 0:
                print('     stock scope bins (peak bin, peak level, median floor) without', sa, 'with', sb)
                # tolerances from fpu_scope_control.py: with no app at all the same tone gives peak 218.5-229
                # and floor 71.5-90 between two 10 s windows; VFP corruption would move the peak bin or
                # produce out-of-range values, not stay inside that natural spread
                check(abs(sa[0] - sb[0]) <= 1 and abs(sa[1] - sb[1]) <= 15 and abs(sa[2] - sb[2]) <= 25,
                      'stock DECODE scope VFP output unchanged with XFPU running (peak bin, level, floor)')
            to_main()
            I.goto_apps(emu)                                       # resident app: menu shows its window
            I.tap_row(emu, 8, 3.0)                                  # STOP
            check(emu.word(api + 8) == 0 and emu.word(table + 11 * 4) == 0, f'cycle {cycle}: XFPU stopped, task 12 slot free')
            to_main()
    finally:
        q.terminate(); q.wait(timeout=10)
    print(f'{sum(res)}/{len(res)} PASS')

if __name__ == '__main__':
    main()
