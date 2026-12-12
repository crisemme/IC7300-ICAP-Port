# Finding 001 — Static reproduction methodology

**Author:** Cristiano IZ0IEN  
**Target:** Icom IC-7300, firmware 1.42  
**Scope:** Read-only verification; no firmware installation or execution.

[Technical report](001-homebrew-catalog-index-truncation.md)

## 1. Inputs and tools

- Git, Python 3 and GNU `arm-none-eabi-objdump`.
- [IC-7300 Homebrew upstream](https://github.com/jeskko/ic7300-homebrew), commit `84fb65b457f00bddcf5fb3d044e9f29dad3be48b`.
- The official IC-7300 1.42 firmware, obtained separately from Icom, and its locally decoded firmware body. No firmware image is supplied by this repository.

Reference hashes (SHA-256):

| Input | SHA-256 |
|---|---|
| Original DAT | `8cf5324a126f105cd2307c30b191b9dd8183f86b2c8bf229e61bf9a6a8c32f32` |
| Decoded body | `4686728c9d1f7249b6278a29686a40b8fa5e527bd2428a76a33cd9395178c9a4` |

The decoded body is 3,738,392 bytes and has a virtual base address of `0x20005000`. This procedure assumes the body has already been extracted using an appropriate local extraction tool; it does not supply or implement the extraction step. Stop if the hash differs.

## 2. Verify upstream provenance

```sh
git clone https://github.com/jeskko/ic7300-homebrew.git
cd ic7300-homebrew
git rev-parse 84fb65b457f00bddcf5fb3d044e9f29dad3be48b^{tree}
git ls-tree -r --name-only 84fb65b457f00bddcf5fb3d044e9f29dad3be48b | wc -l
```

Expected tree: `f2b3a222a347085859fc1ad086271d3837941fca`; expected tracked file count: 307.

Inspect these files at the pinned revision without modifying the checkout:

```sh
git show 84fb65b:sdk/loader/build.py
git show 84fb65b:sdk/loader/loader.c
git show 84fb65b:sdk/include/hb/firmware.h
git show 84fb65b:notes/ui-menu.md
```

Verify the extended catalog indices (`0x881–0x88f`), 20-byte record stride, row encoding and populated flag value. The upstream notes already recognize byte truncation; the finding concerns its consequences for the flag consumer.

## 3. Inspect the stock consumer

Set `BODY` to the absolute path of the locally decoded stock body:

```sh
BODY=/path/to/body.bin
sha256sum "$BODY"
arm-none-eabi-objdump -D -b binary -m arm --adjust-vma=0x20005000 \
  --start-address=0x200413c4 --stop-address=0x20041448 "$BODY"
arm-none-eabi-objdump -D -b binary -m arm --adjust-vma=0x20005000 \
  --start-address=0x2003fd6c --stop-address=0x2003fe70 "$BODY"
```

The helper reads a byte from row offset +2 and publishes a byte result. The consumer scales that truncated index by the 20-byte record stride and selects the flag byte at offset +9. The original 39-record stock catalog does not exceed the byte-sized domain; the extended Homebrew indices do.

## 4. Verify all fifteen aliases

Run this read-only Python check with the same `BODY` variable. It validates the exact stock input and compares the aliased flag bytes against the expected populated-row value derived from upstream sources.

```sh
python3 - "$BODY" <<'PY'
import hashlib
import sys
from pathlib import Path

body = Path(sys.argv[1]).read_bytes()
assert len(body) == 3738392
assert hashlib.sha256(body).hexdigest() == (
    '4686728c9d1f7249b6278a29686a40b8fa5e527bd2428a76a33cd9395178c9a4'
)
base = 0x20005000
catalog = 0x2018ED48
expected = [0x00, 0xF5, 0x00, 0x9E, 0xFA,
            0x00, 0x9E, 0x00, 0xF5, 0x00,
            0x9E, 0x00, 0x00, 0x01, 0x00]
for index, expected_alias in zip(range(0x881, 0x890), expected):
    wrong = catalog + (index & 0xFF) * 20 + 9
    correct = catalog + index * 20 + 9
    actual = body[wrong - base]
    assert correct - wrong == 0xA000
    assert actual == expected_alias
    assert (actual & 7) != 7
    print(f'{index:#05x} {wrong:#010x} {correct:#010x} '
          f'{actual:#04x} expected=0x07')
print('PASS: all 15 static alias checks')
PY
```

Expected first row: `0x881 0x2018f765 0x20199765 0x00 expected=0x07`.

Expected final result: `PASS: all 15 static alias checks`.

The expected byte `0x07` is a source-derived value for a populated extended row, not a byte read from the unmodified stock body at the extended address. The check demonstrates the address discrepancy and mismatching low three flag bits, not actual UI behavior.

## 5. Scope and remaining validation

The affected path requires a type-3 row with an extended index and execution of the catalog flag consumer. One application is sufficient to reach index `0x882`; more than 255 applications are not required.

The historical Fix 3B was statically checked against local build artifacts. The built artifacts are not distributed. The original source-only correction is now provided as an [isolated candidate](../../patches/homebrew/catalog-index/README.md), with source applicability and inspection instructions. This preserved static procedure verifies the defect rather than executing the fix.

Full before/after runtime tests of the fifteen flag lookups, observable UI impact, and hardware validation remain outstanding. No crash, redirected callback or RF malfunction is established by this procedure.

## References

- [Pinned upstream source](https://github.com/jeskko/ic7300-homebrew/tree/84fb65b457f00bddcf5fb3d044e9f29dad3be48b)
- [Upstream UI notes](https://github.com/jeskko/ic7300-homebrew/blob/84fb65b457f00bddcf5fb3d044e9f29dad3be48b/notes/ui-menu.md)
- [Finding 001](001-homebrew-catalog-index-truncation.md)

Copyright (c) 2026 Cristiano IZ0IEN.
