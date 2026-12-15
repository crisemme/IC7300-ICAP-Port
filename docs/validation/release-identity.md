# IC7300-ICAP-Port v1.0 release identity

Validated compatibility is limited to the European (EU) IC-7300 running original Icom firmware 1.42. The release uses Homebrew ABI 6. The public Git tag `v1.0` points to `544a63cdfd57cb38f7c725c3417f38ec47c56486`. The engineering freeze is identified internally as MD5. The developer ZIP contains the selected implementation sources and portable build instructions.

| Source | Revision |
| --- | --- |
| Homebrew loader and SDK | `4a20022f5285a6cdb3028c73889b9750653b1c15` |
| Homebrew upstream | `84fb65b457f00bddcf5fb3d044e9f29dad3be48b` |
| ICAP compatibility runtime and builder | `a7c1b1044e7c115b2f935fa79dfe4ac8fec5b516` |
| SQ6EMM ICAP SDK | `a955722109900952f11ebec508f15b1052498057` |
| EA5JLJ SKIM | `e30b97bd76c8ac150d632b672700e6f430c4514f` plus the documented pitch adapter |

[Git tag](https://github.com/crisemme/IC7300-ICAP-Port/tree/v1.0) · [Browsable v1.0 source](../../source/v1.0/SOURCE_TREE.md) · [Developer source ZIP](https://github.com/crisemme/IC7300-ICAP-Port/releases/download/v1.0/IC7300-ICAP-Port-v1.0-source-EU-docs.zip) · [Published archive checksums](https://github.com/crisemme/IC7300-ICAP-Port/releases/download/v1.0/IC7300-ICAP-Port-v1.0-EU-docs-SHA256SUMS)

| Artifact | SHA-256 |
| --- | --- |
| Original Icom DAT | `8cf5324a126f105cd2307c30b191b9dd8183f86b2c8bf229e61bf9a6a8c32f32` |
| Generated v1.0 DAT | `5ea3e60a571fde4a8f0c7be3780411cd411b9433481011935f1ad1183ea10314` |
| Loader binary | `7453d5b2055ceb29e5b9409fcffb8d08ef698880aaea740baedc5f66b2d3dd7f` |
| v1.0 SKIM.BIN | `d958598591e08ae3363098795cf8fcbe19f403d2be0381e1fc7cd0d72f3ccb50` |
| Default SKIM.CFG | `e8ce553137afb340bcda046cbb594a3c71493b70cced77490130b4d0ded2765a` |
| SKIMDICT.BIN | `f8c4b72bcf0fd47a607b9e929c8b38049578cf24cbb3ac00618e40694478ccf7` |

The developer ZIP's `RELEASE_MANIFEST.json` records full artifact and package identities. Release preparation reproduced the DAT, loader and SKIM byte for byte with Python 3.13.5, Arm GNU GCC 14.2.1, binutils 2.44 and GNU patch. The standalone end-user generator uses the original DAT supplied by the user. The optional [suggested SKIM configuration](../user/OPERATION.md#suggested-skim-configuration) has a different identity from the release default.

See the [emulator results](emulator-regression.md), [owner-reported physical results](hardware-vfp-benchmark.md#release-build), [updater evidence](native-update-and-rollback.md) and [historical builds](../research/historical-development.md).
