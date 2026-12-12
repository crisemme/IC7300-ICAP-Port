# Architecture development and design choices

The platform evolved from cooperative native application experiments toward a reusable source builder, native application windows and supervised RTX background execution. Task table and pool relocation expanded the native scheduler from 11 to 12 slots; lifecycle protection keeps application memory alive while native SD requests retain pointers.

Early application-side experiments explored direct pitch/sign adaptation and audio epoch resets. Those changes are not implied by the later runtime's mode continuity. The initial software implementation retained only the live-pitch application patch, with lifecycle and UI policy implemented by the platform. This distinction matters when comparing source adaptations.

Catalog research found only three all-zero low-index candidates `0x2f/0x31/0x6f` for fifteen needed rows, without evidence they were available. The project retained extended indices and corrected their flags consumer instead. Cache-ordering changes remain separate proposals; SD sector-buffer tracing bounds direct-DMA hypotheses.

Physical testing subsequently demonstrated real CW decoding and then hardware-accelerated real-time eight-channel operation. See the [benchmark](../validation/hardware-vfp-benchmark.md), [initial artifact identities](../validation/software-floating-point-baseline.md) and [memory/addressing findings](memory-and-addressing.md).
