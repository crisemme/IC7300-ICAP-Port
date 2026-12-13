#!/usr/bin/env bash
# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
# Frozen v1.0 scenario order, adapted to a fresh scratch directory.
set -euo pipefail

if [[ $# != 1 ]]; then
    echo "Usage: $0 NEW_SCRATCH_DIRECTORY (see emulator README for environment)" >&2
    exit 2
fi
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
for key in E3_HOMEBREW E3_BUILD E3_QEMU E3_EEPROM E3_SKIM_DATA E3_STOCK_FLASH E3_MD4_BUILD E3_ABI5_BUILD E3_ABI5_ELF; do
    value=${!key:-}
    if [[ $value != /* || ! -e $value ]]; then
        echo "Set $key to an existing absolute path." >&2
        exit 2
    fi
done
O=$E3_BUILD
LE=${E3_LOADER_ELF:-$O/loader-build/loader.elf}
[[ $LE = /* && -f $LE ]] || { echo 'Missing v1.0 loader ELF.' >&2; exit 2; }
export E3_LOADER_ELF="$LE" PYTHONDONTWRITEBYTECODE=1
mkdir -- "$1"
cd -- "$1"
rc=0
run() {
    local name=$1 script=$2 status=0
    shift 2
    timeout 600 python3 -B "$here/$script" "$@" > "$name.log" 2>&1 || status=$?
    printf '%s exit=%s %s\n' "$name" "$status" "$(tail -n1 "$name.log")" >> SUMMARY
    if (( status != 0 )); then rc=1; fi
}
run mode_cycle test_mode_cycle.py --out "$O" --loader-elf "$LE"
run spectrum test_spectrum.py --out "$O" --loader-elf "$LE"
run decode_ui test_decode_ui.py --out "$O" --loader-elf "$LE"
run rtx test_rtx_emu.py --out "$O" --loader-elf "$LE" --phase boot,tick,work,fio,cycles --cycles 20 --work-cycles 3
run kill_io test_kill_io.py --out "$O" --loader-elf "$LE" --reps 2
run appmeta test_appmeta.py --out "$O" --loader-elf "$LE"
run abi6 test_abi6.py --out "$O"
run skim_cw test_skim_cw.py --out "$O" --loader-elf "$LE"
run skim_pitch test_skim_pitch.py --out "$O" --loader-elf "$LE"
run hb_decoder_launch test_hb_decoder_launch.py --out "$O" --loader-elf "$LE"
run fpu test_fpu.py --out "$O" --app "$O/diag/xfpu" --loader-elf "$LE"
for group in stock one multi legacy,fail gen; do
    run "native_${group/,/_}" test_md5_native.py --out "$O" --only "$group"
done
exit "$rc"
