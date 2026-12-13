# Independent loader verification

`verify_loader.py` is the read-only, symbol-aware check used during v1.0 release preparation. It targets the **IC-7300 stock 1.42 layout and the frozen downstream loader**. Older source comments refer to the loader's development history. The v1.0 implementation uses Homebrew ABI 6.

## Inputs and invocation

From the repository root, use Python 3.13.5 for the reference run and place `arm-none-eabi-nm` on PATH (GNU binutils 2.44 in the reference toolchain). The script uses the Homebrew container parser under [source/v1.0](../../source/v1.0/SOURCE_TREE.md), so a full upstream checkout is unnecessary. Supply existing local artifacts:

- Original Icom `7300_142.dat`, obtained separately from the vendor.
- Existing generated v1.0 DAT (`7300_999.dat` or the checkpoint copy's internal filename).
- The matching `loader.elf` and its sibling `loader.bin`. The end-user ZIP includes the loader binary. The ELF is a reference build intermediate.

Check the DATs and loader binary against the [v1.0 release identity](../../docs/validation/release-identity.md). The frozen release ELF used in the audit has SHA-256 `69eeb9e63be63404fa3a2ceeb7ddd41a38cce0da2a04f613274c9398d2d0bd0b`. Keep all firmware inputs and generated outputs outside Git.

```sh
python3 -B tools/verification/verify_loader.py \
  /path/to/7300_142.dat /path/to/7300_999.dat /path/to/loader.elf
python3 -B tests/tooling/test_verify_loader.py -v
```

Use ordinary Python execution so the A32 instruction assertion remains enabled. The script prints `OK` and returns 0 when its checks pass. Accumulated invariant violations produce `FAIL` lines and exit 1. Invalid inputs, missing artifacts, invalid branch opcodes or symbol/tool errors can stop with an exception and a nonzero exit. The verifier only reads the inputs and invokes `nm`.

## What the verification establishes

The tool decodes the main payload with the existing Homebrew parser, then performs its own comparison. It does not import the generator or call the repacker. It restricts changes to known stock-body windows, checks stock instruction signatures and branch targets against linked symbols, checks native handler pointers and RTX table relocation, and compares the appended loader byte-for-byte against the sibling binary. It also checks the loader boundary, padding, wrapper target literals and selected unchanged RTX state. Some checks are conditional on ELF symbols. Use the exact release ELF for the full v1.0 comparison.

The tool is a structural and byte-level check of the main payload. Verify whole-file identities separately. It does not authenticate the input, validate every container field or stock path, exercise native updater behavior, or establish cache, hardware, recovery or RF safety. The [firmware preflight record](../../docs/tooling/firmware-verification.md) explains the wider method. [QEMU updater results](../../docs/validation/native-update-and-rollback.md) and [physical observations](../../docs/validation/hardware-vfp-benchmark.md#release-build) are separate evidence.
