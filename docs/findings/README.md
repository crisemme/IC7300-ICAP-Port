# Technical findings

Finding numbers are stable; reproduction documents do not consume new numbers. Defects, research observations and verification methods are labeled by type rather than all being called bugs.

| ID | Subject | Disposition |
| --- | --- | --- |
| [001](001-homebrew-catalog-index-truncation.md) | Catalog flags index truncation | Implemented correction, static proof, bounded QEMU coverage; [preserved reproduction](001-reproduction.md) |
| [002](002-pcm-producer-comparison.md) | Comparative PCM producer analysis | Research and bridge architecture |
| [003](003-instruction-cache-ordering.md) | Instruction/data cache ordering | Static finding; ordering correction included in v1.0 |
| [004](004-framebuffer-coherency.md) | Conditional framebuffer coherency | Conditional research; correction proposed |
| [005](005-sd-dma-loading.md) | SD DMA app-loading routing | Measured QEMU observation |
| [006](006-native-updater-rollback.md) | Native update and rollback | Independent validation of existing mechanism |
| [007](007-task-teardown-sd-rpc.md) | Outstanding SD request lifetime | Implemented runtime correction |
| [008](008-firmware-preflight.md) | Binary provenance/preflight | Verification method |

Use [evidence classes](../validation/README.md) with the scope stated in each finding. A public finding does not assert absolute historical priority beyond the inspected record.
