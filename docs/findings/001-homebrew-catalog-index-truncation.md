# Finding 001 - Latent Catalog Index Truncation

**Author:** Cristiano IZ0IEN  
**Discovery date:** 2026-12-10  
**Publication status:** Technical research  
**Target:** Icom IC-7300, firmware 1.42  
**Classification:** CONFIRMED_LATENT_UPSTREAM_BUG  
**Validation:** STATIC VERIFIED; scoped QEMU VERIFIED (see current status below)

## Current publication status — December 12, 2026

The correction is implemented and included exactly in the initial software floating-point baseline. The [catalog correction record](../homebrew/catalog-correction.md) documents December 10 chronology, standalone catalog correction versus software floating-point baseline symbol addresses, the sentinel limitation and incomplete standalone runtime coverage. A [source-only candidate](../../patches/homebrew/catalog-index/README.md) now applies cleanly to the exact pinned upstream base. Physical software floating-point baseline boot/application operation is owner reported, but individual catalog flag paths remain without complete physical validation.

The original report and reproduction URL are retained below. Its historical “physical validation not established” refers to this specific defect and correction, not to the subsequent general software floating-point baseline radio milestone.

## Abstract

During the preliminary development of the IC-7300
ICAP port, an investigation of the existing Homebrew
application loader revealed a latent catalog flag
lookup defect.

The defect predates ICAP integration and originates
from an incompatibility between extended Homebrew
catalog indices and an existing byte-sized lookup
mechanism in the radio firmware.

A targeted corrective implementation was developed
and statically verified.

## Affected upstream

- Project: jeskko/ic7300-homebrew
- Repository: https://github.com/jeskko/ic7300-homebrew
- Commit: 84fb65b457f00bddcf5fb3d044e9f29dad3be48b
- Target firmware: IC-7300 1.42

## Background

The original IC-7300 firmware contains 39 catalog
records.

The Homebrew loader extends this catalog by assigning
indices 0x881 through 0x88F to its menu entry and
fourteen application slots.

The upstream documentation already acknowledges
an eight-bit index truncation but considers the
resulting alias harmless.

Our investigation demonstrates that this assumption
does not hold for the catalog flag lookup path.

The original truncation observation is therefore
credited to the upstream author. Our contribution
is the identification and verification of its
consequences and the corrective implementation.

## Root cause

A menu row consists of four bytes:

    uint8_t  type;
    uint8_t  padding;
    uint16_t catalog_index;

The original firmware helper reads only the low byte
of the catalog index.

The affected consumer consequently calculates:

    flag_address = catalog_base + (index & 0xFF) * 20 + 9

Instead of:

    flag_address = catalog_base + index * 20 + 9

For the extended Homebrew indices, the resulting
address displacement is 0xA000 bytes (40960 bytes).

This causes the consumer to interpret unrelated
firmware data as catalog flags.

## Relevant firmware locations

| Address | Role |
|---|---|
| 0x2003FD6C | Catalog lookup helper |
| 0x2003FE28 | Eight-bit index load |
| 0x2003FE64 | Eight-bit result store |
| 0x200413C4 | Catalog flag consumer |
| 0x20041430 | Index scaling instruction |
| 0x2018ED48 | Catalog base address |

These addresses apply specifically to firmware 1.42.

## Deterministic example

Homebrew Apps uses catalog index 0x881.

| Parameter | Original lookup | Expected lookup |
|---|---|---|
| Index | 0x81 | 0x881 |
| Address | 0x2018F765 | 0x20199765 |
| Flag byte | 0x00 | 0x07 |

The first application slot uses index 0x882.

Its aliased flag byte is 0xF5 instead of 0x07.

## Complete affected range

The expected flag value applies to populated rows.

