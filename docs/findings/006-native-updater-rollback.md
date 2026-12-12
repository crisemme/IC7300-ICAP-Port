# Finding 006 — Native updater and bidirectional rollback

Classification: Validation/research result; HB-08/09.

## Scope

Exact software floating-point baseline and stock 1.42, both initial slot states in QEMU.

## Original behavior

Icom updater compares inactive-slot blocks and controls a selection marker; jeskko already documented the slot mechanism.

## Project observation

Native rollback writes the marker even if stock target blocks already match; marker-only R1/R2 outputs equal native A2/B2 byte for byte. Corrupted input was rejected before writes.

## Technical evidence

[Case table and recovery boundaries](../validation/native-update-and-rollback.md) describes A1/A2/B1/B2/C1/R1/R2 and saved-flash comparisons.

## Implemented correction, if any

No updater/bootloader change. The contribution is controlled validation and instrumentation.

## Validation status

STATIC VERIFIED marker path, QEMU VERIFIED cases; installation and cold restart separately HARDWARE VERIFIED — OWNER REPORTED.

## Remaining limitations

Physical rollback/external recovery and power-failure scenarios NOT TESTED; ideal emulator flash and stub DSP/FPGA limit claims. Historical NO-GO remains contextual.

## Upstream attribution

Icom updater/A-B architecture; jeskko boot/update research; original project case design/results.
