# Static and dynamic diagnostics

Original controllers supplemented upstream SDK smoke tests, QMP and GDB helpers. loader analysis scripts decoded the helper and five consumer callers, asserted alias arithmetic, inspected registers/stack and probed MMU/marker state. standalone catalog correction prepared fixtures for fifteen rows and fourteen apps and used bounded headless transports with pipe/QMP and GDB/MI orchestration.

The intended assertion matrix was broader than execution coverage. Three standalone catalog correction attempts stopped before flag checks or with debugger/controller errors; boot, branch/thunk loading and SD entry were reached, but full per-row execution remains incomplete. The [static reproducer](../findings/001-reproduction.md) is publicly executable with separately obtained firmware; the larger private harness is not distributed.

Later diagnostic scripts inspected decoder picker/launch state, traced 2,827 sector DMA setups, recorded updater flash writes and compared marker-only images. Their model IDs and ABI fields place them after the early audit; they are not evidence of an earlier guest-memory remap.

[SKDIAG](../applications/skim/hardware-performance.md) is a separate post-freeze read-loop/decoder-cost experiment, with QEMU smoke only. It preserves upstream `cwdec.c`. Generic TICK/WORK/XDEC/XFIO/XKIO fixtures isolate runtime concerns rather than modifying SKIM to test everything. Historical tool errors are preserved as limits, not reclassified as product failures or passing assertions.
