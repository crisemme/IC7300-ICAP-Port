# E2A engineering tooling publication manifest

This inventory records the E2A source publication. See the [E2B manifest](E2B_PUBLICATION_MANIFEST.md) for subsequent additions and later publication links. The frozen [v1.0 implementation](../source/v1.0/SOURCE_TREE.md) remains the dependency baseline. E2 tools are companion sources and include one separately labeled historical checker. They are outside the firmware and release ZIP contents.

## Original code to include

| Source path | Origin and engineering provenance | License and attribution | E2 adaptation |
| --- | --- | --- | --- |
| [verification/verify_loader.py](verification/verify_loader.py) | Unversioned project verifier first used in pre-freeze loader work after Checkpoint 3B and extended through M2. The as-found copy with SHA-256 `bae2287a40b39ac1700ee8fab7d95162b64cd565105fff1fe24f153fdb9de197` and the copy used for v1.0 release staging differ only in parser discovery. E2 takes the staged source, SHA-256 `38c4bb73bbca227b55705a1d6cb74861cf26a63f05c9c1e313a56cf0b4d44b8f`. The freeze does not assign it a Git revision. | Original MIT header, Cristiano Maranci (IZ0IEN). Uses jeskko's existing [MIT parser and NOTICE](../source/v1.0/homebrew/NOTICE) via the bundled source. | Replace the staging path with the repository-relative parser path. Check logic and CLI unchanged. |
| [firmware-analysis/checkpoint5b_verify.py](firmware-analysis/checkpoint5b_verify.py) | Unversioned Checkpoint 5B workspace tool, SHA-256 `d0ddd5ee7486a80879111e3243aea54c3b25357ba2a4204aeeea0a3c1c591b6b`. Recorded on December 11, 2026 in the early ABI 4 SKIM feasibility work. Historical, before MD4. It was not used to validate v1.0. | Existing MIT SPDX declaration preserved. Original IZ0IEN project checkpoint work. | Accept an app directory argument, add usage for a missing argument and remove two unused local path variables. Historic assertions and report placement unchanged. |
| [diagnostics/skdiag/skdiag.c](diagnostics/skdiag/skdiag.c), [skdiag.json](diagnostics/skdiag/skdiag.json) | Compatibility worktree `diag/skdiag.{c,json}` at `a7c1b1044e7c115b2f935fa79dfe4ac8fec5b516`. Both files match their introduction at `f5c5caa92bb75871881db6fcffb985bda4c1bfcf` on December 12, 2026. After MD4, before the final freeze. Historical QEMU smoke evidence only. Not a v1.0 hardware test or a required release gate. | Original IZ0IEN MIT source; manifest is part of the MIT compatibility project. Uses [EA5JLJ's MIT SKIM decoder](../source/v1.0/skim/LICENSE) unchanged and [SQ6EMM's SDK](../source/v1.0/compat/upstream-sdk/LICENSE). | C source is byte-identical. Both manifest references to upstream SKIM now resolve to the bundled v1.0 SKIM paths. |
| [diagnostics/xfpu/xfpu.c](diagnostics/xfpu/xfpu.c), [xfpu.json](diagnostics/xfpu/xfpu.json) | Compatibility worktree `diag/xfpu.{c,json}` at `a7c1b1044e7c115b2f935fa79dfe4ac8fec5b516`. Both files match their introduction at `b1659be3fecfde0ae8e7dc9f33f28fae90c0467b` on December 12, 2026. Added after MD4. The v1.0 frozen QEMU suite used XFPU for the 11/11 context isolation result. | Original IZ0IEN MIT source; manifest is part of the MIT compatibility project. Uses the pinned SQ6EMM service header and downstream Homebrew runtime. | Both files are byte-identical. |

Use the [project MIT text](../LICENSE) with original MIT files and the [compatibility license](../source/v1.0/compat/LICENSE) for the diagnostic package. Existing source notices remain intact. Bundled dependencies retain their component grants. No new license was assigned to an original engineering tool.

## Proposed paths and payload identities

| File | SHA-256 of proposed bytes |
| --- | --- |
| `tools/verification/verify_loader.py` | `1b0cf2adab18fb287c5d993ef5f8f31e335212a260175fc3d30c17844b6558db` |
| `tools/firmware-analysis/checkpoint5b_verify.py` | `9d6bec32277fa2523325bb1a83f653e8861fa8186f2d35d38d3c1837c432f3ca` |
| `tools/diagnostics/skdiag/skdiag.c` | `906c44d6bde80fca4f9a56e6a48576091caa49fe515aea7a6cf1b2ce5f6ebf47` |
| `tools/diagnostics/skdiag/skdiag.json` | `d883e2dec908d7bbf4c50aced7b1811851c37591bcc143b08497292fd042f53f` |
| `tools/diagnostics/xfpu/xfpu.c` | `d721bdb13e9895069583455aebe2489194b3d9e299e8bf7ba7cc287ade78fd9b` |
| `tools/diagnostics/xfpu/xfpu.json` | `8dbd210c5606c8ef93803cd2e1e48e013d21afd0ed30080c458fcf68549b5cc8` |
| `tests/tooling/test_verify_loader.py` | `877f4222246fb618fd65029185e0066413d1b6f9d9b0955c827fafa88d278149` |

The verifier test is new for E2. It embeds three synthetic instruction inputs and uses Python's standard-library `unittest`. Other new files are `tools/.gitignore`, `tests/tooling/.gitignore`, `tools/README.md`, this manifest and the three linked operational guides in [verification](verification/README.md), [diagnostics](diagnostics/README.md) and [firmware analysis](firmware-analysis/README.md). The ignore files allow only reviewed paths. The original source SHA-256 for the adapted SKDIAG manifest is `538ae8d081c483222281065b2e7775a00f3cfa168b0330a3657a5919b7ac4d30`.

