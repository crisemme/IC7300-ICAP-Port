# Finding 005 — SD DMA routing during application loading

Classification: Experimental observation; HB-07.

## Scope

Measured Homebrew SKIM launch and data loading in QEMU.

## Original behavior

Icom SD routines use sector buffers and L1 line maintenance; Homebrew requests chunked reads.

## Project observation

All 2,827 traced DMA setups were 512-byte reads into firmware sector buffer `0x20426a00`; application bytes reached app RAM by CPU copy. Boot scan used `0x20423800/0x20423600`.

## Technical evidence

Breakpoints in the historical `sdprobe2.py` traced setup/completion at `0x200cdb34/0x200cdb14`. Inspected paths have L1 maintenance and no explicit outer operation.

## Implemented correction, if any

No DMA correction. This supersedes the earlier inference of direct DMA into app RAM.

## Validation status

QEMU VERIFIED measured destinations; STATIC VERIFIED inspected routines.

## Remaining limitations

Equivalent routing on hardware is INFERRED; this does not prove physical L2 coherency or every SD path. Separate from queued RPC lifetime.

## Upstream attribution

Icom SD implementation and jeskko loading predate project instrumentation.
