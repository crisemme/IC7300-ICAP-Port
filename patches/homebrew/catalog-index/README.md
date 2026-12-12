> [!WARNING]
> **Experimental firmware — use entirely at your own risk.**
>
> I have personally tested the modified firmware on my own IC-7300, accepting the risk of permanently damaging or bricking my radio.
>
> Successful operation on my hardware does not guarantee safe operation on yours.
>
> If you decide to modify or flash your radio, you are entirely responsible for the consequences. No warranty, recovery guarantee or technical support is provided.
>
> **You are on your own.**
>
> — Cristiano Maranci, IZ0IEN


# Standalone catalog correction — source-only candidate

The original December 10 standalone catalog correction `catalog_fix.patch` is preserved unchanged. Base: jeskko Homebrew **`84fb65b457f00bddcf5fb3d044e9f29dad3be48b`**. SHA-256: `37de4a817a9ac94709fd8955a097211692a0a868e510ab43ed8d104815336a9a`.

Only `sdk/loader/build.py` and `sdk/loader/loader.c` change: **19 insertions**, adding the original-instruction check, symbol-derived BL and three-instruction halfword thunk. There are no ICAP, spectrum, ABI or RTX extensions. Original files' notices remain untouched. [Upstream MIT license](UPSTREAM_LICENSE.md) and [component exceptions](UPSTREAM_NOTICE.md) accompany this candidate; project additions are MIT under the repository license.

## End-to-end developer quickstart

**Documented procedure, not a newly validated build.** The commands below are derived from the exact pinned upstream documentation and scripts. They were reviewed against source, but no firmware build, QEMU run or hardware test was performed for this documentation update. The independently verified source-application results remain in the sections below. This workflow uses only the standalone Homebrew loader and its upstream examples; it requires neither ICAP nor SKIM.

The clone instructions assume this source candidate has been published in IC7300-ICAP-Port. At the time of this local preparation, publication has not been performed. If the cloned repository does not contain the patch, stop and obtain the owner-published candidate; do not substitute a downstream integration commit.

### 1. Host tools and dependencies

Use a Linux host and a writable working directory. Install the following through your distribution or toolchain provider before starting:

| Purpose | Required tools |
| --- | --- |
| Download, source application and inspection | Git; a POSIX shell; `sha256sum`, `printf`, `cp`, `mkdir`; `tar` and `mktemp` for the alternative isolated-tree procedure below; `rg` for its source search |
| Firmware candidate build | Python **3.10+** per the upstream top-level prerequisites; `arm-none-eabi-gcc`, `arm-none-eabi-objcopy`, `arm-none-eabi-nm`, and the toolchain's ARM `libgcc` (the builder links with `-lgcc`) |
| Static disassembly | `arm-none-eabi-objdump` from ARM binutils |
| Optional QEMU validation below | Bash, Git/network access, a host C compiler and usual QEMU build tools, including Ninja; host development dependencies for QEMU's selected features, including GTK for the default GUI; Python `venv`/pip and Pillow; `sfdisk`, `mkfs.vfat`, `mmd` and `mcopy` for SD image preparation |

The loader and container packer use Python's standard library: no Python package installation is required to generate the DAT. The upstream project also lists Unicorn, NumPy and SciPy for other emulator/tooling paths; they are not imported by this loader build. Pillow is needed by the QEMU screenshot helpers imported by the picker test and GUI launcher. `sfdisk` and `mkfs.vfat` are invoked directly by the pinned SD image builder; `mmd`/`mcopy` come from mtools.

Upstream does not provide a complete distribution-specific QEMU package-install command. Its setup script invokes QEMU's configure step and Ninja; satisfy any reported host dependency before continuing, and ensure the GUI frontend is available if using `run_gui.py` below. No system QEMU installation is required: the script builds its pinned QEMU checkout.

