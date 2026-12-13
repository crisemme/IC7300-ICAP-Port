# Checkpoint 5B ABI 4 application checker

`checkpoint5b_verify.py` preserves an original application analysis tool from December 11, 2026. It inspects the historical soft-float SKIM build's ELF header, instruction mnemonics, stack and section bounds, object attributes and matching BIN header. Its ABI 4 and memory expectations predate MD4 and are specific to the earlier checkpoint. The v1.0 loader verifier lives in the [verification directory](../verification/README.md).

Use Python 3 and `arm-none-eabi-objdump`, `arm-none-eabi-nm` and `arm-none-eabi-readelf` from GNU Arm binutils. Supply a disposable copy of the historical application directory, including `SKIM.BIN` and `build/7300/` with the matching `skim.elf`, object files and compiler stack-usage reports. This tool writes `disassembly.txt`, `attributes.json`, `verification.json` and `readelf.txt` under that copy. The ELF, BIN and build artifacts remain local.

```sh
python3 -B tools/firmware-analysis/checkpoint5b_verify.py /path/to/disposable-app-copy
```

The original Checkpoint 5B command record records successful runs for the historical artifact. In E2 we checked syntax and the missing-argument and missing-input error paths. A positive replay against its original artifact was not performed. The source retains its original ABI checks. See the [research chronology](../../docs/research/historical-development.md) for the corresponding historical stage.
