# IC7300-ICAP-Port v1.0

## Installation and Operating Instructions

**Author** — Cristiano Maranci — IZ0IEN  
**Document** — IC7300-ICAP-Port-UM  
**Revision** — 1.0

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

[Download the A4 manual (PDF)](../../IC7300-ICAP-Port-v1.0-User-Manual.pdf)

The released end-user ZIP and PDF predate the regional compatibility warning above. Follow this warning and the current [installation procedures](INSTALLATION.md).

### Contents

- [01 Safety information](#01-safety-information)
- [02 Supported equipment](INSTALLATION.md#02-supported-equipment)
- [03 Required software and files](INSTALLATION.md#03-required-software-and-files)
- [04 Generate the firmware on Windows](INSTALLATION.md#04-generate-the-firmware-on-windows)
- [05 Generate the firmware on Linux](INSTALLATION.md#05-generate-the-firmware-on-linux)
- [06 Prepare the SD card](INSTALLATION.md#06-prepare-the-sd-card)
- [07 Install the firmware](INSTALLATION.md#07-install-the-firmware)
- [08 Start SKIM](OPERATION.md#08-start-skim)
- [09 Operate SKIM](OPERATION.md#09-operate-skim)
- [10 Application configuration](OPERATION.md#10-application-configuration)
- [11 Troubleshooting](TROUBLESHOOTING.md#11-troubleshooting)
- [12 Recovery limitations](TROUBLESHOOTING.md#12-recovery-limitations)
- [Appendix A — File checksums](TROUBLESHOOTING.md#appendix-a--file-checksums)

## 01 Safety information

**You are on your own.**

The modified firmware is experimental. Icom does not support or approve it. A firmware update failure can make the radio inoperative.

Successful tests on the author's radio do not guarantee safe operation on another radio. Physical rollback and external recovery remain unverified.

**CAUTION — Back up your files.** Formatting the SD card erases its files. A firmware update can reset radio settings and memories.

**NOTE — Keep the original file.** The firmware generator makes a separate output file. Keep the original file and your backups on the computer.

The editorial reference is [ASD-STE100 Simplified Technical English, Issue 9](https://www.asd-ste100.org/).
