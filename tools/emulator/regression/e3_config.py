# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""Path settings for the frozen emulator tests. Importing creates no files."""

import os
from pathlib import Path


def location(name, default):
    return Path(os.environ.get(name, default)).expanduser().resolve()


HOMEBREW = location("E3_HOMEBREW", "homebrew-upstream")
BUILD = location("E3_BUILD", "v1-build")
QEMU = location("E3_QEMU", "qemu-system-arm")
EEPROM = location("E3_EEPROM", "riic2_eeprom.img")
SKIM_DATA = location("E3_SKIM_DATA", "skim-data")
LOADER_ELF = location("E3_LOADER_ELF", BUILD / "loader-build/loader.elf")
STOCK_FLASH = location("E3_STOCK_FLASH", "stock-flash.bin")
STOCK_DAT = location("E3_STOCK_DAT", "7300_142.dat")
MD4_BUILD = location("E3_MD4_BUILD", "md4-build")
ABI5_BUILD = location("E3_ABI5_BUILD", "abi5-build")
ABI5_ELF = location("E3_ABI5_ELF", ABI5_BUILD / "loader-build/loader.elf")
VFP_BUILD = location("E3_VFP_BUILD", "vfp-development-build")
