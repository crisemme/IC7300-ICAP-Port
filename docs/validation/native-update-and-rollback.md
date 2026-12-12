# Native update and bidirectional rollback

This project independently validates **Icom's existing updater and two-slot design**, following jeskko's prior boot/update research. It does not introduce a bootloader or automatic fallback.

Historical QEMU tests used the exact [software floating-point baseline candidate](software-floating-point-baseline.md), stock 1.42, saved flash writes and a fresh process for cold boot. The UI path was MENU → SET → SD Card → Firmware Update, agreement, no backup, select file, hold YES. Input rejection was tested with one byte flipped at DAT offset `0x100000`, without fixing its checksum.

| Case | Initial state / action | Observed QEMU result |
| --- | --- | --- |
| A1 | Stock A active; install software floating-point baseline | 37 slot-B blocks plus marker; software floating-point baseline restart/cold boot; updater reachable |
| A2 | software floating-point baseline B active; native rollback to stock A | Only marker block written; stock restart/cold boot |
| B1 | Stock B active; install software floating-point baseline | 32 differing slot-A blocks plus marker; software floating-point baseline restart/cold boot; updater reachable |
| B2 | software floating-point baseline A active; native rollback to stock B | Only marker block written; stock restart/cold boot |
| C1 | Stock A; corrupted candidate | “Illegal Data.” before any flash write; stock remains |
| R1/R2 | Edit only marker in disposable A1/B1 result | Cold boot stock; images byte-for-byte identical to A2/B2 respectively |

The native updater compares/skips identical blocks. It writes the selection marker even when every stock target data block already matches. The old active slot stayed byte-identical; bootloader blocks were skipped. Reads of loader code, ABI and hook bytes distinguished execution from version strings and stale RAM. Warm restarts retained some RAM residue, so cold restarts were decisive.

Selection uses the first 16 bytes at flash offset `0x7f0000`: matching `SX3765 V1.00-003` selects B, otherwise A. Marker-only equivalence is a QEMU result under these fixtures, not a physical recovery procedure. No known automatic fallback or independent boot-menu recovery was established in the inspected boot path.

## Limits and historical decision

QEMU flash is ideal: no wear, erase failure, real timing or power cut; DSP/FPGA links are stubs. The native tests used a tool-built FAT32 image. JTAG/SPI recovery was simulated by editing a flash image; no physical probe, flash read/write or recovery was exercised. The physical radio's marker/block contents were not captured in these results.

The post-emulator readiness decision was **NO-GO (narrowed)** because pre-UI failure still lacked an exercised external recovery path. Later owner-authorized installation, cold restart and operation succeeded on one radio. That success does not retroactively close the earlier recovery uncertainty. Physical rollback, external recovery and power-interruption behavior remain NOT TESTED.

Evidence: historical `work/fup-test/{prep,fup,run_case,marker_only,analyze}.py`, case logs A1/A2/B1/B2/C1/R1/R2 and static region comparisons. The public table records their results without distributing vendor flash images. [Finding 006](../findings/006-native-updater-rollback.md).
