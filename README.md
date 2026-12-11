# IC-7300 ICAP Port

Bringing the IC-705 native application ecosystem
to the Icom IC-7300 amateur radio transceiver.

## Project overview

This independent project focuses on adapting the ICAP
application ecosystem developed for the Icom IC-705
to the IC-7300 platform.

The project includes:

- Cross-platform firmware analysis
- Native application runtime adaptation
- Audio and DSP service integration
- Digital mode decoding
- Native user interface integration
- Emulation and regression testing
- Technical findings and documentation

## Development status

**Experimental — Work in progress**

Target platform: Icom IC-7300, firmware 1.42.

Static analysis, emulation and physical hardware
validation are tracked separately.

No production-ready firmware is currently released.

## Upstream projects

This work builds upon two independent open-source projects:

- [jeskko/ic7300-homebrew](https://github.com/jeskko/ic7300-homebrew)
- [sq6emm/icom-custom-firmware](https://github.com/sq6emm/icom-custom-firmware)

Original contributions, copyright notices and applicable
licenses are acknowledged and retained.

## Technical findings

Technical findings are published with reproducible
evidence and explicit validation limitations.

| ID | Finding | Validation |
|---|---|---|
| 001 | [Latent Homebrew Catalog Index Truncation](docs/findings/001-homebrew-catalog-index-truncation.md) | Statically verified |

## Disclaimer

This is an independent amateur radio development project.
It is not affiliated with or endorsed by Icom Inc.

No proprietary Icom firmware images are distributed.

## License

Original project contributions are licensed under the
MIT License. Third-party components retain their
respective licenses.