| Index | Alias | Actual flags | Expected flags |
|---|---|---|---|
| 0x881 | 0x81 | 0x00 | 0x07 |
| 0x882 | 0x82 | 0xF5 | 0x07 |
| 0x883 | 0x83 | 0x00 | 0x07 |
| 0x884 | 0x84 | 0x9E | 0x07 |
| 0x885 | 0x85 | 0xFA | 0x07 |
| 0x886 | 0x86 | 0x00 | 0x07 |
| 0x887 | 0x87 | 0x9E | 0x07 |
| 0x888 | 0x88 | 0x00 | 0x07 |
| 0x889 | 0x89 | 0xF5 | 0x07 |
| 0x88A | 0x8A | 0x00 | 0x07 |
| 0x88B | 0x8B | 0x9E | 0x07 |
| 0x88C | 0x8C | 0x00 | 0x07 |
| 0x88D | 0x8D | 0x00 | 0x07 |
| 0x88E | 0x8E | 0x01 | 0x07 |
| 0x88F | 0x8F | 0x00 | 0x07 |

All fifteen populated rows produce mismatching
flag values when the affected lookup path is used.

The affected flag bits are consumed by firmware
commands 0x14, 0x15 and 0x16.

Their complete observable user interface impact
has not yet been experimentally established.

## Corrective implementation

The correction, internally designated Fix 3B,
restores the full 16-bit catalog index within the
affected consumer.

A single A32 instruction is replaced with a call
to a twelve-byte helper that:

1. Retrieves the original 16-bit index.
2. Performs the existing index scaling operation.
3. Returns to the original execution path.

The surrounding consumer instructions and the
original low catalog region remain unchanged.

The helper target is resolved from the loader
ELF symbol rather than a fixed build address.

The existing sentinel guard is preserved.

The correction is therefore specific to the
currently allocated Homebrew indices and is not
a general solution for every possible 16-bit index.

## Provenance

The original upstream checkout and preserved ZIP
archive were independently compared against their
corresponding Git objects.

Results:

- 307 tracked files verified.
- No content or executable-bit differences.
- Identical reconstructed Git tree.

Verified upstream tree:

    f2b3a222a347085859fc1ad086271d3837941fca

Historical backups establish that the corrective
implementation existed before ICAP integration.

The fix was subsequently incorporated into
downstream loader commit:

    72b94c7ea819ad4a324e14ba2c8585de9c045c80

The upstream HEAD and master branch were checked
through an external Git query on 2026-12-11
and reported at the affected revision.

That remote verification was performed separately
by the project operator.

## Validation

| Property | Status |
|---|---|
| Upstream source provenance | VERIFIED |
| Index truncation | STATICALLY_VERIFIED |
| Incorrect flag addresses | STATICALLY_VERIFIED |
| All fifteen aliases | STATICALLY_VERIFIED |
| Corrective implementation | STATICALLY_VERIFIED |
| Low catalog preservation | STATICALLY_VERIFIED |
| Corrected firmware boot | OBSERVED_IN_EMULATION |
| Complete runtime flag validation | PENDING |
| Observable UI impact | NOT_ESTABLISHED |
| Physical hardware validation | NOT_ESTABLISHED |

Successful firmware boot and application execution
do not establish complete flag lookup correctness.

No crash, misdirected application callback or
RF-related malfunction has been demonstrated
as a consequence of this defect.

## Conclusion

The issue is a latent Homebrew integration defect
exposed by extending the catalog beyond the domain
supported by an existing firmware consumer.

It does not establish a defect in the unmodified
Icom firmware.

The finding and corrective implementation are
independent of the ICAP port.

Final classification:

    CONFIRMED_LATENT_UPSTREAM_BUG

## References

- https://github.com/jeskko/ic7300-homebrew
- https://github.com/jeskko/ic7300-homebrew/blob/84fb65b457f00bddcf5fb3d044e9f29dad3be48b/notes/ui-menu.md
- https://github.com/sq6emm/icom-custom-firmware

## Disclaimer

This independent research is not affiliated with
or endorsed by Icom Inc.

No proprietary firmware images are distributed
with this report.

Copyright (c) 2026 Cristiano IZ0IEN.

## Reproduction

[Static reproduction methodology](001-reproduction.md)
