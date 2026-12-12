# IC7300-ICAP-Port

Independent Homebrew engineering, reusable ICAP source porting and native application integration for the **Icom IC-7300 1.42**, by **Cristiano Maranci (IZ0IEN)**.

This project extends and audits jeskko's IC-7300 Homebrew infrastructure, maps SQ6EMM's ICAP contracts onto IC-7300 firmware services, and develops cross-model semantic matching and verification tools. **SKIM is the first successful worked application port**, within a platform designed for further source ports.

**Experimental physical milestone — December 12, 2026:** Cristiano reports successful native SD installation of the **first hardware-validated experimental baseline** (internal identifier `icap-beta1-md4`, abbreviated MD4 in historical records), boot, cold restart, native UI, RX, actual TX and real over-the-air SKIM CW decoding. A reduced single-channel configuration ran for 18 minutes without logged audio overruns. Eight-channel throughput is insufficient in this baseline. These are **HARDWARE VERIFIED — OWNER REPORTED** observations on one radio; individual feature coverage and recovery remain limited.

**[Developer Guide — Porting IC-705 ICAP applications to the IC-7300](docs/porting/README.md)** · [Documentation index](docs/README.md) · [Frozen baseline identity](docs/validation/md4-baseline.md) · [Roadmap](ROADMAP.md)

## Original Project Contributions

### Standalone Homebrew engineering

- **Implemented catalog flags correction**, independent of ICAP and SKIM: restore 16-bit indices `0x0881–0x088f` where an 8-bit consumer aliases them to `0x0081–0x008f`, displacing the flags address by **0xA000 (40,960 bytes)**. The targeted `hb_catalog_flags_index` thunk is present in frozen MD4. [Finding 001](docs/findings/001-homebrew-catalog-index-truncation.md), [source-only candidate](patches/homebrew/catalog-index/README.md).
- Loader ABI, stack, calling-convention, memory and pre-boot audits; static instruction/data cache ordering finding and conditional framebuffer coherency research. Cache corrections remain proposals. [Homebrew contributions](docs/homebrew/original-contributions.md).
- Native updater tests from both slots, bidirectional rollback, byte-identical marker-only experiments and corrupted-input rejection in QEMU; firmware allowed-change-window verification and original diagnostic controllers. [Update and rollback](docs/validation/native-update-and-rollback.md).
- Independent FUJIKO native demonstration application using the inherited SDK. [FUJIKO](docs/applications/fujiko/README.md).

### ICAP platform architecture

- Model-specific service adapter, stateful 12-to-8 kHz FIR audio bridge and manifest-based source builder.
- Homebrew ABI 5 native application windows, then ABI 6 validated decoder metadata, registry and launch context.
- **RTX task extension from 11 to 12 slots**, relocating task-control and pool structures and following relocated kernel literals; supervised background execution using Icom's existing scheduler.
- **SD RPC lifetime protection**: atomic termination gate prevents new posts and delays memory teardown while outstanding I/O owns application storage.
- Decoder-aware Homebrew and native MODE launch, RF compatibility/activation policy, native DECODE ownership, queued text, stock restoration and an independent spectrum cursor using native FFT/decimation.

Read the [platform architecture](docs/architecture/README.md), [RTX design](docs/architecture/rtx-task-management.md) and [filesystem lifecycle](docs/architecture/filesystem-io-lifecycle.md).

### Firmware analysis and engineering tools

Normalized Ghidra instruction, string, literal and call-graph exports drive exact and heuristic cross-model code/data matching. Separate training and hand-checked regression anchors, confidence reports and unresolved cases bound the claims: **a semantic match does not establish ABI equivalence**. Original firmware map verification, binary preflight and QEMU instrumentation complement the matcher. [Tooling](docs/tooling/README.md), [addressing history](docs/research/memory-and-addressing.md).

### Application integration