Sources: pinned [top-level prerequisites](https://github.com/jeskko/ic7300-homebrew/blob/84fb65b457f00bddcf5fb3d044e9f29dad3be48b/README.md#prerequisites), [loader builder](https://github.com/jeskko/ic7300-homebrew/blob/84fb65b457f00bddcf5fb3d044e9f29dad3be48b/sdk/loader/build.py), [container tools](https://github.com/jeskko/ic7300-homebrew/blob/84fb65b457f00bddcf5fb3d044e9f29dad3be48b/tools/README.md), [QEMU setup](https://github.com/jeskko/ic7300-homebrew/blob/84fb65b457f00bddcf5fb3d044e9f29dad3be48b/qemu-machine/setup.sh), and [SD image builder](https://github.com/jeskko/ic7300-homebrew/blob/84fb65b457f00bddcf5fb3d044e9f29dad3be48b/qemu-machine/tools/build_sdcard.py).

### 2. Clone both repositories, pin upstream and verify the patch

Run these blocks in the same shell, starting in a directory without either destination checkout. `set -eu` stops the sequence on a failed check or an unset variable. The patch digest identifies the expected patch bytes; it does not authenticate a publisher independently of this document.

```sh
set -eu

git clone https://github.com/crisemme/IC7300-ICAP-Port.git
git clone https://github.com/jeskko/ic7300-homebrew.git

UPSTREAM="$(pwd)/ic7300-homebrew"
PATCH="$(pwd)/IC7300-ICAP-Port/patches/homebrew/catalog-index/catalog_fix.patch"

git -C "$UPSTREAM" checkout --detach 84fb65b457f00bddcf5fb3d044e9f29dad3be48b
test "$(git -C "$UPSTREAM" rev-parse HEAD)" = 84fb65b457f00bddcf5fb3d044e9f29dad3be48b
printf '%s  %s\n' \
  '37de4a817a9ac94709fd8955a097211692a0a868e510ab43ed8d104815336a9a' \
  "$PATCH" | sha256sum --check -

git -C "$UPSTREAM" apply --check "$PATCH"
git -C "$UPSTREAM" apply "$PATCH"
git -C "$UPSTREAM" diff --check
git -C "$UPSTREAM" diff --stat
git -C "$UPSTREAM" diff -- sdk/loader/build.py sdk/loader/loader.c
```

Expected source delta: only `sdk/loader/build.py` (+7 lines) and `sdk/loader/loader.c` (+12 lines), with no deletions. This applies the correction in your new disposable checkout. The alternative archive-based procedure below keeps a separately supplied upstream checkout untouched; do not apply the patch a second time to an already patched tree.

### 3. Supply the original Icom firmware 1.42

Obtain the original **IC-7300 1.42** DAT separately from Icom and extract it if supplied in an archive. Neither clone supplies that proprietary file. Replace the example absolute input path below with your own original file; the build reads it and writes a separate candidate.

```sh
ORIGINAL_FIRMWARE=/absolute/path/to/7300_142.dat
mkdir -p "$UPSTREAM/firmware"
cp "$ORIGINAL_FIRMWARE" "$UPSTREAM/firmware/7300_142.dat"
export ICOM_FW_DIR="$UPSTREAM/firmware"
printf '%s  %s\n' \
  '8cf5324a126f105cd2307c30b191b9dd8183f86b2c8bf229e61bf9a6a8c32f32' \
  "$ICOM_FW_DIR/7300_142.dat" | sha256sum --check -
```

Stop if the digest differs. This is the stock input digest used by the [existing static reproduction](../../../docs/findings/001-reproduction.md), not a digest of a modified candidate. The `firmware/` location and `ICOM_FW_DIR` convention come from the pinned [upstream firmware instructions](https://github.com/jeskko/ic7300-homebrew/blob/84fb65b457f00bddcf5fb3d044e9f29dad3be48b/README.md#firmware-you-supply).

### 4. Build the corrected standalone loader candidate

From the patched upstream root, the exact upstream default command is:

```sh
cd "$UPSTREAM"
python3 sdk/loader/build.py
```

With the environment above, this reads `$UPSTREAM/firmware/7300_142.dat` and writes **`$UPSTREAM/scratch/hb_loader_142.dat`**. The builder creates its output directory. It also writes `$UPSTREAM/sdk/loader/build/loader.elf` and `loader.bin`.

The script's equivalent explicit-input/output form is shown below as an **alternative**, not a second required build:

```sh
python3 sdk/loader/build.py "$ICOM_FW_DIR/7300_142.dat" scratch/hb_loader_142.dat
```

The builder invokes ARM GCC with Cortex-A9, ARM mode and soft-float settings, extracts the loader binary, resolves symbols with `nm`, checks expected stock instructions and catalog padding, inserts the original Homebrew loader/hooks plus this isolated correction, and repacks the DAT/checksum with upstream tools. The output is a **Homebrew firmware candidate**, not stock firmware with only a single byte changed. Its incremental source delta from pinned Homebrew remains the catalog correction alone.

Do not compare this candidate with the software floating-point baseline firmware digest or assume a fixed helper address, output digest or loader size across toolchain versions. No newly built artifact identity is asserted here. See the pinned [loader build instructions](https://github.com/jeskko/ic7300-homebrew/blob/84fb65b457f00bddcf5fb3d044e9f29dad3be48b/sdk/loader/README.md#build-and-test).

### 5. Inspect and verify your output

Record your artifact hash and inspect the linked ARM thunk:

```sh
sha256sum scratch/hb_loader_142.dat sdk/loader/build/loader.elf sdk/loader/build/loader.bin
arm-none-eabi-nm sdk/loader/build/loader.elf
arm-none-eabi-objdump -D -m arm sdk/loader/build/loader.elf
```

Locate `hb_catalog_flags_index` in the symbol/disassembly output and confirm its three instructions against the source-level verification below. Explicit ARM decoding matters for this naked assembly helper. The builder derives the patched BL target from that symbol; it is not the fixed historical address printed elsewhere in this document.

The upstream unpacker can inspect both containers without rebuilding them. Its module lives under `tools/`, so set its import path explicitly when invoking it from the repository root:

```sh
PYTHONPATH="$UPSTREAM/tools" python3 -m icom_fw.cli unpack \
  "$ICOM_FW_DIR/7300_142.dat" scratch/catalog-stock
PYTHONPATH="$UPSTREAM/tools" python3 -m icom_fw.cli unpack \
  scratch/hb_loader_142.dat scratch/catalog-corrected
```

Inspect the resulting `manifest.json` files and parser warnings; compare decompressed `body.bin` files and preserved components. For a detailed artifact review, decode the BL at CPU address `0x20041430` in the corrected body (body base `0x20005000`) and confirm it targets your ELF symbol, then check the thunk and intended change windows. The [static reproduction](../../../docs/findings/001-reproduction.md) documents stock-body address arithmetic and disassembly commands. The private catalog/baseline verification harness is not distributed with this patch; no public all-in-one corrected-artifact verifier is claimed.

Upstream also documents `python3 tools/verify_all.py` and `python3 tools/verify_pack.py`. Those are multi-release unpacker/packer checks requiring their full firmware/reference input collection; they are not standalone validation of your corrected DAT and are not prerequisites when only 1.42 is available. Successful parsing, hashes and builder assertions do not prove complete patch isolation, runtime behavior or hardware suitability by themselves.

### 6. Validate in QEMU before considering hardware

**Recommend QEMU validation of the resulting candidate before any consideration of hardware installation.** The commands here adapt the pinned upstream loader's “Build and test” recipe to its standard four-example card. They are documented instructions, not tests performed for this update.

With the optional QEMU/SD dependencies above installed, remain in `$UPSTREAM`. Create the upstream-style Python environment and install Pillow for the helpers. Then build QEMU and prepare its EEPROM and app/card fixtures:

```sh
python3 -m venv emu/.venv
emu/.venv/bin/python3 -m pip install Pillow
qemu-machine/setup.sh
emu/.venv/bin/python3 qemu-machine/tools/build_riic_eeprom_image.py

D=scratch/homebrew
python3 sdk/tools/build_app.py --keep sdk/examples/hello-gui/build -o "$D/HELLO.BIN" sdk/examples/hello-gui/main.c
python3 sdk/tools/build_app.py --keep sdk/examples/about-box/build -o "$D/ABOUT.BIN" sdk/examples/about-box/main.c
python3 sdk/tools/build_app.py --keep sdk/examples/cube/build -o "$D/CUBE.BIN" sdk/examples/cube/main.c
python3 sdk/tools/build_app.py --keep sdk/examples/minesweeper/build -o "$D/MINES.BIN" sdk/examples/minesweeper/main.c
emu/.venv/bin/python3 qemu-machine/tools/build_flash.py scratch/hb_loader_142.dat "$D/flash.bin"
python3 qemu-machine/tools/build_sdcard.py -o "$D/sdcard.img" --size-mb 128
mmd -i "$D/sdcard.img@@1M" ::homebrew
mcopy -i "$D/sdcard.img@@1M" "$D/HELLO.BIN" "$D/ABOUT.BIN" "$D/CUBE.BIN" "$D/MINES.BIN" ::homebrew/

emu/.venv/bin/python3 sdk/loader/test_emu.py
```

The setup script clones QEMU tag `v11.1.1`, adds upstream Homebrew machine wiring and builds `qemu-machine/qemu-src/build/qemu-system-arm`. The test defaults to `scratch/homebrew/flash.bin`, `scratch/homebrew/sdcard.img` and screenshots under `scratch/homebrew/shots`. It exits nonzero on its first failed assertion. Review its output and investigate failures; do not assume the documented upstream results will reproduce on every host.

For a subsequent interactive session, after the scripted test has exited:

```sh
emu/.venv/bin/python3 qemu-machine/tools/run_gui.py \
  --no-pwrk --icount off --flash "$D/flash.bin" --sd "$D/sdcard.img"
```

`--icount off` follows the pinned upstream recommendation for SD work. Exercise Homebrew Apps, example launches, exit and stock-screen restoration. The existing upstream picker test is useful general regression coverage; it does **not** close the dedicated fifteen-row flags, fourteen-app, sentinel and register-preservation matrix. QEMU cannot prove physical cache behavior or recovery. Hardware installation is outside this quickstart; the existing validation limits below and upstream recovery warning still apply.

## Apply to an isolated exact source tree

With a separately obtained upstream checkout containing the pinned object, set `UPSTREAM` to that checkout and `PATCH` to the absolute location of this candidate. This extracts a new disposable tree; it does not modify upstream.

```sh
CANDIDATE=$(mktemp -d)
git -C "$UPSTREAM" archive 84fb65b457f00bddcf5fb3d044e9f29dad3be48b | tar -x -C "$CANDIDATE"
git -C "$CANDIDATE" apply --check "$PATCH"
git -C "$CANDIDATE" apply "$PATCH"
```

Both `apply --check` and actual source application passed in this publication review, with no build. The two patched files also match the preserved pre-integration archive byte for byte.

## Source-level verification

```sh
git apply --stat "$PATCH"
git apply --numstat "$PATCH"
rg -n 'CATALOG_FLAGS|hb_catalog_flags_index' "$CANDIDATE/sdk/loader"
```

Expected numstat: 7 added lines in build.py and 12 in loader.c; no deletions. Inspect the complete diff and confirm the consumer site is `0x20041430`, expected stock instruction bytes `000180e0`, and target comes from `syms["hb_catalog_flags_index"]`. The thunk is exactly `ldrh r0,[r1,#2]`, `add r0,r0,r0,lsl #2`, `bx lr`. The caller already saved LR and r1 still identifies the original row. Existing arithmetic then scales by four, selects offset +9 and returns through its saved PC.

Do not hardcode the helper target: standalone catalog correction linked it at `0x20600868`; initial software floating-point baseline links identical thunk bytes at `0x20601cd8`. Build-time symbol resolution handles that movement. The candidate itself does not compile or distribute firmware; future artifact review should independently decode the resulting BL and verify allowed windows.

## Affected versions and limits

The claim is limited to IC-7300 **1.42** and the pinned Homebrew integration allocating `0x0881–0x088f`. Other firmware revisions are not established as affected or compatible. The patch restores the original 16-bit index only in the flags consumer, retaining unrelated catalog behavior.

The sentinel guard runs before the thunk. Future indices sharing its low byte may still be rejected. This is a targeted correction, not a general 16-bit index redesign.

STATIC VERIFIED: source applicability, arithmetic, expected instruction and exact inclusion in the initial software floating-point baseline. Historical QEMU coverage reaches boot, loaded branch/thunk and SD menu entry. The three detailed standalone runs did not complete their flag assertions. Full fifteen-row flags, fourteen-app picker, stock/sentinel and register-preservation runtime coverage remain NOT TESTED as a complete suite. Integrated software floating-point baseline usage and physical boot do not prove each catalog lookup. No new firmware build or hardware test was performed here.

[Finding 001](../../../docs/findings/001-homebrew-catalog-index-truncation.md), [static reproduction](../../../docs/findings/001-reproduction.md), [chronology and exact inclusion](../../../docs/homebrew/catalog-correction.md).
