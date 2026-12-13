# Engineering tooling

| Tool | Purpose |
| --- | --- |
| [Firmware verifier](verification/README.md) | Compare a locally supplied stock IC-7300 1.42 DAT with an existing v1.0 DAT and matching loader artifacts. |
| [SKDIAG and XFPU](diagnostics/README.md) | Inspect source for the throughput and floating-point diagnostic applications. |
| [Checkpoint 5B checker](firmware-analysis/README.md) | Inspect the ELF/BIN of the historical ABI 4 software-floating-point SKIM port. |
| [Synthetic verifier tests](../tests/tooling/test_verify_loader.py) | Exercise branch decoding without firmware inputs. |
| [Historical stock and patcher QA tools](verification/E2B_README.md) | Verify local extraction evidence and inspect the v1.0 rejection cases. |
| [Checkpoint 3A static catalog audit](catalog/README.md) | Inspect catalog records with historical local inputs. |
| [Local firmware-analysis companions](firmware-analysis/E2B_README.md) and [historical Ghidra scripts](firmware-analysis/ghidra/README.md) | Compare selected ranges and inspect locally generated service and baseline evidence. |
| [QEMU engineering environment](emulator/README.md) | Build from pinned models and run the frozen harness or historical catalog, updater and SD/DMA controllers with local inputs. |
| [Standalone fwmatch v0.1.0](https://github.com/crisemme/fwmatch/releases/tag/v0.1.0) | Match prebuilt signatures or generate a local corpus with the optional Ghidra exporters and builder in the [fwmatch repository](https://github.com/crisemme/fwmatch). |
| [Synthetic E2B tests](../tests/tooling/test_e2b_synthetic.py) | Exercise comparison, table and preflight logic without vendor inputs. |

The [E2B publication manifest](E2B_PUBLICATION_MANIFEST.md) records the historical source snapshots and new validation. The [E2A publication manifest](E2_PUBLICATION_MANIFEST.md) records origins, licensing, packaging changes, tests and the original deferrals. The [research tooling index](../docs/tooling/README.md) links to the original findings and evidence.
