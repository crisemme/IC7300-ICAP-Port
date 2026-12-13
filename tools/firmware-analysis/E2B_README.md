# Local A32/Thumb and service-analysis utilities

These historical companions use local inputs and can be exercised with original synthetic data. They are outside the v1.0 build.

- `fndiff.py STOCK_RAW PATCHED_RAW BASE ORIGINAL_START ORIGINAL_LENGTH COPY_START COPY_LENGTH [--thumb] [--ctx N]` invokes GNU Arm objdump for a pair of caller-selected slices. It prints a normalized similarity ratio and contextual diff. A difference is an observation with exit 0. Check the printed instruction counts for empty or incorrect disassembly. Differences can be obscured by address normalization. Output from real firmware may reproduce disassembly and should stay local.
- `shared_state.py ACCESS_TSV OUTPUT_TSV` consumes the historical `data_access.tsv` schema with at least `root`, `addr` and `kind`. It reports local write intersections and shared pointer bases. A pointer-base match is a hypothesis. The real input was generated using the project's service-map analysis. Synthetic TSVs can be supplied independently.
- `sq6emm_inventory.py PATCH_JSON STOCK_RAW OUTPUT_TSV` uses the external SQ6EMM operation schema and checks the stock body hash before classifying operations. It reads the body and JSON and writes a local TSV, including old and new byte snippets. Its historical inputs were the locally extracted IC-705 1.41E body and SQ6EMM reference revision `1c954fca97da861c015561cf878a70a260610f60`. Keep actual patch data, inputs and generated reports local. The program can also inspect synthetic schema-compatible data.

Use Python 3 for all three and Arm GNU objdump 2.44 for the reference fndiff run. To generate only the synthetic examples below, use a fresh scratch directory.

```sh
python3 -B - "$scratch" <<'PY'
from pathlib import Path
import hashlib, json, struct, sys

p = Path(sys.argv[1])
a = struct.pack("<II", 0xe3a00001, 0xe12fff1e)
b = struct.pack("<II", 0xe3a00002, 0xe12fff1e)
(p / "a.raw").write_bytes(a)
(p / "b.raw").write_bytes(b)
(p / "toy.json").write_text(json.dumps({
    "load_address": 0x1000,
    "image_size": len(a),
    "input": {"main_md5": hashlib.md5(a).hexdigest()},
    "ops": [{"at": "0x1000", "hex": b[:4].hex()}],
}))
(p / "access.tsv").write_text(
    "root\taddr\tkind\n"
    "svc.demo\t0x1000\tREAD\nhook.demo\t0x1000\tWRITE\n"
    "svc.demo\t0x2000\tPTR\nhook.demo\t0x2000\tPTR\n"
)
PY
python3 -B tools/firmware-analysis/fndiff.py "$scratch/a.raw" "$scratch/b.raw" 0x1000 0x1000 8 0x1000 8
python3 -B tools/firmware-analysis/shared_state.py "$scratch/access.tsv" "$scratch/shared.tsv"
python3 -B tools/firmware-analysis/sq6emm_inventory.py "$scratch/toy.json" "$scratch/a.raw" "$scratch/toy.tsv"
```

## Checkpoint 1 static and semantic maps

Use Python 3 and GNU Arm objdump with the exact stock IC-7300 1.42 main body extracted locally. The scripts retain historical address and byte expectations, observations, and report text. Use a disposable analysis directory containing the relevant inputs below. The tools write or replace reports in that directory.

| Script | Existing local inputs in the analysis directory | Generated reports |
| --- | --- | --- |
| [checkpoint1_static.py](checkpoint1_static.py) | `symbols_upstream.json` with the selected symbol names and addresses | Static evidence JSON, pointer and string lists, and GNU mode probes |
| [checkpoint1_semantic.py](checkpoint1_semantic.py) | `symbols_upstream.json`, `static_evidence.json`, `ghidra_selected.json`, `reopen.json`, `gnu_arm.txt`, `preflight.json`, and the three historical finalize/reopen logs named in the source | Verification JSON, semantic map JSON/TSV, and the historical Markdown report |

```sh
python3 -B tools/firmware-analysis/checkpoint1_static.py "$stock_body" "$scratch"
python3 -B tools/firmware-analysis/checkpoint1_semantic.py "$stock_body" "$scratch"
```

See the [historical Ghidra scripts](ghidra/README.md) for seed, table, export and reopen inputs. Exact replay requires the original checkpoint's symbol selection, GNU listing, finalized analysis state and log markers. E2B does not distribute those artifacts. Keep generated records, including raw stock strings and disassembly, in the local analysis directory. The [memory and addressing record](../../docs/research/memory-and-addressing.md) summarizes the historical findings.
