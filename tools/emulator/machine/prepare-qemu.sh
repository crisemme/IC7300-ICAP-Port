#!/usr/bin/env bash
# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
# Apply only to a disposable, pristine QEMU source checkout.
set -euo pipefail

if [[ $# != 1 ]]; then
    echo "Usage: $0 DISPOSABLE_QEMU_CHECKOUT" >&2
    exit 2
fi
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
qemu=$(cd "$1" && pwd)
pin=c3d48b7d1e89604920e5b81b91140c2ad39a1943

[[ $(git -C "$qemu" rev-parse --show-toplevel) == "$qemu" &&
   $(git -C "$qemu" rev-parse HEAD) == "$pin" &&
   -z $(git -C "$qemu" status --porcelain) ]] || {
    echo 'Use a pristine disposable checkout at the pinned QEMU commit.' >&2
    exit 1
}
for source in "$here"/src/*; do
    dest="$qemu/hw/arm/${source##*/}"
    [[ ! -e "$dest" && ! -L "$dest" ]] || {
        echo "Unexpected existing device source: $dest" >&2
        exit 1
    }
done
git -C "$qemu" apply --check "$here/hw-arm-build.patch"
git -C "$qemu" apply "$here/hw-arm-build.patch"
for source in "$here"/src/*; do
    cp -- "$source" "$qemu/hw/arm/"
done
echo "Prepared pinned QEMU sources. Configure and build separately."
