#!/usr/bin/env python3
# SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
"""M2 B4: native DECODE audio scope with an app decoder (QEMU). Uses the card built by
test_mode_cycle.py (./mode_sd.img: SKIM, XDEC, XQUAD, WORK). Through the MODE-screen cycle:
SKIM (CW) -> XDA -> deselect. Checks the loader's private cursor against the PCM queue writer
(availability, continuity, lag), the scope pixels on screen (update), re-sync on activation,
decoder change, deactivation, and the stock RTTY scope path afterwards (stock reader moves).
Usage: test_spectrum.py [--out DIR] [--loader-elf ELF]"""
import e3_config as E3
import argparse, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_icap_emu as I
T = I.T
results = []
WRITER, READER = 0x203fc000, 0x203fc001


def check(c, w):
    results.append(bool(c)); print(('PASS ' if c else 'FAIL ') + w, flush=True)


def rate(addr, secs=2.0):
    """Calls per second of the function at addr (gdb hardware breakpoint hit count)."""
    Path('./rate.gdb').write_text('set pagination off\nset confirm off\nset architecture armv7\n'
        f'target remote 127.0.0.1:1234\nhbreak *{addr:#x}\nignore 1 1000000\ncontinue\ninfo breakpoints\ndelete\ndetach\n')
    g = subprocess.Popen(['gdb-multiarch', '-nx', '-batch', '-x', './rate.gdb'], stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True)
    time.sleep(1.0 + secs)
    g.send_signal(2)
    out = g.communicate(timeout=20)[0]
    import re
    m = re.search(r'already hit (\d+) time', out)
    return int(m.group(1)) / secs if m else -1


