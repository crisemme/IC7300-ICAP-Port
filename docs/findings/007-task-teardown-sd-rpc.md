# Finding 007 — Task teardown with outstanding SD requests

Classification: Implemented robustness correction; IC-08.

## Scope

Forced application termination while stock SD RPC retains application storage.

## Original behavior

Killing the requesting task does not cancel queued stock work; later CPU/DMA writes can still target its stack/buffer.

## Project observation

Releasing task storage before completion risks writes into reused memory.

## Technical evidence

Runtime `6bfcda5`, `2de9e28`, `task.c:icc_rpc_begin/icc_rpc_end`, `files.c:wait_request`, XKIO and kill_io regression.

## Implemented correction, if any

Atomic ACTIVE/KILL gate prevents new posts and defers forced teardown until outstanding storage ownership ends. [Lifecycle design](../architecture/filesystem-io-lifecycle.md).

## Validation status

STATIC VERIFIED; QEMU VERIFIED 9/9 regression.

## Remaining limitations

Hung I/O intentionally retains memory; permanent cancellation and physical fault stress NOT TESTED.

## Upstream attribution

Icom owns stock RPC/SD scheduler; project supplies the reusable lifetime correction.
