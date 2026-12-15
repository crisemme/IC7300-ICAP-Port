# IC7300-ICAP-Port v1.0

**Experimental firmware. You are on your own.**

IC7300-ICAP-Port adds native receive-side ICAP applications to the **European (EU) Icom IC-7300 with original Icom firmware 1.42**. SKIM decodes multiple CW signals with ARM VFPv3-D16. The project extends RTX from 11 to 12 task slots and integrates application audio, SD card access, MODE and DECODE with the radio.

> [!IMPORTANT]
> **Regional firmware compatibility**
>
> IC7300-ICAP-Port v1.0 has been developed and tested exclusively on the European (EU) version of the Icom IC-7300 running original Icom firmware 1.42.
>
> Japanese (JA) and other regional variants may use different firmware or hardware configurations and have not been validated.
>
> Passing SHA-256 verification confirms the identity and integrity of the firmware file, not compatibility with the physical radio's regional variant.
>
> Do not install this firmware on unvalidated regional variants.

## Documentation-revised v1.0 assets

Use these assets for installation and source builds. The `EU-docs` suffix identifies a documentation-only revision of v1.0, with unchanged firmware and executable components.

| File | Contents |
| --- | --- |
| `IC7300-ICAP-Port-v1.0-EU-docs.zip` | End-user package with the regional compatibility warning, offline generator, prebuilt SKIM, configuration, dictionary, updated manual, licenses and checksums. |
| `IC7300-ICAP-Port-v1.0-User-Manual-EU-docs.pdf` | Updated A4 installation and operating instructions; the bundled PDF has identical contents. |
| `IC7300-ICAP-Port-v1.0-source-EU-docs.zip` | Original v1.0 source components with the regional compatibility warning and refreshed documentation inventories. |
| `IC7300-ICAP-Port-v1.0-EU-docs-SHA256SUMS` | SHA-256 checksums for the documentation-revised ZIP archives and PDF. |

Use the installation and operating instructions before you update the radio. The offline generator requires Python 3.10 or later and the original Icom `7300_142.dat`. The generator produced the expected firmware checksum in tests on Debian 13 and on native Windows with PowerShell. No ARM compiler is required for installation. Get the original file from the [Icom firmware 1.42 download page](https://www.icomjapan.com/support/firmware_driver/4102/).

The author recorded 11% reported decoder load, 23–25 ms longest blocks and zero observed audio loss on 80 m with eight channels on v1.0. Earlier tests compared software floating point and VFP with the same channel configuration. Their reported decoder load figures describe that SKIM workload.

SKIM runs in CW or CW-R and uses the radio's native DECODE screen. Restart the radio after changing the SD card to read the application list again. This release has no ICAP network or TX services. Physical rollback, external recovery and behavior after a power interruption remain unverified. Icom does not support or approve the modified firmware.

## Original release assets (retained for reference)

| File | Contents |
| --- | --- |
| `IC7300-ICAP-Port-v1.0.zip` | End-user package with offline firmware generator, prebuilt SKIM, configuration, dictionary, manual, licenses and checksums. |
| `IC7300-ICAP-Port-v1.0-User-Manual.pdf` | A4 installation and operating instructions. The end-user ZIP contains the same PDF. |
| `IC7300-ICAP-Port-v1.0-source.zip` | Loader and Homebrew SDK sources, ICAP compatibility runtime, manifest builder, linker scripts, examples and SKIM port. |
| `IC7300-ICAP-Port-v1.0-SHA256SUMS` | SHA-256 checksums for both ZIP archives and the PDF. |

Thanks to **jeskko** for IC-7300 Homebrew and its SDK and firmware tools, **SQ6EMM** for ICAP and its service SDK, and **EA5JLJ** for the original SKIM CW decoder. IC-7300 integration by **Cristiano Maranci — IZ0IEN**.

## Documentation-only clarification

The v1.0 documentation now explicitly restricts validated compatibility to the European (EU) IC-7300 running original Icom firmware 1.42. Firmware binaries, generator scripts, patches, application code and expected firmware hashes are unchanged. The ZIP and PDF checksums have changed because documentation and release inventories were updated. Use `IC7300-ICAP-Port-v1.0-EU-docs-SHA256SUMS` for the revised assets. Original downloads and their checksum list remain available as historical artifacts; they omit the regional warning, which applies to all v1.0 installations.
