# IC-7300 ICAP Port

**Bringing the IC-705 native application ecosystem to the Icom IC-7300 amateur radio transceiver.**

Developed by **Cristiano IZ0IEN**.

**Status:** Experimental — operational on physical hardware.  
**Target firmware:** IC-7300 1.42.  
**Reference platform:** IC-705 1.41E.

## Motivation

Two independent open-source projects have opened new possibilities for Icom amateur radio transceivers:

- [SQ6EMM's Icom Custom Firmware](https://github.com/sq6emm/icom-custom-firmware) provides the ICAP application ecosystem for the IC-705, including native applications and digital mode decoding.
- [Jeskko's IC-7300 Homebrew](https://github.com/jeskko/ic7300-homebrew) provides an application loader, SDK and emulation environment for the IC-7300.

This project aims to bridge these two ecosystems. Although the radios share architectural similarities, their firmware services, memory layouts, calling conventions and hardware capabilities cannot be assumed to be interchangeable.

## Project objective

The primary objective is to establish a reusable ICAP-compatible application infrastructure for the IC-7300, rather than independently adapting each application to the radio firmware.

The project focuses on:

- Porting the ICAP runtime and adapting its platform-specific services.
- Reusing native audio, DSP and user interface functionality wherever possible.
- Integrating applications into the radio's existing operating environment.
- Reducing the platform-specific development effort required for subsequent application ports.
- Preserving original radio functionality and evaluating operational safety.

The current approach prioritizes source-level application portability. General binary compatibility with existing IC-705 `.APP` files is not claimed.

## Why SKIM?

SKIM, originally developed by [Pablo Torres EA5JLJ](https://github.com/ea5jlj/skim-ic705) for the SQ6EMM ICAP ecosystem, is the first application selected to validate the porting architecture. It is a useful integration case because it brings together several platform services:

- Continuous PCM audio acquisition and digital signal processing.
- Native display and operating mode integration.
- CW pitch synchronization and spectrum visualization.
- Application lifecycle and resource management.

These requirements make SKIM a meaningful first test of the shared infrastructure. The objective is to reuse the resulting platform adaptations for future applications, rather than repeat the same integration work for each port.

SKIM is the first application of the project, not its final objective.

## Architecture

```text
 IC-705 ICAP ecosystem             IC-7300 Homebrew
       (SQ6EMM)                         (jeskko)
           |                                |
           +---------------+----------------+
                           |
                   IC7300-ICAP-Port
                           |
             Platform-specific adaptation
             Native services / ICAP runtime
                           |
                +----------+----------+
                |                     |
              SKIM              Future applications
```

This diagram represents the intended architecture, not a claim that every service or application is already supported.

## Engineering approach

Development combines cross-platform semantic firmware matching, identification of equivalent native services, reusable runtime components, emulation and regression testing.

Technical results are classified according to their evidence: static analysis, emulation, physical hardware validation, inference or outstanding verification. Successful emulation is not equivalent to hardware validation.

## Technical findings

Independent findings identified during development are documented with their evidence and limitations.

| ID | Finding | Validation |
|---|---|---|
| 001 | [Latent Homebrew Catalog Index Truncation](docs/findings/001-homebrew-catalog-index-truncation.md) | Statically verified |

Finding 001 concerns a pre-existing Homebrew integration defect identified before ICAP porting. It is independent of SKIM. See also the [static reproduction methodology](docs/findings/001-reproduction.md).

## Development status

### First physical hardware milestone — December 12, 2026

The MD4 experimental firmware, based on IC-7300 firmware 1.42,
has been successfully installed using the native Icom SD card
firmware updater.

It is currently installed and operational on the developer's
own physical IC-7300 transceiver.

| Function | Validation |
|---|---|
| Native SD firmware installation | Hardware verified |
| Boot and cold restart | Hardware verified |
| Native user interface | Hardware verified |
| RX operation | Hardware verified |
| TX operation | Hardware verified |
| Spectrum and waterfall | Hardware verified |
| Native filters and operating modes | Hardware verified |
| Homebrew application launch | Hardware verified |
| SKIM real-world CW decoding | Hardware verified |
| Single-channel SKIM audio stability | 18 minutes without logged overruns |
| Native firmware rollback | QEMU verified |
| Physical firmware rollback | Not tested |
| External recovery procedure | Not tested on hardware |
| General ICAP application compatibility | Not established |
| Long-term operational stability | Under evaluation |

The current implementation represents the first successful
physical hardware demonstration of this porting architecture.

Further development focuses on decoder performance, reusable
runtime capabilities and additional application portability.

Successful RX and TX operation does not constitute exhaustive
validation of every operating condition.

See the [physical hardware validation report](docs/validation/001-first-physical-hardware-validation.md).

No production-ready firmware is currently released.

## Acknowledgements and licensing

This work builds upon the contributions of Jarkko Vääräniemi (jeskko), Dawid SQ6EMM and Pablo Torres (EA5JLJ). Original upstream contributions, copyright notices and applicable licenses are retained.

Original project contributions are licensed under the [MIT License](LICENSE). Third-party components retain their respective licenses; see [Third-Party Notices](THIRD_PARTY_NOTICES.md).

## Disclaimer

This is an independent amateur radio development project, not affiliated with or endorsed by Icom Inc. No proprietary Icom firmware images are distributed through this repository.

See the [full disclaimer](DISCLAIMER.md).
