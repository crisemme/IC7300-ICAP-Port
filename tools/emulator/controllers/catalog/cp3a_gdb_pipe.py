#!/usr/bin/env python3
# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""Bridge GDB's documented remote pipe transport to QEMU's pipe chardev FIFOs."""
import os
import select
import sys
base=sys.argv[1]
rx=os.open(base+'.out',os.O_RDONLY|os.O_NONBLOCK)
tx=os.open(base+'.in',os.O_WRONLY)
while True:
    ready,_,_=select.select([0,rx],[],[],10)
    for src in ready:
        data=os.read(src,65536)
        if not data:raise SystemExit(0)
        dst=tx if src==0 else 1
        while data:
            count=os.write(dst,data);data=data[count:]
