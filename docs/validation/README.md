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

- [Physical hardware VFP benchmark](hardware-vfp-benchmark.md): eight-channel comparison and subsequent four-channel campaign.
- [Initial software floating-point baseline](software-floating-point-baseline.md): authoritative identity and verification.
- [Emulator regression](emulator-regression.md): initial 120/121 and isolated RTX rerun.
- [Native update and rollback](native-update-and-rollback.md): both slots, negative control, historical NO-GO.
- [Validation 001: first physical milestone](001-first-physical-hardware-validation.md): owner-reported install, cold restart, RX, actual TX and real CW.

No new firmware builds, QEMU runs or physical tests were performed for this documentation phase. Read-only evidence inspection and isolated source patch application are separate publication checks.
