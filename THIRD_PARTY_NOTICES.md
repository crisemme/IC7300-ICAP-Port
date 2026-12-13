# Third-party notices and acknowledgements

Original engineering contributions documented here are by Cristiano Maranci (IZ0IEN) and the project within the inspected record. Attribution does not assert absolute historical priority, upstream endorsement or direct collaboration. See the [personal acknowledgements](#acknowledgements).

| Foundation | Exact pinned reference | Applicable notice and contribution |
| --- | --- | --- |
| Jarkko Vääräniemi (jeskko), IC-7300 Homebrew | [84fb65b457f00bddcf5fb3d044e9f29dad3be48b](https://github.com/jeskko/ic7300-homebrew/tree/84fb65b457f00bddcf5fb3d044e9f29dad3be48b) | MIT, Copyright (c) 2026 Jarkko Vääräniemi, with NOTICE exceptions. Loader/SDK, RX/graphics, firmware tools, mapping and emulation groundwork |
| Dawid SQ6EMM, firmware reference | [1c954fca97da861c015561cf878a70a260610f60](https://github.com/sq6emm/icom-custom-firmware/tree/1c954fca97da861c015561cf878a70a260610f60) | MIT, Copyright (c) 2026 Dawid SQ6EMM; IC-705 1.41E v17 reference, native selector/DECODE and ICAP integration |
| Dawid SQ6EMM, separate ICAP SDK | [a955722109900952f11ebec508f15b1052498057](https://github.com/sq6emm/icap-sdk/tree/a955722109900952f11ebec508f15b1052498057) | MIT, Copyright (c) 2026 Dawid SQ6EMM; service architecture/header, packer and examples. Individual SDK apps can have different licenses |
| Pablo Torres EA5JLJ, SKIM | [e30b97bd76c8ac150d632b672700e6f430c4514f](https://github.com/ea5jlj/skim-ic705/tree/e30b97bd76c8ac150d632b672700e6f430c4514f) | MIT, Copyright (c) 2026 Pablo Torres, EA5JLJ. Decoder/DSP, callsign/language processing, dictionary, logging, PCM loop and PSKReporter logic |
| QEMU contributors | [c3d48b7d1e89604920e5b81b91140c2ad39a1943](https://github.com/qemu/qemu/tree/c3d48b7d1e89604920e5b81b91140c2ad39a1943), 11.1.1 baseline | QEMU licensing applies; Homebrew NOTICE specifies GPL-2.0-or-later for patches to QEMU and combined QEMU binaries |

## Included source candidate

The catalog candidate contains a narrow MIT-licensed delta to two Homebrew files. It retains existing source headers and supplies the full [upstream MIT text](patches/homebrew/catalog-index/UPSTREAM_LICENSE.md) and [NOTICE](patches/homebrew/catalog-index/UPSTREAM_NOTICE.md). The root [MIT license](LICENSE) covers original project material only. The published v1.0 developer archive carries the applicable Homebrew, ICAP SDK, SKIM and project notices.

## Emulator and v1.0 source distribution

Homebrew device models are original upstream MIT work; linked QEMU binaries fall under QEMU's GPL terms. The project claims instrumentation, scenarios and local setup changes, not ownership of the machine/device models. Any later binary distribution must include the corresponding license/source obligations. The present repository contains no QEMU binary.

The developer archive preserves SQ6EMM and EA5JLJ MIT notices, including those for header and inline material. Loader and application binaries link compiler helper routines from libgcc. See the [GCC Runtime Library Exception](https://raw.githubusercontent.com/gcc-mirror/gcc/releases/gcc-14.2.0/COPYING.RUNTIME).

## Acknowledgements

Cristiano thanks Jarkko Vääräniemi for sharing the Homebrew infrastructure, reverse-engineering research, SDK and emulation environment, Dawid for the ICAP ecosystem and custom firmware research, and Pablo Torres for SKIM and its original IC-705 implementation. This project builds on that shared work and contributes its own IC-7300 findings and improvements. These acknowledgements imply no endorsement, affiliation or direct collaboration.

## Icom proprietary material

Icom owns native firmware, radio behavior, updater, RTX integration, PCM, FFT and UI functionality. Vendor firmware, extracted assets, EEPROM/flash images and rendered stock UI screenshots are not covered by the project's MIT license. Homebrew NOTICE expressly excludes that material from its MIT grant. No such assets are added in this phase.

“Icom” and model names are trademarks of their respective owner. This independent project is not affiliated with or endorsed by Icom. [Disclaimer](DISCLAIMER.md).
