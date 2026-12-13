#!/usr/bin/env python3
# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""Debug probe: boot, start TICK, dump runtime/task variables from guest RAM."""
import e3_config as E3
import subprocess, sys, time, struct, os
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, str(E3.HOMEBREW / 'sdk/loader'))
import test_emu as T
import test_icap_emu as I

import os
OUT = E3.ABI5_BUILD
D = OUT / "emu"
elf = OUT / "tick" / "tick.elf"
sym = T.nm(elf)
for p in (T.QMP, T.FPS):
    Path(p).unlink(missing_ok=True)
proc = subprocess.Popen([str(T.QEMU), '-M', 'rz-a1h', '-display', 'none', '-monitor', 'none', '-serial', 'none',
    '-kernel', str(D / 'flash.bin'), '-global', f"rza1h-riic.image={E3.EEPROM}",
    '-qmp', f'unix:{T.QMP},server,nowait', '-chardev', f'socket,id=fpctl,path={T.FPS},server=on,wait=off',
    '-drive', f"if=sd,format=raw,file={D / 'sdcard.img'}"], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(35)
    emu = T.Emu(D / 'shots')
    I.goto_apps(emu)
    I.tap_row(emu, 2, 4.0)
    for name in ('tid', 'task_done', 'task_result', 'stack_lo', 'stack_hi', 'popup_requested', 'popup_pending', 'icc_stopping'):
        if name in sym:
            print(name, hex(emu.word(sym[name])))
    print('icc_diag.last_error', struct.unpack('<i', emu.read(sym['icc_diag'] + 40, 4))[0])
    print('popup_req', emu.cstr(sym['popup_req']))
    print('active TCB[0..15]', [hex(emu.word(0x204201a4 + 4 * i)) for i in range(16)])
    print('maxtaskrun', emu.read(0x2033602c, 2).hex())
    sl = emu.word(sym['stack_lo'])
    if sl:
        print('stack top words', [hex(emu.word(emu.word(sym['stack_hi']) - 4 * k)) for k in range(1, 9)])
    emu.shot('probe')
finally:
    proc.terminate(); proc.wait(timeout=10)
