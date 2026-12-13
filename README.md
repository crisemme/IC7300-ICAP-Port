# Native applications and hardware-accelerated signal processing on the Icom IC-7300.

**IC7300-ICAP-Port** is an independent firmware reverse-engineering and software engineering project by **Cristiano Maranci (IZ0IEN)**. It extends **Icom IC-7300 firmware 1.42 without access to the original firmware source code**, enabling native applications and reusable services on the radio itself.
<img width="1024" height="576" alt="WhatsApp Image 2026-12-12 at 21 16 50" src="https://github.com/user-attachments/assets/5630142a-f5cf-4e8b-99b4-b82ba6611e89" />

*Hardware-accelerated SKIM CW decoding running natively on my physical Icom IC-7300.*

## Video demonstration

[Watch IC7300-ICAP-Port running on real hardware (YouTube)](https://youtube.com/shorts/dptj0tx54hg)

## Choose your path

IC7300-ICAP-Port v1.0 is the single official project release. The GitHub release page and ZIP download links will become active at publication.

### Radio amateurs — Install and operate

Install the experimental firmware and run the SKIM CW decoder on your IC-7300. Firmware generation has been verified on Windows with native PowerShell and on Linux. You do not need an ARM compiler or a development environment.

**Experimental firmware. You are on your own.** Read the [safety information](docs/user/README.md#01-safety-information) before installing.

- [Official v1.0 release](https://github.com/crisemme/IC7300-ICAP-Port/releases/tag/v1.0) · [End-user ZIP](https://github.com/crisemme/IC7300-ICAP-Port/releases/download/v1.0/IC7300-ICAP-Port-v1.0.zip)
- [Installation and Operating Instructions (PDF)](IC7300-ICAP-Port-v1.0-User-Manual.pdf) · [Online installation](docs/user/INSTALLATION.md) · [Operating instructions](docs/user/OPERATION.md) · [Troubleshooting](docs/user/TROUBLESHOOTING.md#11-troubleshooting)

### Suggested SKIM.CFG

This is my personal SKIM configuration, fine-tuned on my IC-7300. It works very well for me and should save you some time and experimentation.

[Download SKIM.CFG](docs/applications/skim/SKIM.CFG). With the radio off, back up `homebrew/SKIM/SKIM.CFG` on the SD card, then replace it with the downloaded file using the same name.

Feel free to tweak it to your liking. 73!

### Developers and researchers — Explore and build

Follow the work from firmware research and memory mapping through native application integration, hardware acceleration and validation. [Technical reading guide](docs/TECHNICAL_READING_GUIDE.md) · [Developer source ZIP](https://github.com/crisemme/IC7300-ICAP-Port/releases/download/v1.0/IC7300-ICAP-Port-v1.0-source.zip)

## Hardware acceleration — from software overload to real-time multichannel decoding

**ARM VFPv3-D16 hardware floating-point acceleration** makes real-time multichannel signal processing practical on physical hardware. SKIM is the first successful demonstration of this application platform; further applications and firmware research are its continuing objective.

Comparative tests on a physical IC-7300 used the same default eight-channel SKIM configuration:

| Metric | Software floating-point | Hardware VFP acceleration |
|---|---:|---:|
| Simultaneous CW channels | 8 | 8 |
| Typical processing load | 115–140% | 11–13% |
| Observed processing load range | 79–144% | 11–13% |
| Longest processing block | 49–161 ms | 25–42 ms |
| Audio loss | Up to 14 events/min | Zero observed |

This is an **approximately 10-fold reduction in reported processing load**, or **approximately 90% less processing demand** for this workload. Hardware acceleration enabled successful **real-time eight-channel CW decoding**, including real over-the-air contest signals, with **no observed audio loss** and substantial remaining processing headroom.

A subsequent four-channel campaign at **1600 Hz bandwidth** reported **5–6% load**, **7–17 ms** longest processing blocks and **zero observed audio loss during eight minutes of sustained operation across 80 m and 40 m**. The owner recorded **seven successful application starts within a 25-minute test session**, with successful live contest CW decoding. The session duration does not represent uninterrupted decoding.

These comparative and four-channel results use the earlier physical test builds. The owner separately reported 11% load and zero observed audio loss at eight channels on v1.0. Reported load compares decoder processing wall time with audio duration and includes scheduler preemption; it is **not a universal CPU performance benchmark**. VFP acceleration is a reusable platform capability for computationally intensive native applications. [Benchmark scope and evidence](docs/validation/hardware-vfp-benchmark.md).

## Native application architecture

- **Reusable ICAP compatibility runtime** maps application service contracts onto IC-7300 native firmware services.
- **Native RTX scheduler extension from 11 to 12 task slots** enables supervised background application execution alongside the stock radio tasks.
- **Native filesystem integration** includes application memory lifetime protection while outstanding I/O retains references to application storage.
- **Real-time audio adaptation and resampling** bridges the inherited 12 kHz acquisition path to ICAP's 8 kHz contract with a stateful polyphase FIR converter.
- **Native MODE, DECODE and spectrum integration** provides decoder launch policy, text/HOLD handling and spectrum ownership through existing radio facilities.
- **Manifest-driven building and packaging** compiles source applications with the compatibility runtime and emits native application binaries and launch metadata.
- **Hardware floating point** adds computational capacity for signal processing applications. [Architecture and implementation scope](docs/architecture/hardware-floating-point.md).

Read the [architecture](docs/architecture/README.md), [developer porting guide](docs/porting/README.md) and [documentation index](docs/README.md).

## Independent engineering and research

Cross-model firmware reverse engineering and automated semantic function matching use normalized instructions, strings, literals and call graphs to identify candidate native services. ABI, state and ownership still require verification. Independent firmware verification, diagnostic and regression tools cover binary change windows, task lifecycle, outstanding I/O, metadata, native UI and audio paths. [Tooling](docs/tooling/README.md).

Original Homebrew contributions include the implemented catalog flags correction, loader ABI extensions, scheduler relocation and lifecycle protection, alongside cache-ordering and memory/coherency research. The catalog correction restores 16-bit indices `0x0881–0x088f` where an 8-bit consumer displaces the flags address by **0xA000 (40,960 bytes)**. [Homebrew contributions](docs/homebrew/original-contributions.md), [standalone source patch](patches/homebrew/catalog-index/README.md).

The native FUJIKO graphics demonstration is another independent application contribution. [Applications](docs/applications/README.md).

## Foundations and developer availability

Jeskko supplied the Homebrew loader, SDK, RX acquisition, firmware tools and emulator foundation. SQ6EMM supplied ICAP, its SDK and native selector/DECODE integration concepts. EA5JLJ supplied SKIM and its CW decoder. Icom supplies the native scheduler, radio firmware and services. The project extends these foundations with IC-7300-specific engineering.

The developer archive contains the compatible loader/SDK, runtime, manifest builder, examples and SKIM port. It rebuilds the exact v1.0 firmware and SKIM application with the reference toolchain. The standalone Homebrew catalog correction remains independently available in this repository.

Experimental limits include absent ICAP networking and TX services and incomplete native tuning-bar parity. Physical recovery, exhaustive interlock and long-duration stability coverage remain incomplete. See [limitations](docs/applications/skim/limitations.md), [validation](docs/validation/README.md) and [roadmap](ROADMAP.md).

## Acknowledgements

Cristiano expresses his personal appreciation to **Jarkko Vääräniemi (jeskko)** for the outstanding IC-7300 Homebrew infrastructure, reverse-engineering research, SDK and emulation environment; to **Dawid (SQ6EMM)** for the innovative ICAP application ecosystem and his extensive work on Icom custom firmware; and to **Pablo Torres (EA5JLJ)** for his excellent SKIM CW decoder and original IC-705 implementation.

Their exceptional engineering, willingness to share research and contributions to the amateur radio community made this project possible. IC7300-ICAP-Port intends to build on their achievements, contribute independent findings and improvements, and give back to that community. These thanks imply no endorsement, affiliation or direct collaboration.

## Attribution and licensing

Original project material is covered by the [MIT license](LICENSE). Upstream components retain their own licenses and notices, and proprietary Icom material is outside that grant. See [Third-Party Notices](THIRD_PARTY_NOTICES.md), [contribution policy](CONTRIBUTING.md) and [disclaimer](DISCLAIMER.md). No absolute historical discovery priority is claimed beyond the inspected record.
