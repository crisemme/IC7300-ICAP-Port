# Historical development

December 10: CP0 independently verified firmware/container coordinates; CP1 checked semantic maps and ARM/Thumb interpretation; CP2 brought up the inherited emulator; CP3A audited the loader and catalog consumers; CP3B implemented the isolated catalog correction. The December 11 pre-implementation archive already contains early compatibility and SKIM work, so its name does not prove a clean pre-ICAP state.

FUJIKO CP4A demonstrates independent native Homebrew graphics. CP5A/5B explored compatibility and an application-source fork. That early SKIM prototype added compatibility includes, selectable channels, network availability/non-positive-return guards, direct pitch, configured-sign XOR live CW-R adaptation, app-side audio epoch resets and diagnostics. Five core decoder translation units remained upstream-identical. These source branches were superseded, not silently incorporated into MD4.

M1 moved toward upstream application source and a generic manifest builder, added ABI 5 windows and spectrum handling. M1 recorded live redraw and slow cooperative slices as limits. M2 corrected historical Thumb task pointers, discovered the full task table, extended/relocated it, and added background lifecycle, SD lifetime protection, ABI 6 metadata and native decoder policy. MD2–MD4 added live pitch and presentation refinements; MD4's only SKIM application-source patch is live pitch via `@MODECFG`.

A rejected low-index catalog allocation found only three all-zero candidates `0x2f/0x31/0x6f` for fifteen needed rows, with no evidence they were available. The project retained extended indices and corrected their flags consumer instead. Proposed cache changes were not applied to MD4. Early direct-DMA-into-app-memory concerns were superseded by sector-buffer tracing.

December 12 freeze preserves MD4; native updater experiments, cache/pre-UI reviews, owner installation and throughput characterization followed. Historical NO-GO decisions concerned unexercised recovery and remain valid records of the evidence then available. Post-freeze SKDIAG is a separate diagnostic. Active FPU optimization belongs to another validation effort and is excluded here.

Chronology is supported by checkpoint logs, retained patches and source comparisons; it does not claim absolute discovery priority or undocumented personal authorship. [Addressing audit](memory-and-addressing.md).
