#!/usr/bin/env python3
# SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
"""M2 A6 step 10: load measurements in QEMU with the app in the RTX 12th slot.
Conditions: idle (no app), SKIM (LIVE RX), WORK (CPU-bound). For each: UI key latency
(MENU/EXIT -> stock screen id change, polled through QMP), CPU share per task (os_tsk.run sampled
with the VM stopped), and for SKIM the runtime audio counters (12 kHz input, 8 kHz output,
overruns, 48 kHz gaps) over a fixed window. QEMU timing is not hardware timing: the numbers
compare conditions with each other, they are not absolute budgets."""
import e3_config as E3
import sys, time, struct, subprocess, collections, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_icap_emu as I
import test_rtx_emu as R
T = I.T
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(E3.BUILD)
LOADER = Path(E3.LOADER_ELF)
ls = T.nm(LOADER); API, TABLE = ls['g_api'], ls['hb_rtx_active_tcb']
NAMES = {}


def latency(emu, reps=6):
    """MENU, then time two screen changes polled through QMP: tap SET (menu -> SET screen) and
    EXIT (SET -> back). Returns (median, max) in seconds; includes ~10-30 ms of QMP polling."""
    out = []
    for _ in range(reps):
        emu.press('EXIT', 0.8)
        emu.press('MENU', 1.0)
        for act in (lambda: emu.touch(430, 180, 0.0), lambda: emu.press('EXIT', 0.0)):
            s0 = emu.read(T.CURRENT_SCREEN, 1)[0]
            t0 = time.time()
            act()
            while emu.read(T.CURRENT_SCREEN, 1)[0] == s0 and time.time() - t0 < 5:
                time.sleep(0.01)
            out.append(time.time() - t0)
            time.sleep(0.5)
    out.sort()
    return out[len(out) // 2], out[-1]


def share(emu, n=60):
    s = T.qmp_open(T.QMP)
    c = collections.Counter()
    for _ in range(n):
        T.qmp_cmd(s, 'stop')
        r = T.qmp_cmd(s, 'human-monitor-command', **{'command-line': f'xp /1xw {R.OS_TSK:#x}'})['return']
        T.qmp_cmd(s, 'cont')
        run = int(re.findall(r'0x([0-9a-f]{8})', r)[-1], 16)
        c[NAMES.get(run, hex(run))] += 1
        time.sleep(0.05)
    s.close()
    return {k: f'{100 * v / n:.0f}%' for k, v in c.most_common()}


def main():
    for p in (T.QMP, T.FPS):
        Path(p).unlink(missing_ok=True)
    D = OUT / 'emu'
    q = subprocess.Popen([str(T.QEMU), '-M', 'rz-a1h', '-display', 'none', '-monitor', 'none', '-serial', 'none',
        '-kernel', str(D / 'flash.bin'), '-global', f"rza1h-riic.image={E3.EEPROM}",
        '-qmp', f'unix:{T.QMP},server,nowait', '-chardev', f'socket,id=fpctl,path={T.FPS},server=on,wait=off',
        '-drive', f"if=sd,format=raw,file={D / 'sdcard.img'}"], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(35)
        emu = T.Emu(OUT / 'shots-rtx')
        for i in range(11):
            NAMES[emu.word(TABLE + 4 * i)] = f'task{i + 1}'
        NAMES[0x20478f18] = 'idle'
        cond = sys.argv[2].split(',') if len(sys.argv) > 2 else ['idle', 'skim', 'work']
        if 'idle' in cond:
            print('idle : latency median/max %.2f/%.2f s' % latency(emu), share(emu), flush=True)
        if 'skim' in cond:
            sym = T.nm(OUT / 'skim' / 'skim.elf')
            R.launch(emu, 'SKIM', 6.0, first=True)
            NAMES[emu.word(TABLE + 44)] = 'APP'
            d = sym['icc_diag']
            f = lambda: struct.unpack('<10I', emu.read(d, 40))
            a = f(); t0 = time.time(); time.sleep(10.0); b = f(); dt = time.time() - t0
            names = ('in12k', 'out8k', 'lost12k', 'gaps48k', 'clipped', 'busy_ms', 'longest_ms', 'decoders', 'stack', 'io_err')
            print('skim : rates/s', {n: round((y - x) / dt) for n, x, y in zip(names[:2], a, b)},
                  'totals', dict(zip(names[2:], b[2:])), flush=True)
            print('skim : busy fraction %.0f%%' % (100 * (b[5] - a[5]) / (dt * 1000)), flush=True)
            print('skim : CPU', share(emu), flush=True)
            print('skim : latency median/max %.2f/%.2f s' % latency(emu), flush=True)
            c = f(); print('skim : after latency test, lost12k', c[2], 'gaps', c[3], flush=True)
            emu.press('EXIT', 1.0)
            I.goto_apps(emu, first=True)                # the picker shows the background app window
            I.tap_row(emu, 8, 4.0)
            print('skim : stopped', emu.word(API + I.API_IDLE) == 0, 'slot12', hex(emu.word(TABLE + 44)),
                  'spectrum_decoder', emu.word(API + I.API_SPEC), 'task_done', emu.word(sym['task_done']),
                  'stack_lo', hex(emu.word(sym['stack_lo'])), 'last_error', struct.unpack('<i', emu.read(sym['icc_diag'] + 40, 4))[0], flush=True)
            R.dismiss(emu)
        if 'work' in cond:
            # A non-background app is stopped when its window is hidden, so the menu round trip
            # cannot be used with WORK alive. Instead: STOP tap -> icc_stopping set by the UI
            # thread (input handled while the CPU-bound app task is ready), TICK as reference.
            first = 'skim' not in cond
            for name in ('TICK', 'WORK'):
                sym = T.nm(OUT / name.lower() / f'{name.lower()}.elf')
                lat = []
                for k in range(4):
                    R.launch(emu, name, 3.0, first=first); first = False
                    NAMES[emu.word(TABLE + 44)] = 'APP'
                    if k == 0:
                        print(f'{name.lower()} : CPU', share(emu, 40), flush=True)
                    for _ in range(2):
                        emu.touch(448, 170, 1.0)            # to the page with the STOP row
                    t0 = time.time()
                    emu.touch(150, T.ROW_Y[0], 0.0)         # STOP
                    while not emu.read(sym['icc_stopping'], 1)[0] and time.time() - t0 < 5:
                        time.sleep(0.01)
                    lat.append(time.time() - t0)
                    t1 = time.time()
                    while emu.word(TABLE + 44) and time.time() - t1 < 8:
                        time.sleep(0.1)
                    if name == 'WORK':
                        R.dismiss(emu)                      # kill popup + leave the picker
                    else:
                        emu.press('EXIT', 1.5)
                lat.sort()
                print(f'{name.lower()} : STOP tap -> UI thread handled: median/max %.2f/%.2f s' % (lat[len(lat) // 2], lat[-1]), flush=True)
    finally:
        q.terminate(); q.wait(timeout=10)


if __name__ == '__main__':
    main()
