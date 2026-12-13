# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""Prepare stock slot A/B images for QEMU in a fresh local workspace."""
from fup import *
init = W / 'init'; init.mkdir()
A = init / 'stock142_slotA.bin'
subprocess.run([sys.executable, str(E3.HOMEBREW / 'qemu-machine/tools/build_flash.py'), str(STOCK), str(A)], check=True, capture_output=True)
f = bytearray(A.read_bytes()); s = STOCK.read_bytes()
size1 = struct.unpack_from('<I', s, 16)[0]
body = s[0x1002c:0x2c + size1]                       # what slot A holds (flash 0x10000..size1)
assert f[0x10000:size1] == body
f[0x400000:0x400000 + len(body)] = body                # slot B = same stock 1.42 body
f[0x7f0000:0x7f0010] = s[0x4f2c:0x4f3c]                 # marker as written by the updater
(init / 'stock142_slotB.bin').write_bytes(f)
print(A, sha(A)); print(init / 'stock142_slotB.bin', sha(init / 'stock142_slotB.bin')); print('size1', hex(size1), 'marker', s[0x4f2c:0x4f3c])
