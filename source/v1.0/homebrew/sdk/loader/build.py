#!/usr/bin/env python3
"""Build the homebrew loader firmware: a stock 1.42 container with sdk/loader/loader.c appended
and wired in. Flash the result once (SET > SD Card > Firmware Update); after that, apps are just
.BIN files in \\homebrew\\ on the SD card (sdk/tools/build_app.py), picked from SD Card > Homebrew Apps.

Usage:
    python3 sdk/loader/build.py [container.dat] [output.dat]

Defaults to $ICOM_FW_DIR/7300_142.dat (default firmware/7300_142.dat) -> scratch/hb_loader_142.dat (repo-relative).

Patches, all checked against the expected stock bytes first:
  - main_idle_loop's `bl civ_tx_pump` (0x20052f64) -> `bl hb_idle_hook` (per-pass app tick)
  - main_idle_loop's `bl ui_input_poll_tick` (0x20052f24) -> `bl hb_input_hook` (input grab)
  - ssif0_rx_pump_dx_rec's `bl ssif_rx0L_ring_push36` (0x200606d8) -> `bl hb_audio_hook`
    (RX audio for the app, ABI v4; runs in the tick ISR)
  - DECODE audio spectrum (ABI v5): `bl 0x200130a0` at 0x2002120c, `bl 0x2005fd10` at 0x20020e34,
    `bl 0x2005fd60` at 0x20020e4c -> hb_spec_gate / hb_spec_count / hb_spec_read, which
    tail-call the stock functions unless an app has set api->spectrum_decoder
  - SD CARD menu (g_settings_category_registry[0x18]): 8 -> 9 items, list pointer -> a copy
    with a "Homebrew Apps" row appended, whose catalog record's action is hb_menu_action.
    The list, label and record live in a confirmed-unused padding gap inside the image, so
    only the action pointer reaches into appended RAM. The 14 catalog slots after that record
    are left zero for the app picker's rows, which loader.c fills in at runtime (see
    sdk/examples/homebrew-apps-menu/README.md for why, and notes/ui-menu.md).
"""

from __future__ import annotations

import os
import re
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SDK = HERE.parent
REPO = SDK.parent
FW_DIR = Path(os.environ.get("ICOM_FW_DIR", REPO / "firmware"))
sys.path.insert(0, str(REPO / "tools"))
from icom_fw.container import pack, parse  # noqa: E402

BODY_BASE = 0x20005000
LOADER_ADDR = 0x20600000

IDLE_CALL_SITE = 0x20052f64
IDLE_CALL_ORIG = bytes.fromhex("06f9feeb")          # bl civ_tx_pump (0x20011384)
INPUT_CALL_SITE = 0x20052f24
INPUT_CALL_ORIG = bytes.fromhex("5f73ffeb")         # bl ui_input_poll_tick (0x2002fca8)
AUDIO_CALL_SITE = 0x200606d8
AUDIO_CALL_ORIG = bytes.fromhex("12fdffeb")         # bl ssif_rx0L_ring_push36 (0x2005fb28)

# v5: the DECODE screen's audio-spectrum path (docs/CHECKPOINT6, CHECKPOINT_PCM_PRODUCER).
SPEC_GATE_SITE = 0x2002120c
SPEC_GATE_ORIG = bytes.fromhex("a3c7ffeb")         # bl 0x200130a0 (mode classifier)
SPEC_COUNT_SITE = 0x20020e34
SPEC_COUNT_ORIG = bytes.fromhex("b5fb00eb")        # bl 0x2005fd10 (count(reader))
SPEC_READ_SITE = 0x20020e4c
SPEC_READ_ORIG = bytes.fromhex("c3fb00eb")         # bl 0x2005fd60 (read(dst, reader))
# M2 B4: the two RTTY mark/space marker lines of the DECODE scope (x 38 and 66), drawn with
# 0x200ad26c = 705 0x201436f4 (fwmatch exact). SQ6EMM redirects the 705 calls (0x201750fc,
# 0x20175110) to 0x2037c400, which skips them while a decoder scope is active.
SPEC_MARK1_SITE = 0x2009fc64
SPEC_MARK1_ORIG = bytes.fromhex("803500eb")        # bl 0x200ad26c (mark line, x 38)
SPEC_MARK2_SITE = 0x2009fc78
SPEC_MARK2_ORIG = bytes.fromhex("7b3500eb")        # bl 0x200ad26c (space line, x 66)
# Scope window bounds (bins 325..429): immediates replaced by BLs to thunks (loader.c).
SPEC_BINLO_SITE = 0x20020cc4
SPEC_BINLO_ORIG = bytes.fromhex("455100e3")        # movw r5, #325
SPEC_BINHI_SITE = 0x20020d6c
SPEC_BINHI_ORIG = bytes.fromhex("ad0100e3")        # movw r0, #429