## Held for separate review

No owner license was inferred for the following loose scripts. Origins are workspace-relative. The loose groups have checkpoint identifiers in place of Git revisions.

| Candidate and origin | Evidence and dependencies | Decision needed |
| --- | --- | --- |
| Catalog static and dynamic controllers, `scripts/cp3a_*.py`, `scripts/cp3b_*.py` and checkpoint GDB command files | December 10 Checkpoints 3A/3B, before native release work. Python, GNU Arm tools, pinned Homebrew, QEMU, QMP and GDB/MI. The independent fix reached boot and SD menu. Three detailed runs did not complete all flag assertions. [Finding and static reproducer](../docs/findings/001-reproduction.md) | Confirm grants and provenance file by file. Review dumps/commands for vendor excerpts, and replace private SD and firmware fixtures with inputs made locally. The public static reproducer and patch remain available. |
| Native updater controllers, `work/fup-md5/{fup,analyze,marker_only,run_case}.py` and shell runners | Loose final-freeze updater scenarios. Recorded both-slot, cold-boot, rollback and corrupt-input behavior. Python, existing QEMU test helper, GDB/QMP and private EEPROM/flash/SD inputs. `work/fup-test/` is the earlier historical harness. [Updater record](../docs/validation/native-update-and-rollback.md) | Confirm grants and separate state-changing emulator controllers from read-only inspection. The emulation helper and fixture recipe are E3 dependencies. Keep later `work/fup-bl016/` and BL-016 separately identified. |
| Catalog, SD/DMA and launch probes, `work/sdprobe*.py`, `work/repro_hbl.py`, `work/repro2.py`, `work/dbg_work.py`, `work/dbg2.py`, `work/explore_multi.py` | Loose development probes with firmware- and fixture-specific assumptions. Some are later than the initial memory audit. The 2,827 sector DMA observations are scoped historical results. Python, QMP/GDB, exact local images and emulator. [Diagnostics history](../docs/tooling/diagnostics.md) | Confirm grants, trace source and validated build for each, and remove private inputs before any release. |
| Baseline and service analysis, `scripts/Cp1*.java`, `scripts/Cp5bInspect.java`, `scripts/checkpoint0_*`, `scripts/checkpoint1_*`, the remaining `scripts/checkpoint5*`, and `scripts/sq6emm/` and `work/sq6emm-inventory/` | Loose Checkpoints 0/1/5/6 and M2. Ghidra 12.2, Java, Python, GNU Arm binutils and user-supplied firmware. Some tools depend on cross-model exports and matcher results. [Research history](../docs/research/README.md) | Confirm grants and differentiate original maps, third-party inputs and proprietary excerpts. Use separately cleared synthetic fixtures. E4 published the [standalone matcher, exporters and corpus builder](https://github.com/crisemme/fwmatch). Generated firmware corpora stay local. |
| Staged end-user patcher negative-control script, `private/patcher-tests/check.py` | Loose v1.0 release-QA script. It writes disposable corrupted inputs, alters a loader test copy and invokes the end-user generator. It is separate from the independent verifier. | Confirm license and extract a fixture workflow that avoids shipping proprietary test data. |
| Full emulator regression and machine recipe | Frozen compatibility `tests/`, loader test helpers, QEMU wiring, machine devices and fixtures. Original evidence stays in the [regression record](../docs/validation/emulator-regression.md). | E3. Only the diagnostic application sources are included in E2. |

Excluded throughout are original or modified vendor firmware, generated executables and dictionary binaries, raw disassembly/vendor excerpts outside the verifier's individual interoperability check constants, decoded firmware, EEPROM/flash/SD images, private logs, credentials, build output and staging archives. Exact branch and instruction signatures in the verifier are the expected values checked by the existing program. No firmware excerpt dump is included. Historical records remain in their original location.

## Validation performed during E2

- `python3 -B tests/tooling/test_verify_loader.py -v` passed **3/3** synthetic tests for forward and backward A32 BL targets and non-BL rejection.
- `python3 -B tools/verification/verify_loader.py STOCK_DAT V1_DAT LOADER_ELF` returned **0 / OK** with the existing, hash-verified stock 1.42 DAT and frozen v1.0 DAT, ELF and BIN. It reported three handler pointers, 13 RTX literals and two configuration fields, 11 call sites, a 14,792-byte loader and 136 changed bytes in the original body span. Reusing the stock DAT as candidate returned **1** on the expected non-BL check. The four input hashes were identical before and after the runs.
- The [Checkpoint 5B checker](firmware-analysis/README.md) returned **1** with a usage message when no argument was supplied. It rejected an empty disposable directory with a nonzero exit and left the directory empty. Its complete original success remains historical evidence.
- Both diagnostic C syntax checks below returned 0 with Arm GCC 14.2.1. They did not exercise the inline assembly, linked binaries or app execution.
- Python 3.13.5 and GNU Arm binutils 2.44 were available. No firmware generation, flash writes, deployment, emulator run or hardware test was performed.

```sh
arm-none-eabi-gcc -fsyntax-only -mcpu=cortex-a9 -marm -mfloat-abi=soft -ffreestanding \
  -Isource/v1.0/compat/upstream-sdk -Isource/v1.0/compat/include -Isource/v1.0/skim/src \
  tools/diagnostics/skdiag/skdiag.c source/v1.0/skim/src/cwdec.c
arm-none-eabi-gcc -fsyntax-only -mcpu=cortex-a9 -marm -mfloat-abi=softfp -mfpu=vfpv3-d16 \
  -ffreestanding -Isource/v1.0/compat/upstream-sdk tools/diagnostics/xfpu/xfpu.c
```
