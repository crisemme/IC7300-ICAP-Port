# IC-7300 QEMU engineering environment

This source-only environment reproduces the engineering setup behind IC7300-ICAP-Port v1.0. It also retains earlier catalog and SD/DMA research controllers. The [source manifest](SOURCE_MANIFEST.tsv) identifies each payload, its revision or original snapshot digest, and its prepared SHA-256. See the [historical regression results](../../docs/validation/emulator-regression.md) and [instrumentation notes](../../docs/tooling/qemu-test-infrastructure.md).

| Path | Scope |
| --- | --- |
| [machine/](machine/) | 25 unmodified Homebrew RZ/A1H model files and the frozen QEMU Kconfig/Meson patch |
| [regression/](regression/) | Frozen compatibility scenarios, launcher and related diagnostic entry points |
| [controllers/catalog/](controllers/catalog/) | Checkpoint 3A transport probes and Checkpoint 3B catalog research |
| [controllers/updater/](controllers/updater/) | v1.0 native update, rollback and related evidence extraction |
| [controllers/sd-dma/](controllers/sd-dma/) | Historical SD/DMA and loader-yield observation using the earlier software-floating-point baseline |

The model source is Jarkko Vääräniemi's MIT-licensed Homebrew work. See the [Homebrew license](machine/LICENSE.homebrew) and [notice](machine/NOTICE.homebrew). The build wiring and combined QEMU are subject to QEMU's [GPL terms](machine/COPYING.qemu) and its upstream per-file notices. Original project scripts and new packaging use the [project MIT license](LICENSE.tools). BL-016 changed flash persistence after v1.0 and is outside this environment.

## Prepare a local emulator

Use Linux with Git, a C toolchain, QEMU's configure dependencies (including GLib and Pixman development headers), Ninja, Python 3.13, optionally SDL2 development headers, GNU core utilities, Arm GNU binutils, GDB Multiarch, mtools, dosfstools and ImageMagick 7 (`magick`). The historical QEMU setup targeted ARM system emulation with SDL, using two build jobs. Assemble in disposable directories outside the project. Set `PROJECT` to the absolute path to this repository before running:

```sh
git clone --branch v11.1.1 https://github.com/qemu/qemu.git qemu-v1
test "$(git -C qemu-v1 rev-parse HEAD)" = c3d48b7d1e89604920e5b81b91140c2ad39a1943
bash "$PROJECT/tools/emulator/machine/prepare-qemu.sh" qemu-v1
mkdir qemu-v1/build
(cd qemu-v1/build && ../configure --target-list=arm-softmmu --enable-sdl && ninja -j2 qemu-system-arm)

git clone https://github.com/jeskko/ic7300-homebrew.git homebrew-v1
git -C homebrew-v1 checkout --detach 84fb65b457f00bddcf5fb3d044e9f29dad3be48b
export E3_QEMU="$PWD/qemu-v1/build/qemu-system-arm" E3_HOMEBREW="$PWD/homebrew-v1"
```

The pinned Homebrew checkout supplies the original QMP/front-panel and GDB helpers, DAT reader and flash, SD and EEPROM builders. If present, vendor-derived assets in the external checkout are outside E3. The frozen loader revision `4a20022f5285a6cdb3028c73889b9750653b1c15` used the same staged models and helper. The reproduced executable can differ with the host compiler and dependencies. SHA-256 of the historical executable was `9d1d5b789b47b061e1f5e6d4b520b4a65c28ddfe0d1ca6aa2e50b3e0ed574636`.

## Prepare local inputs and run the frozen harness

Supply your own original Icom IC-7300 1.42 DAT and the matching v1.0 artifacts. Use the [frozen build entry points](../../source/v1.0/SOURCE_TREE.md) and [release identities](../../docs/validation/release-identity.md). Keep all DATs, flash and EEPROM images, screenshots and RAM dumps outside this tree. Use an isolated, writable copy for `E3_BUILD` because scenarios save screenshots beside the build outputs. Full replay needs the matching loader ELF/BIN and historical application outputs in their original subdirectories (`hello`, `skim`, `tick`, `work`, `xdec`, `xfio`, `xkio`, `xmenu`, `xquad` and `diag/xfpu`). Build XFPU with the frozen Homebrew SDK and [published manifest](../diagnostics/xfpu/xfpu.json). Put the release-default SKIM.CFG and SKIMDICT.BIN in `E3_SKIM_DATA`. The suggested operator CFG has a different hash.

Set these variables to absolute paths. In a short path without spaces, create the scratch card and flash from existing local inputs:

```sh
# E3_BUILD, E3_SKIM_DATA, E3_STOCK_DAT and E3_STOCK_FLASH are local paths.
mkdir -p "$E3_BUILD/emu"
build_tools="$E3_HOMEBREW/qemu-machine/tools"
python3 -B "$build_tools/build_flash.py" "$E3_STOCK_DAT" "$E3_STOCK_FLASH"
python3 -B "$build_tools/build_flash.py" "$E3_BUILD/hb_loader_142_v5.dat" "$E3_BUILD/emu/flash.bin"
card="$E3_BUILD/emu/sdcard.img"
python3 -B "$build_tools/build_sdcard.py" -o "$card" --size-mb 128
mmd -i "${card}@@1M" ::homebrew ::homebrew/SKIM
for dir in hello skim tick work xdec xfio xkio xquad; do
    mcopy -i "${card}@@1M" "$E3_BUILD/$dir/"*.BIN ::homebrew/
done
mcopy -i "${card}@@1M" "$E3_SKIM_DATA/SKIM.CFG" "$E3_SKIM_DATA/SKIMDICT.BIN" ::homebrew/SKIM/
```