# Checkpoint 3B: retain the consumer's sentinel guard and replace only its
# catalog-index multiply with a thunk reading u16 val from the original row.
CATALOG_FLAGS_SITE = 0x20041430
CATALOG_FLAGS_ORIG = bytes.fromhex("000180e0")     # add r0, r0, r0, lsl #2

REGISTRY_SD_CARD = 0x20199500
REGISTRY_ORIG_COUNT = 8
REGISTRY_ORIG_LIST = 0x201990bc

CATALOG_BASE = 0x2018ed48
NEW_CATALOG_INDEX = 0x881                          # the Homebrew Apps row
APP_ROW_SLOTS = 14                                 # 0x882.., filled at runtime (loader.c MAX_APPS)
NEW_CATALOG_RECORD = CATALOG_BASE + NEW_CATALOG_INDEX * 20
NEW_LIST_ADDR = NEW_CATALOG_RECORD + 20 * (1 + APP_ROW_SLOTS)
NEW_LABEL_ADDR = NEW_LIST_ADDR + 36
GAP_END = 0x201998cc
FORMAT_FLAGS = 0x00010700
LABEL = b"Homebrew Apps\0"

# M2 A5: RTX task table 11 -> 12 slots (see loader.c, hb_rtx_*).
RTX_CFG_MAXTASKRUN = 0x2033602c                     # u16 os_maxtaskrun
RTX_CFG_TCB_SIZE = 0x2033604c                       # u32 mp_tcb_size
RTX_TASKS_STOCK, RTX_TASKS = 11, 12
RTX_TCB_BLOCK = 52
RTX_OLD_TABLE = 0x204201a4                          # os_active_TCB[11]
RTX_OLD_POOL = 0x20415c20                           # mp_tcb (box header + 11 TCBs)
RTX_TABLE_LITS = (0x20186c70, 0x201874a4, 0x20187568, 0x2018765c, 0x20187fc0,
                  0x201881cc, 0x20188344, 0x20188480, 0x20188980, 0x201889a0)
RTX_POOL_LITS = (0x20187fcc, 0x201881c8, 0x2018834c)


def rtx_pool_size(n: int) -> int:
    return 12 + n * RTX_TCB_BLOCK


# M2 MODE/DECODE: command-table handler pointers (table 0x2018d9e0, entries {id, handler}).
CMD_HOOKS = {  # pointer: (stock handler, loader symbol)
    0x2018dc2c: (0x20031890, "hb_rtty_key"),       # cmd 0x49: RTTY key on the MODE screen
    0x2018db9c: (0x20034564, "hb_menu_decode"),    # cmd 55: third MENU icon (DECODE/VOICE TX/keyer)
    0x2018de0c: (0x20013fa8, "hb_decode_txmem"),   # cmd 133: TX MEM softkey of the RTTY DECODE
}

CFLAGS = [
    "-mcpu=cortex-a9", "-marm", "-mfloat-abi=soft", "-Os", "-std=c11", "-Wall", "-Wextra",
    "-ffreestanding", "-fno-builtin", "-nostdlib", "-fno-pic", f"-I{SDK / 'include'}",
]


def compile_loader(work: Path) -> tuple[bytes, dict[str, int]]:
    elf = work / "loader.elf"
    subprocess.run(["arm-none-eabi-gcc", *CFLAGS, "-T", str(HERE / "loader.ld"),
                    str(HERE / "loader.c"), "-lgcc", "-o", str(elf)], check=True)
    blob = work / "loader.bin"
    subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", str(elf), str(blob)], check=True)
    nm = subprocess.run(["arm-none-eabi-nm", str(elf)], check=True, capture_output=True,
                        text=True).stdout
    syms = {m.group(2): int(m.group(1), 16)
            for m in (re.match(r"^([0-9a-fA-F]+)\s+\S+\s+(\S+)$", l) for l in nm.splitlines()) if m}
    return blob.read_bytes(), syms


