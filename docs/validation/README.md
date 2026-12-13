# Validation model

Evidence labels apply to a stated assertion and scope, not an entire component indiscriminately.

| Label | Meaning |
| --- | --- |
| STATIC VERIFIED | Source, artifact, disassembly or recorded static comparison supports the assertion |
| QEMU VERIFIED | The specified path/check was executed in the emulator |
| HARDWARE VERIFIED — OWNER REPORTED | Cristiano reports the specified result on his physical radio; not an independently witnessed exhaustive test |
| INFERRED | Reasoned interpretation beyond the directly established evidence |
| NOT TESTED | No adequate execution evidence for the stated case |

Older documents retain historical labels such as STATICALLY_VERIFIED and PASS; interpret their scope through this table and their original context. A successful boot is not per-feature validation.

- [v1.0 source and artifact identities](release-identity.md)
- [v1.0 verification and emulator regression](emulator-regression.md)
- [v1.0 native update and rollback](native-update-and-rollback.md)
- [Physical hardware VFP benchmarks by build](hardware-vfp-benchmark.md)
- [Historical software floating-point artifact identities](software-floating-point-baseline.md)
- [First physical milestone](001-first-physical-hardware-validation.md)

The v1.0 release record identifies the exact generated DAT and SKIM executable. The owner exercised the prepared combination on one radio. No physical update or recovery test was performed during release preparation.
