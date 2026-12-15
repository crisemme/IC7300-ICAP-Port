# IC7300-ICAP-Port

IC7300-ICAP-Port brings the ICAP application framework to the **European (EU) Icom IC-7300 with original Icom firmware 1.42**. It builds receive-side applications from source and runs them on the radio using native audio, SD card storage and display services. **SKIM, a multichannel CW decoder, is the first application validated on physical hardware.**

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

## Get v1.0

**Experimental firmware. An update failure can make the radio inoperative. Physical recovery remains unverified.** Read the [safety information](docs/user/README.md#01-safety-information) before installing.

- [Official v1.0 release](https://github.com/crisemme/IC7300-ICAP-Port/releases/tag/v1.0) · [Checksums](https://github.com/crisemme/IC7300-ICAP-Port/releases/download/v1.0/IC7300-ICAP-Port-v1.0-SHA256SUMS)
- [End-user ZIP](https://github.com/crisemme/IC7300-ICAP-Port/releases/download/v1.0/IC7300-ICAP-Port-v1.0.zip)
- [Installation guide](docs/user/INSTALLATION.md) · [Printable manual](IC7300-ICAP-Port-v1.0-User-Manual.pdf) · [Troubleshooting](docs/user/TROUBLESHOOTING.md)

The released end-user ZIP and printable manual predate this regional compatibility warning. Follow the warning above and the current [installation guide](docs/user/INSTALLATION.md).

The end-user generator uses Python and the original Icom 1.42 firmware file. Firmware generation was verified on Linux and on Windows with native PowerShell, without an ARM compiler.

<a id="suggested-skimcfg"></a>

[Download the suggested SKIM.CFG](docs/applications/skim/SKIM.CFG), tuned by Cristiano on his radio. See [how to use it](docs/user/OPERATION.md#suggested-skim-configuration).

## See it running

[Watch SKIM running on the IC-7300](https://youtube.com/shorts/dptj0tx54hg)

<img width="1024" height="576" alt="Icom IC-7300 showing SKIM decoded CW on the native display" src="https://github.com/user-attachments/assets/5630142a-f5cf-4e8b-99b4-b82ba6611e89" />

On the owner’s IC-7300, **v1.0 ran eight SKIM channels at 11% reported decoder load**, with longest blocks of 23–25 ms and zero observed audio loss during the test.

Earlier physical tests used the same eight-channel configuration to compare software floating point with ARM VFPv3-D16.

| Metric | Software floating point | Hardware VFP |
| --- | ---: | ---: |
| Typical decoder load | 115–140% | 11–13% |
| Longest block | 49–161 ms | 25–42 ms |
| Audio loss | Up to 14 events/min | Zero observed |

Reported decoder load fell roughly tenfold for this workload. [Build identities, measurement method and further results](docs/validation/hardware-vfp-benchmark.md)

<a id="developers-and-researchers--explore-and-build"></a>

## Choose your path

- **[Install and operate](docs/user/README.md)** — prepare the radio, start SKIM and adjust its settings.
- **[Build and port applications](docs/porting/README.md)** — start with HELLO using the [v1.0 developer source ZIP](https://github.com/crisemme/IC7300-ICAP-Port/releases/download/v1.0/IC7300-ICAP-Port-v1.0-source.zip), then port a source app.
- **[Research the firmware](docs/TECHNICAL_READING_GUIDE.md)** — explore [semantic matching](docs/tooling/firmware-semantic-matching.md), [runtime integration](docs/architecture/README.md), [emulator development](docs/tooling/qemu-test-infrastructure.md) and [hardware findings](docs/validation/README.md).

<a id="acknowledgements"></a>

## Credits and license

Cristiano Maranci (IZ0IEN) developed the IC-7300 port. Jarkko Vääräniemi (jeskko) provided Homebrew, its loader, SDK and emulation foundation. Dawid (SQ6EMM) provided ICAP and its native integration concepts. Pablo Torres (EA5JLJ) wrote SKIM. The port uses Icom’s existing firmware services. [MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md) · [Disclaimer](DISCLAIMER.md)