def arm_bl(site: int, target: int) -> bytes:
    off = (target - (site + 8)) >> 2
    assert -(1 << 23) <= off < (1 << 23)
    return struct.pack("<I", 0xeb000000 | (off & 0xffffff))


def build(container_in: Path, container_out: Path) -> None:
    work = HERE / "build"
    work.mkdir(exist_ok=True)
    loader, syms = compile_loader(work)
    action, idle, inp = syms["hb_menu_action"], syms["hb_idle_hook"], syms["hb_input_hook"]
    audio = syms["hb_audio_hook"]
    print(f"loader.c -> {len(loader)} bytes at {LOADER_ADDR:#x} "
          f"(hb_menu_action {action:#x}, hb_idle_hook {idle:#x})")

    body = bytearray(parse(container_in.read_bytes()).body.decompressed)

    def at(addr: int, n: int) -> bytes:
        return bytes(body[addr - BODY_BASE:addr - BODY_BASE + n])

    def put(addr: int, data: bytes) -> None:
        body[addr - BODY_BASE:addr - BODY_BASE + len(data)] = data

    def word(addr: int) -> int:
        return struct.unpack("<I", at(addr, 4))[0]

    # Check everything we're about to overwrite is what we expect (i.e. this is 1.42).
    assert at(IDLE_CALL_SITE, 4) == IDLE_CALL_ORIG, "idle call site mismatch -- wrong version?"
    assert at(INPUT_CALL_SITE, 4) == INPUT_CALL_ORIG, "input call site mismatch -- wrong version?"
    assert at(AUDIO_CALL_SITE, 4) == AUDIO_CALL_ORIG, "audio call site mismatch -- wrong version?"
    assert at(CATALOG_FLAGS_SITE, 4) == CATALOG_FLAGS_ORIG, "catalog flags consumer mismatch"
    assert at(SPEC_GATE_SITE, 4) == SPEC_GATE_ORIG, "spectrum gate call site mismatch"
    assert at(SPEC_COUNT_SITE, 4) == SPEC_COUNT_ORIG, "spectrum count call site mismatch"
    assert at(SPEC_READ_SITE, 4) == SPEC_READ_ORIG, "spectrum read call site mismatch"
    assert at(SPEC_MARK1_SITE, 4) == SPEC_MARK1_ORIG, "scope mark line call site mismatch"
    assert at(SPEC_MARK2_SITE, 4) == SPEC_MARK2_ORIG, "scope space line call site mismatch"
    assert at(SPEC_BINLO_SITE, 4) == SPEC_BINLO_ORIG, "scope low bin site mismatch"
    assert at(SPEC_BINHI_SITE, 4) == SPEC_BINHI_ORIG, "scope high bin site mismatch"
    assert word(REGISTRY_SD_CARD) == REGISTRY_ORIG_COUNT, "SD CARD registry count mismatch"
    assert word(REGISTRY_SD_CARD + 4) == REGISTRY_ORIG_LIST, "SD CARD registry list mismatch"
    assert NEW_LABEL_ADDR + len(LABEL) <= GAP_END
    assert struct.unpack("<H", at(RTX_CFG_MAXTASKRUN, 2))[0] == RTX_TASKS_STOCK, "os_maxtaskrun mismatch"
    assert word(RTX_CFG_TCB_SIZE) == rtx_pool_size(RTX_TASKS_STOCK), "mp_tcb_size mismatch"
    for lit in RTX_TABLE_LITS:
        assert word(lit) == RTX_OLD_TABLE, f"os_active_TCB literal {lit:#x} mismatch"
    for lit in RTX_POOL_LITS:
        assert word(lit) == RTX_OLD_POOL, f"TCB pool literal {lit:#x} mismatch"
    assert word(0x2032b040) == 0x2035e344, "DECODE title string-table entry mismatch"
    for ptr, (stock, name) in CMD_HOOKS.items():
        assert word(ptr) == stock, f"command-table pointer {ptr:#x} mismatch"
        assert word(ptr - 4) in (0x49, 55, 133), f"command id before {ptr:#x} unexpected"
        assert syms[name] % 4 == 0, f"{name} must be ARM"
    table, pool = syms["hb_rtx_active_tcb"], syms["hb_rtx_tcb_pool"]
    assert table % 8 == 0 and pool % 8 == 0, "RTX arrays not 8-aligned"
    assert table + 4 * RTX_TASKS <= pool or pool + rtx_pool_size(RTX_TASKS) <= table, "RTX arrays overlap"
    for a, n in ((table, 4 * RTX_TASKS), (pool, rtx_pool_size(RTX_TASKS))):
        off = a - LOADER_ADDR
        assert 0 <= off and off + n <= len(loader), "RTX array outside the loader image"
        assert loader[off:off + n] == bytes(n), "RTX array not zero in the image"
    assert at(NEW_CATALOG_RECORD, GAP_END - NEW_CATALOG_RECORD).count(0) == GAP_END - NEW_CATALOG_RECORD, \
        "padding gap not empty"

    put(IDLE_CALL_SITE, arm_bl(IDLE_CALL_SITE, idle))
    put(INPUT_CALL_SITE, arm_bl(INPUT_CALL_SITE, inp))
    put(AUDIO_CALL_SITE, arm_bl(AUDIO_CALL_SITE, audio))
    put(CATALOG_FLAGS_SITE, arm_bl(CATALOG_FLAGS_SITE, syms["hb_catalog_flags_index"]))
    put(SPEC_GATE_SITE, arm_bl(SPEC_GATE_SITE, syms["hb_spec_gate"]))
    put(SPEC_COUNT_SITE, arm_bl(SPEC_COUNT_SITE, syms["hb_spec_count"]))
    put(SPEC_READ_SITE, arm_bl(SPEC_READ_SITE, syms["hb_spec_read"]))
    put(SPEC_MARK1_SITE, arm_bl(SPEC_MARK1_SITE, syms["hb_spec_marker"]))
    put(SPEC_MARK2_SITE, arm_bl(SPEC_MARK2_SITE, syms["hb_spec_marker"]))
    put(SPEC_BINLO_SITE, arm_bl(SPEC_BINLO_SITE, syms["hb_spec_bin_lo"]))
    put(SPEC_BINHI_SITE, arm_bl(SPEC_BINHI_SITE, syms["hb_spec_bin_hi"]))

    for lit in RTX_TABLE_LITS:
        put(lit, struct.pack("<I", table))
    for lit in RTX_POOL_LITS:
        put(lit, struct.pack("<I", pool))
    for ptr, (_, name) in CMD_HOOKS.items():
        put(ptr, struct.pack("<I", syms[name]))
    put(RTX_CFG_MAXTASKRUN, struct.pack("<H", RTX_TASKS))
    put(RTX_CFG_TCB_SIZE, struct.pack("<I", rtx_pool_size(RTX_TASKS)))
    print(f"RTX: {RTX_TASKS} tasks, os_active_TCB -> {table:#x}, TCB pool -> {pool:#x}")

    new_list = at(REGISTRY_ORIG_LIST, 4 * REGISTRY_ORIG_COUNT) + struct.pack("<I", 3 | (NEW_CATALOG_INDEX << 16))
    put(NEW_LIST_ADDR, new_list)
    put(NEW_LABEL_ADDR, LABEL)
    put(NEW_CATALOG_RECORD, struct.pack("<5I", action, 0, FORMAT_FLAGS, NEW_LABEL_ADDR, NEW_LABEL_ADDR))
    put(REGISTRY_SD_CARD, struct.pack("<2I", REGISTRY_ORIG_COUNT + 1, NEW_LIST_ADDR))

    pad = LOADER_ADDR - BODY_BASE - len(body)
    assert pad > 0
    new_body = bytes(body) + bytes(pad) + loader
    out = pack(container_in.read_bytes(), new_body)
    container_out.write_bytes(out)
    print(f"wrote {container_out} ({len(out)} bytes)")


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else FW_DIR / "7300_142.dat"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else REPO / "scratch" / "hb_loader_142.dat"
    dst.parent.mkdir(parents=True, exist_ok=True)
    build(src, dst)
