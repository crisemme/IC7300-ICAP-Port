# Architecture development and design choices

The project reverse-engineered the IC-7300 firmware without access to its original source. The platform evolved from cooperative native application experiments toward a reusable source builder, native application windows and supervised RTX background execution. Task table and pool relocation expanded the native scheduler from 11 to 12 slots; lifecycle protection keeps application memory alive while native SD requests retain pointers.

Early application-side experiments explored direct pitch/sign adaptation and audio epoch resets. Those changes are not implied by the later runtime's mode continuity. The initial software implementation retained only the live-pitch application patch, with lifecycle and UI policy implemented by the platform. This distinction matters when comparing source adaptations.

Catalog research found only three all-zero low-index candidates `0x2f/0x31/0x6f` for fifteen needed rows, without evidence they were available. The project retained extended indices and corrected their flags consumer instead. The initial build retained the inherited cache sequence. v1.0 implements the [ordering fix](../findings/003-instruction-cache-ordering.md). SD sector-buffer tracing bounds the direct-DMA hypothesis.

Physical testing subsequently demonstrated real CW decoding and then hardware-accelerated real-time eight-channel operation. See the [benchmark](../validation/hardware-vfp-benchmark.md), [initial artifact identities](../validation/software-floating-point-baseline.md) and [memory/addressing findings](memory-and-addressing.md).

## Milestones and release baseline

| Stage | Engineering evidence |
| --- | --- |
| Early analysis and M1 | Firmware mapping, cooperative apps and the borrowed native window. Static text and restoration worked in emulation, while live redraw attempts failed. See the [loader ABI history](../architecture/loader-abi.md). |
| M2 and MD2 | Supervised RTX task execution and native MODE/DECODE emulation. The later MD2 scope and pitch work used loader `6973010` and runtime `43dd851`. |
| MD3 | The loader recognized decoder apps selected from Homebrew Apps and launched them through native DECODE. The fix is recorded at loader `5c16ced`; the SKIM executable was unchanged from MD2. |
| MD4 | [Software-floating-point freeze](../validation/software-floating-point-baseline.md) and [first hardware milestone](../validation/001-first-physical-hardware-validation.md). The later comparative VFP tests have their [own artifact identities](../validation/hardware-vfp-benchmark.md). |
| IC7300-ICAP-Port v1.0 | [Release identity](../validation/release-identity.md). The final freeze sets VFP as the SKIM default, restores stock DECODE ownership, corrects the RTTY cycle and includes the instruction-cache ordering fix. |
| After v1.0 | [BL-016](../tooling/qemu-test-infrastructure.md) changes host-side QEMU flash persistence. The optional [suggested SKIM configuration](../user/OPERATION.md#suggested-skim-configuration) is a separate tuning file. |

Historical checkpoints and negative results retain their original labels, build identities and observations. New results belong with the artifacts that produced them.
