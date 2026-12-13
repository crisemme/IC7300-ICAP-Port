# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""Native firmware-update test harness (QEMU only, disposable images in the operator-selected scratch directory)."""
import sys, subprocess, time, shutil, hashlib, struct
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'regression'))
import e3_config as E3
import test_icap_emu as I
T = I.T
import os
# MD5 RC validation: per-process isolation for parallel cases (sockets; images live in the case dir)
_tag = os.environ.get('FUP_TAG')
if _tag:
    T.QMP = f'./fup5_{_tag}_qmp.sock'; T.FPS = f'./fup5_{_tag}_fp.sock'
W = Path.cwd()
LOADER_ELF = E3.LOADER_ELF
MD4 = (E3.MD4_BUILD / 'hb_loader_142_v5.dat')
MD5 = (E3.BUILD / 'hb_loader_142_v5.dat')
STOCK = E3.STOCK_DAT
SDTOOL = str(E3.HOMEBREW / 'qemu-machine/tools/build_sdcard.py')

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def sdcard(dat, out, name='7300_999.dat'):
    import os
    env = {**os.environ, 'PATH': '/usr/sbin:/sbin:' + os.environ['PATH']}
    subprocess.run([sys.executable, SDTOOL, str(dat), '-o', str(out), '--name', name], check=True, capture_output=True, env=env)

def boot(flash, sd, save):
    for p in (T.QMP, T.FPS): Path(p).unlink(missing_ok=True)
    args = [str(T.QEMU), '-M', 'rz-a1h', '-display', 'none', '-monitor', 'none', '-serial', 'none',
            '-kernel', str(flash), '-global', f"rza1h-riic.image={E3.EEPROM}",
            '-global', f'rza1h-spibsc.save-file={save}',
            '-qmp', f'unix:{T.QMP},server,nowait', '-chardev', f'socket,id=fpctl,path={T.FPS},server=on,wait=off']
    if sd: args += ['-drive', f'if=sd,format=raw,file={sd}']
    return subprocess.Popen(args, stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
