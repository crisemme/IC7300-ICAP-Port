# Historical Ghidra analysis tools

These scripts support the IC-7300 baseline map and the separate IC-705 service investigation. They use Ghidra 12.2 with Java (OpenJDK 25.0.5.1 in the validation environment). The Checkpoint 1 JSON scripts also use Ghidra's bundled Gson library. They have no dependency on fwmatch or its Ghidra exporters. Run mutating analysis operations only in a disposable local Ghidra project. Keep vendor-derived exports, stock bodies, patched bodies and Ghidra databases outside Git.

## Checkpoint 1: IC-7300 stock baseline

Obtain original IC-7300 firmware 1.42 from Icom and use the pinned Homebrew unpack CLI in the [stock verification guide](../../verification/E2B_README.md) to create the raw main body locally. Use ARM little-endian v7 at base `0x20005000`. The scripts expect the specific Checkpoint 1 image/mapping. They do not support generic ARM binaries by default.

From the repository root, use a fresh, existing project directory and a new project name:

```sh
cp1_scripts="$PWD/tools/firmware-analysis/ghidra/checkpoint1"
"$headless" "$project_dir" "$project_name" \
  -import "$stock_body" -loader BinaryLoader -loader-baseAddr 0x20005000 \
  -processor ARM:LE:32:v7 -noanalysis -scriptPath "$cp1_scripts" \
  -postScript Cp1Import.java "$scratch/import.json"
```

| Script | Arguments after script name and role |
| --- | --- |
| [Cp1Import.java](checkpoint1/Cp1Import.java) | `OUT_JSON`. Check the 1.42 memory map and eight vector encodings and emit local import metadata. |
| [Cp1Seed.java](checkpoint1/Cp1Seed.java) | `SYMBOLS_TSV`. Add local entry points, seed labels and selected ARM mode hints. Provide headerless rows of address, label, kind and subsystem, separated by tabs, from independently checked local analysis. |
| [Cp1Tables.java](checkpoint1/Cp1Tables.java) | `POINTERS_TSV STRINGS_TSV`. Type selected pointer fields and ASCII strings and resolve historical mode/table concerns. Provide headerless pointer rows with the address first and one string address per line. |
| [Cp1Export.java](checkpoint1/Cp1Export.java) | `SYMBOLS_TSV OUT_JSON`. Export selected functions, references and decompilation to a local file using the seed schema. |
| [Cp1Reopen.java](checkpoint1/Cp1Reopen.java) | `SYMBOLS_TSV OUT_JSON`. After analysis, process the same program with `-readOnly -noanalysis`. Verify the historical body digest, seeded function state and selected branch/mode checks. |

For a writable seed/type pass, use `-process <imported-program> -scriptPath "$cp1_scripts" -preScript Cp1Seed.java ...` and run the applicable table analysis only after reviewing the seed inputs. Use `-postScript` for the export and reopen checks after analysis. The original seed and table data stay private. The full historical map replay requires reconstructing those lists and the corresponding analysis state. Check success markers in the script logs and review errors even when the headless process exits 0. [Memory and addressing provenance](../../../docs/research/memory-and-addressing.md)

A format-only import example can use an original synthetic image rather than a vendor body. This synthetic image satisfies the expected size and vector layout. It cannot satisfy the real-body digest in the reopen check.

```sh
python3 -B - "$scratch/synthetic-cp1.raw" <<'PY'
from pathlib import Path
import struct
import sys

image = bytearray(3_738_392)
struct.pack_into("<8I", image, 0, *([0xe59ff018] * 8))
struct.pack_into("<8I", image, 32, *([0x20005050] * 8))
struct.pack_into("<I", image, 80, 0xe12fff1e)
Path(sys.argv[1]).write_bytes(image)
PY
```

## IC-705 service investigation

For historical use, supply locally obtained, compatible raw IC-705 1.41E stock and comparison bodies. The comparison in the engineering record used the SQ6EMM reference revision `1c954fca97da861c015561cf878a70a260610f60`. Obtain that reference separately and follow its pinned tooling and attribution. This repository supplies neither body. The import wrapper also accepts original synthetic ARM raw inputs for a smoke run.

```sh
services="$PWD/tools/firmware-analysis/ghidra/services"
bash "$services/import_ic705_bodies.sh" "$headless" "$project_dir" \
  "$project_name" "$stock_body" "$comparison_body"
"$headless" "$project_dir" "$project_name" -process "$program_name" \
  -readOnly -noanalysis -scriptPath "$services" \
  -postScript FnOf.java "$addresses" "$scratch/functions.tsv"
```

- [FnOf.java](services/FnOf.java) takes an address list with one address first on each line and an output TSV. Addresses without a containing function produce an empty-match row.
- [SqRefs.java](services/SqRefs.java) takes `HOOKS_TSV OUT_DIR`. It expects local tab-separated hook destination, mode and call-site information and emits hook context and external-reference files. Use the fixed report-linked IC-705 layout in a writable copy.
- [SvcMap.java](services/SvcMap.java) takes `ROOTS_TSV OUT_DIR TABLE_LOW TABLE_HIGH`, where the roots are headerless label/address pairs and the address low bit marks Thumb. Run on a writable copy. The outputs include the closure and data access TSVs, which support the [shared-state analyzer](../E2B_README.md).

These reports can contain firmware-derived addresses, listings or decompiled text. Keep real inputs and outputs local. The checked-in scripts preserve the historical modeling assumptions. Only the import and lookup smoke tests described in the [publication manifest](../../E2B_PUBLICATION_MANIFEST.md) ran during E2B. The [cross-model method record](../../../docs/tooling/firmware-semantic-matching.md) distinguishes standalone program inspection from matcher-backed analysis.