Point `E3_EEPROM` at a local authorized EEPROM image. The historical image SHA-256 was `92011dcb67dfeaa1d9ed5621f35bed61b92aaedb0293abeaaacda2a6b3530b0`. The pinned `build_riic_eeprom_image.py` can construct an emulator input, but its minimal fallback without local factory defaults has a different state. The factory-default dump is excluded by the Homebrew notice. The ABI 6 and native legacy cases also need local historical MD4 and ABI 5 builds. Set `E3_MD4_BUILD`, `E3_ABI5_BUILD` and `E3_ABI5_ELF` for those cases. These historical artifact sets and the exact EEPROM are not shipped here.

```sh
# Export the E3_* settings above before running.
bash "$PROJECT/tools/emulator/regression/run_regression.sh" ./new-v1-run
# Single scenario without the historical builds, from a separate empty directory:
python3 -B "$PROJECT/tools/emulator/regression/test_mode_cycle.py" \
    --out "$E3_BUILD" --loader-elf "$E3_BUILD/loader-build/loader.elf"
```

Run serially with loopback GDB ports 1234 and 1236 available. The runner writes `SUMMARY` and per-scenario logs. The scenarios synthesize CW WAVs and invalid application fixtures locally. Screenshots, logs, native-update state and firmware-derived data stay local. Historical diagnostic entry points such as `rtx_boot.py`, `probe_tick.py`, `measure_rtx_load.py` and `fpu_scope_control.py` are outside the replay runner. The last uses `E3_VFP_BUILD` for the original VFP development layout. See their source for inputs and arguments.

## Run historical controllers

- **Catalog.** The [catalog checkpoint](../../docs/findings/001-reproduction.md) and [isolated correction](../../patches/homebrew/catalog-index/README.md) document Fix 3B. Set `E3_CATALOG_WORKSPACE` to a disposable directory with `docs/checkpoint3b` and `emulator/checkpoint3b`. The preparer reads `firmware_original/7300_142.dat`, `firmware_decoded/142-checkpoint0-run1/body.bin` (see the [local extractor](../verification/E2B_README.md)), `emulator/checkpoint3b/hb_loader_142_catalog_fix.dat`, and the matching historical Homebrew checkout and loader build at `emulator/ic7300-homebrew`. Run `cp3b_prepare.py` to check the already-built DAT and create a FAT card with fourteen non-executable 16-byte dummy entries. Use `build_flash.py` on that local DAT to create `emulator/checkpoint3b/flash_catalog_fix.bin`, then run `cp3b_qemu.py` with `E3_QEMU` and `E3_EEPROM` set. Its GDB, MI and QMP scripts are invoked as helpers. The exact original Fix 3B build and symbols are needed for historical replay; the v1.0 loader is a different input.
- **Updater.** From an empty scratch directory, set `E3_STOCK_DAT`, `E3_BUILD`, `E3_MD4_BUILD`, `E3_EEPROM`, `E3_HOMEBREW` and `E3_QEMU`. Run `python3 -B "$PROJECT/tools/emulator/controllers/updater/run_case.py" CASE /absolute/starting-flash.bin /absolute/candidate.dat 7300_999.dat`. Use a saved emulator flash from the preceding case for chained rollback; the [case record](../../docs/validation/native-update-and-rollback.md) identifies the slot, input and expected changes. Run `prep_stock_slots.py` from the scratch directory to generate `init/stock142_slotA.bin` and `init/stock142_slotB.bin` from the supplied stock DAT. The helper is preserved from the earlier updater investigation and creates emulator input images only. `analyze.py` inspects `flash_after_update.bin` under the case directories; `marker_only.py` accepts a case name, saved flash and `erase` or `set` selector as described in its source. Use copies for all controls. The frozen full-flash persistence may write tens of gigabytes per case. The corrupt DAT rejection case uses a private disposable copy of the DAT with one byte flipped at offset `0x100000` and checksum unchanged, as described in the case record.
- **SD/DMA.** From a new working directory, run `python3 -B "$PROJECT/tools/emulator/controllers/sd-dma/sdprobe2.py"` with the historical `E3_MD4_BUILD` flash, card and loader ELF plus local EEPROM and the pinned helpers. It copies emulation inputs into `sdprobe/` and observes the earlier boot and application-loading path. See the [SD/DMA finding](../../docs/findings/005-sd-dma-loading.md).

The adaptations expose local paths, isolate scratch files and bind applicable GDB stubs to loopback. Original assertions and reference literals are retained. Historical results reflect the original tools and inputs. Syntax, source identity and packaging checks during E3 do not establish an emulator replay or physical radio validation.
