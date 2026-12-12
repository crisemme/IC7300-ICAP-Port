# Finding 003 — Instruction/data cache maintenance ordering

Classification: Static ordering finding; HB-05.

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

STATIC VERIFIED sequence; corrected implementation and causal hardware failure are NOT TESTED.

## Remaining limitations

QEMU has no real cache contents. App-start failure causation and reload stress remain unproved. This runs at app launch, not before the native UI.

## Upstream attribution

Jeskko owns the inherited routine; project contribution is the scoped analysis/proposal, not a proven physical fix.
