#!/usr/bin/env python3
# SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
"""M2 end-to-end: SKIM (upstream sources, unchanged) decodes a known synthetic CW signal in QEMU.
The existing emulator stimulus path is used as is: ssif.c's DX_REC L file input
(qom-set /machine/ssif af-file "<wav>,gain=G,loop"), i.e. the same 48 kHz RX-audio ring the
loader/runtime read. The WAV (12 kHz mono 16-bit, pure Python, no numpy) carries 20 WPM Morse
at the configured CW pitch with raised-cosine edges. SKIM is selected through the native MODE
cycle from CW (card ./mode_sd.img from test_mode_cycle.py); the check reads the native DECODE
text object 0x20397166 and the runtime queue counters.
Usage: test_skim_cw.py [--out DIR] [--loader-elf ELF] [--text TEXT] [--wait S]"""
import e3_config as E3
import argparse, math, struct, subprocess, sys, time, wave
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_icap_emu as I
T = I.T
MORSE = {'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.', 'F': '..-.', 'G': '--.', 'H': '....',
         'I': '..', 'J': '.---', 'K': '-.-', 'L': '.-..', 'M': '--', 'N': '-.', 'O': '---', 'P': '.--.',
         'Q': '--.-', 'R': '.-.', 'S': '...', 'T': '-', 'U': '..-', 'V': '...-', 'W': '.--', 'X': '-..-',
         'Y': '-.--', 'Z': '--..', '0': '-----', '1': '.----', '2': '..---', '3': '...--', '4': '....-',
         '5': '.....', '6': '-....', '7': '--...', '8': '---..', '9': '----.', '/': '-..-.'}


def cw_wav(path, text, wpm=20, hz=600, rate=12000, edge=0.005, amp=0.5):
    dot = 1.2 / wpm
    seq = []                                     # (on, seconds)
    for w, word in enumerate(text.split()):
        if w:
            seq.append((False, 7 * dot))
        for c, ch in enumerate(word):
            if c:
                seq.append((False, 3 * dot))
            for e, sym in enumerate(MORSE[ch]):
                if e:
                    seq.append((False, dot))
                seq.append((True, dot if sym == '.' else 3 * dot))
    seq.append((False, 14 * dot))
    out, t = bytearray(), 0
    for on, dur in seq:
        n = int(dur * rate)
        for i in range(n):
            g = 0.0
            if on:
                x = min(i, n - 1 - i) / (edge * rate)
                g = 1.0 if x >= 1 else 0.5 - 0.5 * math.cos(math.pi * x)
            out += struct.pack('<h', int(32767 * amp * g * math.sin(2 * math.pi * hz * t / rate)))
            t += 1
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(bytes(out))
    return len(out) / 2 / rate


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=Path(E3.BUILD))
    ap.add_argument('--loader-elf', type=Path, default=Path(E3.LOADER_ELF))
    ap.add_argument('--text', default='CQ CQ DE IZ0IEN IZ0IEN K')
    ap.add_argument('--wait', type=float, default=60.0)
    ap.add_argument('--gain', default='1')
    a = ap.parse_args()
    wav = Path('./skim_cw.wav')
    secs = cw_wav(wav, a.text)
    print(f'stimulus: "{a.text}" 20 WPM 600 Hz, {secs:.1f} s, looped')
    L = T.nm(a.loader_elf)
    S = T.nm(a.out / 'skim' / 'skim.elf')
    for p in (T.QMP, T.FPS):
        Path(p).unlink(missing_ok=True)
    q = subprocess.Popen([str(T.QEMU), '-M', 'rz-a1h', '-display', 'none', '-monitor', 'none', '-serial', 'none',
        '-kernel', str(a.out / 'emu' / 'flash.bin'), '-global', f"rza1h-riic.image={E3.EEPROM}",
        '-qmp', f'unix:{T.QMP},server,nowait', '-chardev', f'socket,id=fpctl,path={T.FPS},server=on,wait=off',
        '-drive', 'if=sd,format=raw,file=./mode_sd.img'], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shots = a.out / 'shots-skim'; shots.mkdir(exist_ok=True)
    ok = True
    try:
        time.sleep(40)
        emu = T.Emu(shots)
        b = lambda x: emu.read(x, 1)[0]
        btn = lambda xy, st=2.5: (emu.touch(100, 15, 1.5), emu.touch(*xy, st))
        btn((195, 185))
        for _ in range(3):
            btn((320, 185))
            if (b(0x203902e8) >> 4) == 5:
                break
        btn((320, 185), 8.0)
        print('selected', emu.word(L['g_sel']), 'mode nibble', b(0x203902e8) >> 4, 'screen', b(0x203de17f))
        s = T.qmp_open(T.QMP)
        print('af-file:', T.qmp_cmd(s, 'qom-set', path='/machine/ssif', property='af-file', value=f'{wav},gain={a.gain},loop'))
        s.close()
        time.sleep(a.wait)
        sq = T.qmp_open(T.QMP)
        T.qmp_cmd(sq, 'human-monitor-command', **{'command-line': 'pmemsave 0x20397166 0x5ed "./skim_text.bin"'})
        sq.close()
        text = Path('./skim_text.bin').read_bytes().split(b'\0')[0].decode('latin-1')
        head, tail = emu.word(S['dq_head']), emu.word(S['dq_tail'])
        print('DECODE text object:', repr(text[-300:]))
        print('runtime DECODE queue head/tail', head, tail, 'dropped', emu.word(S['icc_diag'] + 44))
        emu.shot('skim-cw-decode')
        hit = all(w in text for w in ('CQ', 'IZ0IEN'))
        print(('PASS' if hit else 'FAIL'), 'SKIM decoded the CW stimulus into the native DECODE (CQ, IZ0IEN)')
        ok = hit
    finally:
        q.terminate(); q.wait(timeout=10)
    print('1/1 PASS' if ok else '0/1 PASS')


if __name__ == '__main__':
    main()
