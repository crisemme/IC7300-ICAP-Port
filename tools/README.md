# Engineering tooling

| Tool | Purpose |
| --- | --- |
| [Firmware verifier](verification/README.md) | Compare a locally supplied stock IC-7300 1.42 DAT with an existing v1.0 DAT and matching loader artifacts. |
| [SKDIAG and XFPU](diagnostics/README.md) | Inspect source for the throughput and floating-point diagnostic applications. |
| [Checkpoint 5B checker](firmware-analysis/README.md) | Inspect the ELF/BIN of the historical ABI 4 software-floating-point SKIM port. |
| [Synthetic verifier tests](../tests/tooling/test_verify_loader.py) | Exercise branch decoding without firmware inputs. |

The [E2 publication manifest](E2_PUBLICATION_MANIFEST.md) records origins, licensing, packaging changes, tests and deferred components. The [research tooling index](../docs/tooling/README.md) links to the original findings and evidence.
