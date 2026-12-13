# Finding 003 — Instruction/data cache maintenance ordering

Classification: Static ordering finding; HB-05.

## v1.0 resolution

Loader commit `826c9c8` introduced separate range clean and invalidate loops with an intervening DSB. The v1.0 loader at `4a20022f5285a6cdb3028c73889b9750653b1c15` retains that order, followed by branch predictor invalidation, DSB and ISB. The implementation is verified in the final source. Physical cache stress and a causal hardware failure remain unverified. Conditional outer-cache and framebuffer work is tracked in [Finding 004](004-framebuffer-coherency.md).

## Scope

Inherited loader `cache_sync`, present unchanged in software floating-point baseline.

## Original behavior

The per-line loop interleaves DCCMVAU and ICIMVAU, followed only at the end by predictor invalidation, DSB and ISB.

## Project observation

There is no intermediate ordering barrier completing all data cleans before instruction invalidation.

## Technical evidence

Pinned source and frozen ELF retain adjacent operations at `0x2060072c/0x20600730`.

## Implemented correction, if any

Proposed only: separate clean/invalidate loops with intermediate DSB; not applied to software floating-point baseline.

## Validation status

At the software-baseline checkpoint, source and ELF verified the inherited sequence. The proposed correction had yet to be implemented or tested.

## Remaining limitations

QEMU has no real cache contents. App-start failure causation and reload stress remain unproved. This runs at app launch, not before the native UI.

## Upstream attribution

Jeskko supplied the inherited routine. The project contributed the scoped analysis and v1.0 ordering change.
