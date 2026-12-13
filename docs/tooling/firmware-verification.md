# Firmware binary provenance and preflight

Jeskko already supplied extraction, LZSS/container tools, repacking, regenerated checksums and release round trips. The project's additional method compares exact stock and candidate artifacts with a revision-specific **allowed-change-window** model.

1. Identify stock DAT/body with size and SHA-256. Separate container file offsets, flash placement and decompressed CPU addresses.
2. Compare preserved container components and decompressed body. Reject changes outside enumerated hook/table/padding/loader windows.
3. Check every original instruction before patching, decode generated A32 branches and compare their destinations with ELF symbols.
4. Check appended payload against loader binary, tail-call literals against stock targets, and loader extent below the app region.
5. For RTX, check relocated arrays' alignment, zero initialization, disjointness and bounds; all expected table/pool literals, 11→12 configuration and unchanged stack-pool/private state.
6. Compare native updater flash regions separately, including inactive/active slots and marker.

Frozen verifier `scripts/verify_loader.py` records passing software floating-point baseline checks in the audit. It checks ten active-TCB literals and three pool literals, two configuration changes and no residual old table/pool literals. There are 136 changed bytes in the original body span, plus padding/loader/container effects. Counts and allowlists cannot be reused blindly for another firmware.

For v1.0, release preparation used a staged copy of the verifier. On the [identified release artifacts](../validation/release-identity.md), it confirmed 11 call sites, the RTX relocation, three handler pointers, 136 changed bytes in the original body span and the appended 14,792-byte loader. The [standalone loader verifier](../../tools/verification/README.md) preserves those checks and uses the published Homebrew parser. The developer archive supplies the build inputs and reference hashes.

The [historical stock checker and v1.0 patcher QA source](../../tools/verification/E2B_README.md) use locally supplied inputs. The eight original patcher rejection cases remain historical evidence. E2B tested QA argument and scratch validation without invoking the generator.

The [historical Checkpoint 5B application checker](../../tools/firmware-analysis/README.md) covers a different, earlier ABI 4 application build.

The pre-UI audit independently inspected decompression, RAM use, ISR and RTX paths. Literal scans cannot prove absence of all aliases or future allocations. Passing static checks does not prove cache correctness, recovery or RF behavior. Corrupted input rejection is a distinct QEMU negative control. [Finding 008](../findings/008-firmware-preflight.md), [baseline identity](../validation/software-floating-point-baseline.md).
