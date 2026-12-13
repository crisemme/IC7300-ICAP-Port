#!/usr/bin/env python3
# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""M2: SKIM follows the radio's CW PITCH (patch skim-pitch-modecfg + @MODECFG pitch=) and the
DECODE scope window is centred on it (QEMU, card ./mode_sd.img from test_mode_cycle.py).
CW PITCH is changed through the stock UI (MULTI push > CW PITCH > MULTI knob, 5 Hz per detent),
before the start and again while SKIM runs. Stimulus: CW at the first pitch."""
import e3_config as E3
import argparse, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_icap_emu as I
from test_skim_cw import cw_wav
T = I.T
CFG_PITCH = 15 * 4          # skim.c cfg: mode,det,chans,cols,dcols,decode,log,wpm,tmin,tmax,tone,spec,fonttest,pause,calls,pitch


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=Path(E3.BUILD))
    ap.add_argument('--loader-elf', type=Path, default=Path(E3.LOADER_ELF))
    ap.add_argument('--steps1', type=int, default=20)      # 600 -> 700 Hz
    ap.add_argument('--steps2', type=int, default=-30)     # 700 -> 550 Hz while running
    a = ap.parse_args()
    S = T.nm(a.out / 'skim' / 'skim.elf')
    for p in (T.QMP, T.FPS):
        Path(p).unlink(missing_ok=True)
    q = subprocess.Popen([str(T.QEMU), '-M', 'rz-a1h', '-display', 'none', '-monitor', 'none', '-serial', 'none',
        '-kernel', str(a.out / 'emu' / 'flash.bin'), '-global', f"rza1h-riic.image={E3.EEPROM}",
        '-qmp', f'unix:{T.QMP},server,nowait', '-chardev', f'socket,id=fpctl,path={T.FPS},server=on,wait=off',
        '-drive', 'if=sd,format=raw,file=./mode_sd.img'], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shots = a.out / 'shots-pitch'; shots.mkdir(exist_ok=True)
    res = []
    chk = lambda c, w: (res.append(bool(c)), print(('PASS ' if c else 'FAIL ') + w, flush=True))
    try:
        time.sleep(40)
        emu = T.Emu(shots)
        b = lambda x: emu.read(x, 1)[0]
        pitch = lambda: int.from_bytes(emu.read(0x203de73c, 2), 'little')
        skim_pitch = lambda: int.from_bytes(emu.read(S['cfg'] + CFG_PITCH, 4), 'little', signed=True)
        def set_pitch(steps):
            emu.press('MULTI', 2.0); emu.touch(440, 160, 1.0)
            emu.fp.multi(steps); time.sleep(1.5)
            emu.press('MULTI', 1.5)
            return pitch()
        btn = lambda xy, st=2.5: (emu.touch(100, 15, 1.5), emu.touch(*xy, st))
        btn((195, 185))                                     # CW
        p1 = set_pitch(a.steps1)
        chk(p1 == 600 + 5 * a.steps1, f'radio CW PITCH set through MULTI: {p1} Hz')
        wav = Path('./skim_pitch.wav'); cw_wav(wav, 'CQ CQ DE IZ0IEN IZ0IEN K', hz=p1)
        for _ in range(3):
            btn((320, 185))
            if (b(0x203902e8) >> 4) == 5:
                break
        btn((320, 185), 8.0)                                # SKIM, back in CW
        s = T.qmp_open(T.QMP)
        T.qmp_cmd(s, 'qom-set', path='/machine/ssif', property='af-file', value=f'{wav},gain=1,loop')
        s.close()
        time.sleep(20)
        chk(skim_pitch() == p1, f'SKIM cfg.pitch = radio pitch at start ({skim_pitch()})')
        emu.shot(f'scope-{p1}')
        time.sleep(25)
        p2 = set_pitch(a.steps2)
        t0 = time.time()
        while time.time() - t0 < 6 and skim_pitch() != p2:
            time.sleep(0.5)
        chk(p2 != p1 and skim_pitch() == p2,   # the knob accelerates: only the direction is fixed
            f'pitch changed while SKIM runs: radio {p2}, SKIM {skim_pitch()} after {time.time() - t0:.1f} s')
        chk(b(0x203de17f) == 10, f'still on the DECODE screen ({b(0x203de17f)})')
        time.sleep(3)
        emu.shot(f'scope-{p2}')
        for _ in range(4):                                  # back to 600 (knob acceleration)
            if pitch() == 600:
                break
            set_pitch((600 - pitch()) // 5)
        chk(pitch() == 600, f'radio CW PITCH restored: {pitch()}')
    finally:
        q.terminate(); q.wait(timeout=10)
    print(f'{sum(res)}/{len(res)} PASS')


if __name__ == '__main__':
    main()
