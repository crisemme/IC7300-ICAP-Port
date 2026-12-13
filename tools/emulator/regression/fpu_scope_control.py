# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
import e3_config as E3
import sys, time, shutil, subprocess, os
import test_icap_emu as I
import test_fpu as F
from pathlib import Path
T = I.T
W = Path('./fpuctrl'); W.mkdir()
shutil.copy(E3.VFP_BUILD / 'emu/flash.bin', W / 'flash.bin')
env = {**os.environ, 'PATH': '/usr/sbin:/sbin:' + os.environ['PATH']}
subprocess.run([sys.executable, str(E3.HOMEBREW / 'qemu-machine/tools/build_sdcard.py'), '-o', str(W / 'sd.img'), '--size-mb', '64'], check=True, capture_output=True, env=env)
img = f'{W / "sd.img"}@@1M'
subprocess.run(['mmd', '-i', img, '::homebrew', '::homebrew/XFPU'], check=True)
for b in (E3.VFP_BUILD / 'xfpu/XFPU.BIN', E3.VFP_BUILD / 'work/WORK.BIN'):
    subprocess.run(['mcopy', '-i', img, b, '::homebrew/'], check=True)
wav = W / 'tone.wav'; F.tone(wav)
for p in (T.QMP, T.FPS): Path(p).unlink(missing_ok=True)
q = subprocess.Popen([str(T.QEMU), '-M', 'rz-a1h', '-display', 'none', '-monitor', 'none', '-serial', 'none',
    '-kernel', str(W / 'flash.bin'), '-global', f"rza1h-riic.image={E3.EEPROM}",
    '-qmp', f'unix:{T.QMP},server,nowait', '-chardev', f'socket,id=fpctl,path={T.FPS},server=on,wait=off',
    '-drive', f'if=sd,format=raw,file={W / "sd.img"}'], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(45); emu = T.Emu(W); b = lambda x: emu.read(x, 1)[0]
    to_main = lambda: [emu.press('EXIT', 1.2) for _ in range(4) if b(0x203de17f) != 0]
    s = T.qmp_open(T.QMP); T.qmp_cmd(s, 'qom-set', path='/machine/ssif', property='af-file', value=f'{wav},gain=1,loop'); s.close()
    emu.touch(100, 15, 1.5); emu.touch(320, 185, 2.5)
    def decode(): emu.press('MENU', 1.5); emu.touch(240, 80, 3.0)
    def launch(name):
        to_main(); I.goto_apps(emu); labels = [x.strip(b'\0').decode() for x in I.labels_now(emu)]
        I.tap_row(emu, labels.index(name), 3.0); emu.press('EXIT', 1.5); to_main(); decode()
    def stop():
        to_main(); I.goto_apps(emu); I.tap_row(emu, 8, 8.0); to_main(); decode()
    decode(); time.sleep(30); print('baseline1', F.bins_sig(emu), flush=True)
    time.sleep(20); print('baseline2', F.bins_sig(emu), flush=True)
    launch('WORK'); time.sleep(30); print('WORK(soft CPU hog)', F.bins_sig(emu), flush=True)
    stop(); time.sleep(20); print('after WORK', F.bins_sig(emu), flush=True)
    launch('XFPU'); time.sleep(30); print('XFPU', F.bins_sig(emu), flush=True)
finally:
    q.terminate(); q.wait(timeout=10)
