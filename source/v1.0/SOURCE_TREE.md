# Browsable IC7300-ICAP-Port v1.0 sources

This tree contains the source implementation distributed in the official v1.0 developer ZIP. Its directory layout and included archive files are preserved byte for byte. The original v1.0 tag points to the publication commit. This source view and the ZIP describe the same frozen implementation. See the [release identity](../../docs/validation/release-identity.md) and [developer source ZIP](https://github.com/crisemme/IC7300-ICAP-Port/releases/download/v1.0/IC7300-ICAP-Port-v1.0-source.zip).

## Inventory and provenance

The published ZIP contains 105 regular files. This tree imports 104 and omits the generated SKIM dictionary binary. The [publication manifest](PUBLICATION_MANIFEST.tsv) accounts for every archive member with its size, SHA-256, disposition and origin. The [release manifest](RELEASE_MANIFEST.json) and [inner checksums](SHA256SUMS) are verbatim archive records. They describe the original archive, so their dictionary entry still refers to the binary delivered there.

| Tree path | Contents and origin | License and attribution |
| --- | --- | --- |
| [compat/](compat/) | ICAP runtime, FIR resampler, linker script, manifest builder, manifests and example fixtures. Frozen compatibility revision `a7c1b1044e7c115b2f935fa79dfe4ac8fec5b516`. Includes the SKIM pitch adapter and the decoder-only `@MODECFG` binding. | [Project MIT](compat/LICENSE), plus [Homebrew MIT](compat/LICENSE.homebrew) and [ICAP SDK notices](compat/LICENSE.icap). Cristiano Maranci (IZ0IEN), Jarkko Vääräniemi (jeskko) and Dawid (SQ6EMM). |
| [compat/upstream-sdk/](compat/upstream-sdk/) | Selected header and unchanged HELLO example from [SQ6EMM ICAP SDK at `a955722109900952f11ebec508f15b1052498057`](https://github.com/sq6emm/icap-sdk/tree/a955722109900952f11ebec508f15b1052498057). | [SDK MIT and notices](compat/upstream-sdk/LICENSE). HELLO explicitly refers to that MIT license. No separately licensed SDK apps are included. |
| [homebrew/](homebrew/) | Downstream loader, SDK headers/runtime, Homebrew app builder and Python container/LZSS tools. Frozen loader revision `4a20022f5285a6cdb3028c73889b9750653b1c15`, based on [jeskko Homebrew at `84fb65b457f00bddcf5fb3d044e9f29dad3be48b`](https://github.com/jeskko/ic7300-homebrew/tree/84fb65b457f00bddcf5fb3d044e9f29dad3be48b). | [Homebrew MIT](homebrew/LICENSE) and [NOTICE](homebrew/NOTICE) retain the original exceptions. The notice identifies material outside the MIT grant, including Icom firmware and extracted assets. |
| [skim/](skim/) | Selected decoder sources, host tools, dictionary inputs and default CFG from [EA5JLJ SKIM at `e30b97bd76c8ac150d632b672700e6f430c4514f`](https://github.com/ea5jlj/skim-ic705/tree/e30b97bd76c8ac150d632b672700e6f430c4514f). The compatibility builder applies the unchanged [pitch adapter](compat/apps/skim/skim-pitch-modecfg.patch) to a build copy. | [SKIM MIT](skim/LICENSE) and [upstream notices](skim/THIRD_PARTY_NOTICES.md) credit Pablo Torres (EA5JLJ). These upstream notices describe the original IC-705 build. The IC-7300 release uses the selected SDK files and its own builder. |
| [README.md](README.md), [RELEASE_MANIFEST.json](RELEASE_MANIFEST.json), [SHA256SUMS](SHA256SUMS), [libgcc.md](libgcc.md) | Original public release instructions, identity and checksum metadata, and compiler-runtime notice. | Project and component notices are retained. The Arm GCC toolchain supplies its own licensed `libgcc`, with applicable GCC Runtime Library Exception terms. |

The archive SHA-256 is `4b6db20ee0a4abcda7202d121e5f09340c0ad04ee062049422db14d9638cdc90`. All 103 manifest member entries and all 104 inner checksums were verified. The public manifest agrees with the shared fields of the staging manifest. Staging-only metadata stays internal.

Of the archive members, 97 match the pinned local Git objects, including the excluded dictionary. Four differ from their Git origins because the original release packaging made the following changes. The browsable copies keep those published bytes.

| Packaged file | Difference from frozen Git origin |
| --- | --- |
| `compat/build_icap_app.py` | Defaults to the bundled Homebrew SDK and resolves patch roots relative to the manifest. Uses release wording in the obsolete `credit` migration message. |
| `compat/apps/hello.json` | Uses a relative path to the bundled HELLO source. |
| `compat/apps/skim.json` | Uses relative source and patch-root paths and a release-facing note. |
| `compat/apps/skim/README.md` | Describes the pitch adapter for the release package. |

The four remaining archive members are the release instructions and metadata listed above. The only new files inside the tree are this guide, `PUBLICATION_MANIFEST.tsv`, an exact-path `.gitignore` allowlist, and `.gitattributes` to preserve bytes across Git line-ending settings.

## Build entry points and dependencies

Run the commands in the [original developer README](README.md) with `source/v1.0` as the working directory. The earlier release validation established the expected output hashes. This source publication preparation did not run a build.

| Entry point | Inputs and dependencies |
| --- | --- |
| [Compatibility builder](compat/build_icap_app.py) | Use [HELLO](compat/apps/hello.json) or [SKIM](compat/apps/skim.json) first. The builder uses the included compatibility runtime, Homebrew SDK and pinned ICAP header. SKIM invokes GNU patch against a build copy and uses app-only VFPv3-D16. |
| [Loader build](homebrew/sdk/loader/build.py) | Uses the bundled loader/SDK and Icom container tools. Obtain the exact stock 1.42 DAT from [Icom](https://www.icomjapan.com/support/firmware_driver/4102/) and verify its SHA-256 against the [release manifest](RELEASE_MANIFEST.json). Keep stock and generated DATs outside version control. |
| [Homebrew app builder](homebrew/sdk/tools/build_app.py) | Uses the included SDK runtime and headers for native Homebrew applications. |
| [SKIM host Makefile](skim/Makefile) and [dictionary generator](skim/tools/mkdict.py) | Use host Make and a C compiler for desktop tools. The dictionary generator uses Python and the included word lists. |

The reference uses Linux, Python 3.13.5, GNU patch, Arm GNU GCC 14.2.1 (Debian `15:14.2.rel1-1`), Arm binutils 2.44 (Debian `2.44-3+23+b1`), and the matching `thumb/v7-a/nofp/libgcc.a`. Put `arm-none-eabi-gcc`, `arm-none-eabi-nm`, `arm-none-eabi-objcopy` and `arm-none-eabi-objdump` on PATH. The listed builds need no additional upstream repository checkout. To compare upstream sources, clone the repositories linked in the origin table, then inspect the pinned revision with `git show <revision>:<path>`. For exact downstream bytes, use the public developer ZIP and verify it against the [published release checksums](https://github.com/crisemme/IC7300-ICAP-Port/releases/download/v1.0/IC7300-ICAP-Port-v1.0-SHA256SUMS).

### SKIM dictionary

Get `skim/app/SKIMDICT.BIN` from the developer ZIP, or regenerate it from the included inputs. From `source/v1.0`, use an output location outside the source tree.

```sh
python3 skim/tools/mkdict.py skim/tools/words_en.txt skim/tools/words_es.txt --bin /path/to/output/SKIMDICT.BIN
sha256sum /path/to/output/SKIMDICT.BIN
```

The expected SHA-256 is `f8c4b72bcf0fd47a607b9e929c8b38049578cf24cbb3ac00618e40694478ccf7`. The user ZIP already supplies the dictionary for installation. The app compilation does not need this binary.

## Exclusions

- **From the developer ZIP:** `skim/app/SKIMDICT.BIN`, a generated binary. The original word lists, generator and compiled-in dictionary source remain included.
- **From engineering and upstream repositories:** original/modified Icom firmware, decoded payloads, flash and EEPROM images, derived vendor assets, build output, full upstream checkouts, private archives and logs, credentials, the internal reconciliation report, and unrelated applications or emulator sources. The public ZIP is the import boundary.
- **Deferred work:** independent diagnostics, emulator recipes and harnesses, firmware matching tools, and post-freeze developments including BL-016. The public history still records the original milestones and evidence.

See the [contribution policy](../../CONTRIBUTING.md) and [third-party notices](../../THIRD_PARTY_NOTICES.md).
