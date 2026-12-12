# Finding 004 — Conditional outer-cache framebuffer coherency

Classification: Conditional research; HB-06.

## Scope

SDK GR3 canvas publication to VDC5.

## Original behavior

Inherited `gfx.c:dcache_clean` cleans L1 to PoC and executes DSB, without explicit PL310 outer maintenance.

## Project observation

If dirty outer-cache lines remain relative to VDC5, L1-only maintenance could be insufficient. Actual on-chip-RAM routing is unresolved.

## Technical evidence

`gfx.c` is byte-identical across baseline and software floating-point baseline. None of nine frozen app ELFs links `hb_gfx*` or `dcache_clean`. [SD routing](005-sd-dma-loading.md) also bounds the hypothesis.

## Implemented correction, if any

Proposed conditional outer clean/sync only; not implemented.

## Validation status

STATIC VERIFIED source and linked-symbol absence; physical effect INFERRED, NOT TESTED.

## Remaining limitations

Do not declare a demonstrated hardware defect. Need actual bus/cache routing, PL310 AUX/revision and framebuffer stress. No software floating-point baseline app exposure through this linked path was found.

## Upstream attribution

Jeskko owns graphics/runtime; project contribution is conditional analysis.
