# Native update and bidirectional rollback

This project independently validates **Icom's existing updater and two-slot design**, following jeskko's prior boot/update research. It does not introduce a bootloader or automatic fallback.

The v1.0 DAT (SHA-256 `5ea3e60a571fde4a8f0c7be3780411cd411b9433481011935f1ad1183ea10314`) was exercised with the stock SD Card firmware updater in QEMU.

| Scenario | Observed QEMU result |
| --- | --- |
| Update from stock slot A or B | Opposite slot receives the candidate; cold boot starts the v1.0 loader |
| Roll back either direction to stock 1.42 | Stock cold-boots; updater remains available |
| Update from the earlier engineering build, then roll back | v1.0 and stock each cold-boot at their respective steps |
| Candidate with a corrupted byte | Updater reports “Illegal Data”; no flash writes |

In the tested cases the bootloader region and untargeted payload slot remained intact. The updater can skip identical blocks, and some rollback cases changed only the slot marker. This operation requires a functioning updater. See the [installation guide](../../INSTALL.md) for the UI and the [historical findings](../findings/006-native-updater-rollback.md) for the earlier marker tests.

The [native updater controllers](../../tools/emulator/controllers/updater/) and [local input instructions](../../tools/emulator/README.md#run-historical-controllers) preserve the QEMU procedure. The [standalone loader verifier](../../tools/verification/README.md) checks existing DAT bodies and loader files independently of these QEMU scenarios.

The owner successfully updated one physical radio to the candidate. A physical rollback, external recovery and interruption handling remain unverified. Emulator flash does not model actual wear, erase failure or timing.

## Historical comparison

The earlier software floating-point artifact produced the same updater pattern in QEMU. A1 programmed 37 slot-B blocks plus the marker, and B1 programmed 32 slot-A blocks plus the marker. A2 and B2 returned to stock by changing only the marker. In disposable copies of the resulting flash, the R1/R2 marker-only edits produced images byte-identical to native A2/B2. The historical negative control flipped one byte at DAT offset `0x100000` without repairing the checksum, and the updater rejected it before any write.

The first 16 bytes at flash offset `0x7f0000` select slot B when they match `SX3765 V1.00-003`, and select slot A otherwise. This accounts for the emulator results and records the marker identity for reproducibility. Follow the [standard updater path](../../INSTALL.md) when working with a bootable radio.
