#!/usr/bin/env python3
# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""M2 A5 dynamic check (QEMU + gdbstub), no apps started:
 1. at rt_sys_init entry: loader blob intact in RAM (MMU view), new RTX arrays zero, writable;
 2. after rt_sys_init: table cleared for 12 entries, pool formatted;
 3. after boot: access watchpoints on the OLD os_active_TCB table / TCB pool never fire;
    11 stock tasks in slots 1..11 with stock priorities, slot 12 free.
Usage: OUT=LOCAL_BUILD rtx_boot.py [seconds]"""
import e3_config as E3
import os, re, subprocess, sys, time, struct
from pathlib import Path
OUT = E3.BUILD
QEMU = Path(E3.QEMU)
REPO = Path(E3.HOMEBREW)
ELF = E3.LOADER_ELF
SECS = int(sys.argv[1]) if len(sys.argv) > 1 else 40
nm = subprocess.run(["arm-none-eabi-nm", str(ELF)], capture_output=True, text=True, check=True).stdout
sym = {p[2]: int(p[0], 16) for p in (l.split() for l in nm.splitlines()) if len(p) == 3}
TABLE, POOL = sym["hb_rtx_active_tcb"], sym["hb_rtx_tcb_pool"]
blob = ELF.with_suffix(".bin")
W = Path("./rtxboot"); W.mkdir(exist_ok=True)
OLD_T, OLD_P = 0x204201a4, 0x20415c20
if os.environ.get("CONTROL"):  # positive control: watch the NEW structures, must fire
    OLD_T, OLD_P = TABLE, POOL
gdbcmd = f"""set pagination off
set confirm off
set architecture armv7
target remote 127.0.0.1:1234
hbreak *0x20187f0c
continue
echo \\n@@ AT rt_sys_init\\n
p/x $pc
p/x $cpsr
dump binary memory {W}/pre_blob.bin 0x20600000 {0x20600000 + blob.stat().st_size:#x}
x/12wx {TABLE:#x}
set var *(unsigned int*){TABLE:#x} = 0xa5a5a5a5
set var *(unsigned int*){POOL + 12 + 52*12 - 4:#x} = 0x5a5a5a5a
x/1wx {TABLE:#x}
x/1wx {POOL + 12 + 52*12 - 4:#x}
set var *(unsigned int*){TABLE:#x} = 0
set var *(unsigned int*){POOL + 12 + 52*12 - 4:#x} = 0
x/1wx {TABLE:#x}
delete
tbreak *($lr & ~1)
continue
echo \\n@@ AFTER rt_sys_init\\n
p/x $pc
x/2hx 0x2033602c
x/1wx 0x2033604c
x/12wx {TABLE:#x}
x/4wx {POOL:#x}
dump binary memory {W}/old_table0.bin {OLD_T:#x} {OLD_T + 44:#x}
dump binary memory {W}/old_pool0.bin {OLD_P:#x} {OLD_P + 0x248:#x}
awatch *(unsigned char(*)[44]){OLD_T:#x}
awatch *(unsigned char(*)[0x248]){OLD_P:#x}
continue
echo \\n@@ STOPPED\\n
p/x $pc
info breakpoints
x/12wx {TABLE:#x}
source {W}/slots.py
dump binary memory {W}/old_table1.bin {OLD_T:#x} {OLD_T + 44:#x}
dump binary memory {W}/old_pool1.bin {OLD_P:#x} {OLD_P + 0x248:#x}
dump binary memory {W}/pool1.bin {POOL:#x} {POOL + 12 + 52*12:#x}
detach
"""
(W / "slots.py").write_text(f"""import gdb
inf = gdb.selected_inferior()
for i in range(12):
    t = int.from_bytes(inf.read_memory({TABLE:#x} + 4 * i, 4).tobytes(), "little")
    if t:
        b = inf.read_memory(t, 4).tobytes()
        print("@@ slot", i + 1, hex(t), "state", b[1], "prio", b[2], "id", b[3])
    else:
        print("@@ slot", i + 1, "free")
""")
(W / "cmds.gdb").write_text(gdbcmd)
D = OUT / "emu"
q = subprocess.Popen([str(QEMU), "-M", "rz-a1h", "-display", "none", "-monitor", "none", "-serial", "none",
    "-kernel", str(D / "flash.bin"), "-global", f"rza1h-riic.image={E3.EEPROM}",
    "-drive", f"if=sd,format=raw,file={D / 'sdcard.img'}", "-s", "-S"],
    stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(1)
    g = subprocess.Popen(["gdb-multiarch", "-nx", "-batch", "-x", str(W / "cmds.gdb")],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    t0 = time.time(); out = []
    import threading
    def rd():
        for l in g.stdout: out.append(l)
    th = threading.Thread(target=rd); th.start()
    # interrupt the final 'continue' after SECS of guest run once the watchpoints are armed
    while g.poll() is None:
        if any("@@ AFTER" in l for l in out) and not hasattr(rd, "t"):
            rd.t = time.time()
        if hasattr(rd, "t") and time.time() - rd.t > SECS and not any("@@ STOPPED" in l for l in out):
            g.send_signal(2); time.sleep(5)
        if time.time() - t0 > SECS + 120:
            g.kill(); break
        time.sleep(0.5)
    th.join(5)
    print("".join(out)[-6000:])
finally:
    q.terminate(); q.wait(timeout=10)
pre = (W / "pre_blob.bin").read_bytes(); ref = blob.read_bytes()
print("blob intact at rt_sys_init:", pre == ref, len(pre), len(ref))
for n in ("old_table", "old_pool"):
    a, b = (W / f"{n}0.bin").read_bytes(), (W / f"{n}1.bin").read_bytes()
    print(n, "unchanged after rt_sys_init:", a == b, "nonzero bytes:", sum(1 for x in b if x))
p = (W / "pool1.bin").read_bytes()
print("pool header", [hex(x) for x in struct.unpack_from("<3I", p)])
