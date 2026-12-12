# Emulator regression architecture

IC-12. Project fixtures build on jeskko's existing machine models, audio stimulus, SDK tests and QMP/GDB helpers. They add scoped lifecycle, RF policy, metadata and decoder scenarios. Frozen `tests/run_regression.sh` records:

| Suite | Initial frozen result |
| --- | --- |
| MODE cycle | 19/19 |
| Spectrum | 9/9 |
| DECODE UI | 9/9 |
| RTX | 37/38 |
| Kill during I/O | 9/9 |
| App metadata | 7/7 |
| ABI 6 | 5/5 |
| Synthetic SKIM CW | 1/1 |
| SKIM live pitch | 5/5 |
| Homebrew decoder launch | 19/19 |
| Total | **120/121** |

The RTX boot probe “stock PCM queue writer moves” read the same value `0x506` twice one second apart. An isolated full RTX rerun passed **38/38**. Sampling aliasing of an eight-slot wrapping index is suspected but unproved; the initial failure is retained, not relabeled a clean 121/121 run.

Manual QEMU checks additionally exercised both launch paths, CW activation, CW↔CW-R persistence, live pitch/waterfall movement, FIL1/2/3, departure to USB/LSB, repeated stop/reactivation. Spectrum continuity compares counters within the same stopped measurement window, avoiding older unreliable rate sampling.

Fixtures include TICK, WORK, XDEC, XFIO and XKIO; two tests target SKIM specifically. QEMU verifies the reached control paths, not real cache coherency, SD faults, physical timing or sustained decoder capacity. Tests are not rerun as part of this documentation task.