def counts(addrs, secs=3.0):
    """Hit counts of several functions over the SAME window (one gdb session, one interrupt)."""
    cmds = 'set pagination off\nset confirm off\nset architecture armv7\ntarget remote 127.0.0.1:1234\n'
    for a in addrs:
        cmds += f'hbreak *{a:#x}\n'
    cmds += ''.join(f'ignore {i + 1} 100000000\n' for i in range(len(addrs)))
    cmds += 'continue\ninfo breakpoints\ndelete\ndetach\n'
    Path('./counts.gdb').write_text(cmds)
    g = subprocess.Popen(['gdb-multiarch', '-nx', '-batch', '-x', './counts.gdb'], stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True)
    time.sleep(1.5 + secs)
    g.send_signal(2)
    out = g.communicate(timeout=30)[0]
    import re
    hits = [int(x) for x in re.findall(r'already hit (\d+) time', out)]
    return hits if len(hits) == len(addrs) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=Path(E3.BUILD))
    ap.add_argument('--loader-elf', type=Path, default=Path(E3.LOADER_ELF))
    a = ap.parse_args()
    L = T.nm(a.loader_elf); api = L['g_api']
    for p in (T.QMP, T.FPS):
        Path(p).unlink(missing_ok=True)
    q = subprocess.Popen([str(T.QEMU), '-M', 'rz-a1h', '-display', 'none', '-monitor', 'none', '-serial', 'none',
        '-kernel', str(a.out / 'emu' / 'flash.bin'), '-global', f"rza1h-riic.image={E3.EEPROM}",
        '-qmp', f'unix:{T.QMP},server,nowait', '-chardev', f'socket,id=fpctl,path={T.FPS},server=on,wait=off',
        '-drive', 'if=sd,format=raw,file=./mode_sd.img'], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shots = a.out / 'shots-spec'; shots.mkdir(exist_ok=True)
    try:
        time.sleep(40)
        emu = T.Emu(shots)
        b = lambda x: emu.read(x, 1)[0]
        RTTY, CW = (320, 185), (195, 185)
        btn = lambda xy, st=2.5: (emu.touch(100, 15, 1.5), emu.touch(*xy, st))

        def scope(name):
            emu.shot(name)
            return subprocess.run(['magick', str(shots / f'{name}.png'), '-crop', '115x75+362+160', 'rgb:-'],
                                  capture_output=True, check=True).stdout

        def sample(n=30):
            lag, moves, last = [], 0, None
            for _ in range(n):
                w, c = b(WRITER) & 7, emu.word(L['g_spec_cursor']) & 7
                lag.append((w - c) & 7)
                if last is not None and c != last:
                    moves += 1
                last = c
                time.sleep(0.05)
            return max(lag), moves

        btn(CW)
        for _ in range(3):
            btn(RTTY)
            if (b(0x203902e8) >> 4) == 5:
                break
        btn(RTTY, 8.0)
        print('     SKIM selected:', emu.word(L['g_sel']), 'spec', emu.word(api + 20), 'armed', emu.word(L['g_spec_armed']), 'scr', b(0x203de17f))
        check(emu.word(L['g_sel']) == 1 and emu.word(api + 20) == 1 and b(0x203de17f) == 10, 'SKIM selected: DECODE open, spectrum_decoder 1')
        ws = []
        for _ in range(8):                      # 8-slot ring at ~1333 blocks/s: sample, not 1 s apart
            ws.append(b(WRITER)); time.sleep(0.037)
        check(len(set(ws)) > 1, f'PCM writer advancing (samples available) {ws}')
        lagmax, moves = sample()
        print(f'     private cursor: {moves} moves in 30 samples, max lag {lagmax} blocks of 8')
        check(emu.word(L['g_spec_armed']) == 1 and moves >= 20, 'private cursor consumed by the scope (moves continuously)')
        def snap():
            import re
            sq = T.qmp_open(T.QMP)
            hm = lambda c: T.qmp_cmd(sq, 'human-monitor-command', **{'command-line': c})['return']
            wd = lambda x: int(re.findall(r'0x([0-9a-f]{8})', hm(f'xp /1xw {x:#x}'))[-1], 16)
            T.qmp_cmd(sq, 'stop')
            r = (wd(L['g_diag_blocks']), wd(L['g_diag_spec_reads']), wd(L['g_diag_spec_syncs']),
                 ((wd(WRITER) & 0xff) - wd(L['g_spec_cursor'])) & 7)
            T.qmp_cmd(sq, 'cont'); sq.close()
            return r
        p0, r0, s0, lag0 = snap(); time.sleep(5.0); p1, r1, s1, lag1 = snap()
        lost = (p1 - p0) - (r1 - r0) - (lag1 - lag0)
        print(f'     same window (VM stopped at both ends): produced {p1 - p0}, consumed {r1 - r0}, pending {lag0}->{lag1}, re-syncs {s1 - s0}, lost {lost}')
        check(p1 - p0 > 1000 and lost == 0 and s1 == s0,
              'same window: consumed == produced within the 8-block ring (no overrun, no lost block)')
        r1 = b(READER); time.sleep(1.0); r2 = b(READER)
        print('     stock reader while app scope active:', r1, r2)
        f1 = scope('skim-scope-1'); time.sleep(1.5); f2 = scope('skim-scope-2')
        check(f1 != f2, 'scope pixels change (display updated)')
        btn(RTTY, 6.0)                                   # -> XDA
        print('     XDA:', emu.word(L['g_sel']), 'spec', emu.word(api + 20))
        lagmax, moves = sample(20)
        check(emu.word(L['g_sel']) == 2 and emu.word(api + 20) == 1 and moves >= 12,
              'decoder change (SKIM -> XDA): scope re-armed and following')
        for _ in range(6):                               # XDB, Q1..Q4, wrap
            btn(RTTY, 5.0)
        print('     after wrap: sel', emu.word(L['g_sel']), 'spec', emu.word(api + 20), 'mode', b(0x203902e8) >> 4, 'scr', b(0x203de17f))
        check(emu.word(L['g_sel']) == 0 and emu.word(api + 20) == 0, 'deactivation: spectrum_decoder 0 after deselection')
        c1 = emu.word(L['g_spec_cursor']); time.sleep(1.0); c2 = emu.word(L['g_spec_cursor'])
        check(c1 == c2 and emu.word(L['g_spec_armed']) == 0, 'private cursor frozen, disarmed')
        if b(0x203de17f) != 10:
            emu.press('MENU', 1.5); emu.touch(240, 80, 2.0)
        r1 = b(READER); time.sleep(1.0); r2 = b(READER)
        g1 = scope('stock-scope-1'); time.sleep(1.5); g2 = scope('stock-scope-2')
        print('     stock RTTY DECODE: scr', b(0x203de17f), 'stock reader', r1, r2)
        check(b(0x203de17f) == 10 and r1 != r2 and g1 != g2, 'stock RTTY scope path back (stock reader moves, pixels change)')
    finally:
        q.terminate(); q.wait(timeout=10)
    print(f'{sum(results)}/{len(results)} PASS')


if __name__ == '__main__':
    main()
