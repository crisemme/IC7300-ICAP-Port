#!/usr/bin/env python3
# SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
"""Test helper: copy of an ICAP BIN with a v3 trailer and a different DECODE title for mode 0
(recomputes the extension crc). Usage: retitle_bin.py IN OUT TITLE"""
import struct, sys, zlib
src, dst, title = sys.argv[1], sys.argv[2], sys.argv[3]
b = bytearray(open(src, 'rb').read())
meta, ext = b[-64:], b[-192:-64]
assert meta[:4] == b'HBM1' and struct.unpack_from('<H', meta, 4)[0] == 3, 'not a v3 trailer'
assert len(title) <= 29
ext[0:30] = title.encode('ascii').ljust(30, b'\0')
ext[124:128] = struct.pack('<I', zlib.crc32(bytes(ext[:124])) & 0xffffffff)
b[-192:-64] = ext
open(dst, 'wb').write(b)
