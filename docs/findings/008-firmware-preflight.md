# Finding 008 — Firmware binary provenance and preflight

Classification: Verification method; HB-04/10/13.

## Scope

Revision-specific stock/candidate comparison and pre-UI review.

## Original behavior

Upstream tools already decode/repack containers and verify checksums.

## Project observation

Checksum acceptance alone does not establish that only intended firmware regions changed.

## Technical evidence

[Method](../tooling/firmware-verification.md) checks allowed windows, symbol-derived branches, ELF payload, RTX arrays/literals and preserved regions; frozen verifier passed recorded audit rerun.

## Implemented correction, if any

No independent firmware correction; added static controls and region comparison.

## Validation status

STATIC VERIFIED for exact software floating-point baseline controls; QEMU updater negative control is separate.

## Remaining limitations

Literal scans cannot exclude every runtime alias; static pass cannot prove recovery, cache, RF or hardware safety.

## Upstream attribution

Jeskko container/repack groundwork and Icom payload retained; project verification additions are separately credited.
