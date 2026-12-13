# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
import sys, time, shutil, threading, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'regression'))
import e3_config as E3
sys.path.insert(0, str(E3.HOMEBREW / 'qemu-machine/tools'))
import test_icap_emu as I
from gdbrsp import GdbRsp
from collections import Counter
T = I.T
W = Path.cwd() / 'sdprobe'; W.mkdir()
shutil.copy(E3.MD4_BUILD / 'emu/flash.bin', W / 'flash.bin')
shutil.copy(E3.MD4_BUILD / 'emu/sdcard.img', W / 'sd.img')
for p in (T.QMP, T.FPS): Path(p).unlink(missing_ok=True)
q = subprocess.Popen([str(T.QEMU), '-M', 'rz-a1h', '-display', 'none', '-monitor', 'none', '-serial', 'none',
    '-kernel', str(W / 'flash.bin'), '-global', f"rza1h-riic.image={E3.EEPROM}",
    '-qmp', f'unix:{T.QMP},server,nowait', '-chardev', f'socket,id=fpctl,path={T.FPS},server=on,wait=off',
    '-drive', f'if=sd,format=raw,file={W / "sd.img"}', '-gdb', 'tcp:127.0.0.1:1234'], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
hits = []; stop = False; err = []
try:
    time.sleep(45)
    emu = T.Emu(W)
    I.goto_apps(emu); time.sleep(3)
    labels = [x.strip(b'\0').decode() for x in I.labels_now(emu)]
    print('labels', labels, flush=True)
    g = GdbRsp(); g.handshake()
    try:
        g.interrupt(); g.wait_stop(5)
    except Exception:
        pass
    g.set_breakpoint(0x200cdb34); g.set_breakpoint(0x200cdb14)
    g.cont()
    def loop():
        while not stop:
            try: g.wait_stop(1.0)
            except TimeoutError: continue
            except Exception as e: err.append(repr(e)); return
            r = g.read_registers(); hits.append((r['r15'], r['r0'], r['r1'], r['r2'], r['r3']))
            g.cont()
    th = threading.Thread(target=loop, daemon=True); th.start()
    I.tap_row(emu, labels.index('SKIM'), 5.0)
    t0 = time.time()
    while time.time() - t0 < 240 and emu.word(T.nm(E3.MD4_BUILD / 'loader-build/loader.elf')['g_api'] + 8) == 0:
        time.sleep(5)
    time.sleep(5); stop = True; th.join(3)
    c = Counter()
    for pc, r0, r1, r2, r3 in hits:
        reg = 'app 0x20610000-0x2070ffff' if 0x20610000 <= r0 < 0x20710000 else ('fw <0x205dcf60' if r0 < 0x205dcf60 else 'other')
        c[(hex(pc), reg, r2 if pc == 0x200cdb34 else r1, r3 if pc == 0x200cdb34 else '-')] += 1
    for k, v in sorted(c.items()): print(k, v)
    print('buffers', sorted({hex(h[1]) for h in hits})[:20]); print('errors', err)
finally:
    stop = True
    q.terminate(); q.wait(timeout=10)
