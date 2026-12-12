# Original Homebrew contributions

Attribution: Cristiano Maranci (IZ0IEN) and the project for the evidenced deltas below; jeskko for Homebrew, SDK, original tools and emulator; Icom for native radio functionality. Early uncommitted material establishes project provenance without assigning undocumented personal authorship.

| Audit ID | Contribution and disposition | Public technical treatment |
| --- | --- | --- |
| HB-01 | Consequences of wrong-width catalog flags addressing; STATIC VERIFIED discovery | [Finding 001](../findings/001-homebrew-catalog-index-truncation.md) |
| HB-02 | Targeted correction implemented December 10, included exactly in software floating-point baseline; bounded QEMU coverage | [Catalog correction](catalog-correction.md) |
| HB-03 | Static reproducer, branch assertions, independent decoding and bounded GDB/QMP controllers | [Diagnostics](../tooling/diagnostics.md) |
| HB-04 | ABI, stack, memory and pre-UI audit; unresolved protocol risks retained | [Loader audit](loader-architecture.md) |
| HB-05 | Missing intermediate cache ordering barrier; correction proposed, absent from software floating-point baseline | [Finding 003](../findings/003-instruction-cache-ordering.md) |
| HB-06 | Conditional outer-cache framebuffer coherency research; physical effect unproved | [Finding 004](../findings/004-framebuffer-coherency.md) |
| HB-07 | Measured SD DMA routing during application loading; CPU copy into app RAM | [Finding 005](../findings/005-sd-dma-loading.md) |
| HB-08 | Exact software floating-point baseline native update from either starting slot and corrupt-input negative control | [Updater validation](../validation/native-update-and-rollback.md) |
| HB-09 | Bidirectional native rollback and byte-identical marker-only QEMU results | [Updater validation](../validation/native-update-and-rollback.md) |
| HB-10 | Allowed-change windows, ELF/branch/RTX checks and preserved-region comparison | [Firmware verification](../tooling/firmware-verification.md) |
| HB-11 | Local setup/GUI adjustments and new instrumented scenarios using upstream models | [QEMU infrastructure](../tooling/qemu-test-infrastructure.md) |
| HB-12 | FUJIKO synthetic native application, independent of ICAP | [FUJIKO](../applications/fujiko/README.md) |
| HB-13 | Independent baseline map checks, typed tables and GNU/Ghidra triangulation | [Memory and addressing](../research/memory-and-addressing.md) |

These are correction, research, application and validation contributions with different evidence levels. They are not all firmware fixes. No new QEMU machine, MMIO map, stock updater or A/B architecture is attributed to this project.
