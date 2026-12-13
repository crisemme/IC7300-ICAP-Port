# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""Recovery simulation: change ONLY the 16-byte marker block of a flash image (what an external
JTAG/SPI write would do), cold-boot it, record which image runs. Usage: marker_only.py NAME FLASH_IN set|erase"""
import sys, json, time
from fup import *
from run_case import evidence
name, fin, op = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
d = W / name; d.mkdir(parents=True, exist_ok=False)
f = bytearray(fin.read_bytes()); before = bytes(f)
blk = b'\xff' * 0x10000
if op == 'set':
    blk = STOCK.read_bytes()[0x4f2c:0x4f3c] + b'\xff' * (0x10000 - 16)
f[0x7f0000:0x800000] = blk
(d / 'flash.bin').write_bytes(f)
diff = [hex(x) for x in range(0, len(f), 0x10000) if f[x:x + 0x10000] != before[x:x + 0x10000]]
L = T.nm(LOADER_ELF)
q = boot(d / 'flash.bin', None, d / 'flash_saved.bin')
try:
    time.sleep(45); emu = T.Emu(d); ev = evidence(emu, L); emu.shot('boot')
finally:
    q.terminate(); q.wait(timeout=10)
out = dict(case=name, flash_in_sha=sha(fin), op=op, changed_blocks=diff, flash_sha=sha(d / 'flash.bin'), boot=ev)
(d / 'evidence.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