SKIM packaging preserves EA5JLJ's five core translation units. The SKIM application-source adaptation in this baseline is the **live CW pitch patch**; mode lifecycle, DECODE presentation and CW-centered spectrum come from the reusable platform. Both launch routes use the same decoder context. Historical sign adaptation and app-side audio epoch resets belong to the superseded prototype. [SKIM worked port](docs/applications/skim/README.md).

FUJIKO demonstrates independent Homebrew application work with a synthetic dashboard. Its name comes from Cristiano's **Debian 13 development machine**, where firmware research, reverse engineering, cross-platform development, emulation and validation took place. Debian 13 describes the development journey; it is not established as a mandatory host requirement.

### Experimental and physical validation

The project added regression fixtures for tasks, outstanding I/O, metadata, ABI, mode transitions, DECODE, spectrum, synthetic CW and pitch. Frozen MD4 initially passed **120/121** checks; the isolated RTX suite subsequently passed **38/38**. The first PCM-writer sampling failure remains recorded. QEMU timing is not a hardware performance benchmark. [Evidence classification and results](docs/validation/README.md).

## Architecture and inherited foundations

```mermaid
flowchart TD
  A[EA5JLJ: SKIM application and decoder source] --> B[IZ0IEN: manifest and source-port builder]
  C[SQ6EMM: ICAP SDK and service contracts] --> B
  B --> D[IZ0IEN: IC-7300 compatibility runtime]
  D --> E[jeskko: Homebrew loader and SDK foundation]
  F[IZ0IEN: catalog fix, ABI extensions, RTX relocation, decoder policy] --> E
  E --> G[Icom: native RTX, SD, PCM, UI, FFT and radio functions]
  H[IZ0IEN: analysis, verification and regression tools] -. verify .-> D
  H -. verify .-> E
```

Jeskko supplied the original loader, reserved app memory, RX acquisition, firmware tools and QEMU machine/device models. SQ6EMM supplied ICAP, the SDK and native selector/DECODE integration concepts. Icom supplied the radio firmware and native functionality. This project adapts and extends these foundations; it does not implement a new scheduler, PCM producer or CW decoder.

## Availability, limitations and release status

This repository supplies documentation and a reviewed standalone catalog **source patch candidate**. The ICAP runtime, builder, downstream loader and diagnostic sources are not yet distributed here; the porting guide is a preview of the evidenced engineering workflow. No production firmware, proprietary firmware image or general IC-705 `.APP` binary compatibility is offered.

The ICAP compatibility runtime in this baseline has no ICAP network or TX service implementation; native stock TX remains operational. RTC conversion is wrong on observed hardware, occasional `ICAP_E_IO` is unresolved, native tuning-bar parity is unresolved, and default multichannel SKIM performance is inadequate. Physical rollback, external recovery, exhaustive interlock testing and long-term stability are **NOT TESTED**. Active FPU optimization requires separate validation and is outside this baseline. [Limitations](docs/applications/skim/limitations.md), [outstanding research](docs/research/outstanding-investigations.md).

## Acknowledgements

Cristiano expresses his personal appreciation to **Jarkko Vääräniemi (jeskko)** for the outstanding IC-7300 Homebrew infrastructure, reverse-engineering research, SDK and emulation environment; to **Dawid (SQ6EMM)** for the innovative ICAP application ecosystem and his extensive work on Icom custom firmware; and to **Pablo Torres (EA5JLJ)** for his excellent SKIM CW decoder and original IC-705 implementation.

Their exceptional engineering, willingness to share research and contributions to the amateur radio community made this project possible. IC7300-ICAP-Port intends to build on their achievements, contribute independent findings and improvements, and give back to that community. These thanks imply no endorsement, affiliation or direct collaboration.

## Attribution and licensing

Original project material is covered by the [MIT license](LICENSE). Upstream components retain their own licenses and notices, and proprietary Icom material is outside that grant. See [Third-Party Notices](THIRD_PARTY_NOTICES.md), [contribution policy](CONTRIBUTING.md) and [disclaimer](DISCLAIMER.md). No absolute historical discovery priority is claimed beyond the inspected record.
