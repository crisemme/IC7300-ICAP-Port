# Cross-model firmware semantic matching

The independent [local comparison and table tools](../../tools/firmware-analysis/E2B_README.md) and [historical Ghidra analysis scripts](../../tools/firmware-analysis/ghidra/README.md) support individual parts of the research. The standalone [fwmatch repository](https://github.com/crisemme/fwmatch) provides the matcher, Ghidra exporters and corpus builder. See the [v0.1.0 release](https://github.com/crisemme/fwmatch/releases/tag/v0.1.0) and [local signature-generation workflow](https://github.com/crisemme/fwmatch/blob/v0.1.0/docs/corpus.md). Private firmware corpora remain local.

Project matcher revision `7480591faa457eea31a47015aaabcd7604784148` combines original normalization/export/matching with upstream single-model maps and ARM/Thumb tools as seeds. SQ6EMM's working IC-705 service architecture supplies the contract being analyzed; Icom owns native implementations.

Ghidra `FwSeed.java` seeds ARM/Thumb functions, then `FwSigExport.java` exports normalized instructions, strings, literals and call relationships. Corpus imports use consistent ARM:LE:32:v7 coordinates (body base `0x20005000`). Exact fingerprints and heuristic mnemonic/string/call-graph/call-position/n-gram evidence propose function pairs. Instruction alignment votes on data addresses, including literal pools; resolution distinguishes function, code offset, data, fuzzy and unresolved addresses.

`functions.tsv` records method/confidence, `data.tsv` records votes, `resolve.tsv` requested resolutions, and truth/summary outputs record regression results. Confidence is not calibrated probability; method and disassembly matter. In v0.1.0, the CLI checks for training and held-out overlap separately at the source and destination endpoints. Wrong and unresolved expected matches both return exit status 2.

The early corpus gave 7/7. The December 11 M2 handoff records **14/14** at `ba25adf82abb435cebc3326626170b9151a1e502` with one training anchor. Revision `7480591faa457eea31a47015aaabcd7604784148` added two manually verified RTTY/setmode rows without changing the matcher. A later audit using the existing IC-705 1.41E → IC-7300 1.42 signature databases returned **15 correct, zero wrong and one unresolved** across 16 held-out rows. The unresolved RTTY key handler still gave exit 0 because the historical CLI failed only on wrong pairs. These are corpus-specific results. The matcher is a research tool outside the v1.0 firmware build.

The v0.1.0 publication checks used invented signatures for matcher regression and a synthetic A32 function for the Ghidra import, seed and export smoke test. These checks are separate from the historical firmware-corpus scores above.

Run the standalone matcher with locally generated signatures and your own training and held-out tables.

```sh
python3 fwmatch.py db/A.jsonl.gz db/B.jsonl.gz -o out/A__B   --seed truth/training/A__B.tsv --truth truth/regression/A__B.tsv   --resolve addresses.txt
```

Verify fuzzy and unresolved results against the disassembly. Directional asymmetry and indirect calls limit automation. **A function match does not establish ABI equivalence**, parameter/structure layout, ownership, side effects or safe hook sites.

Service analysis additionally traced ICAP table roots, patched closures, RAM readers/writers, mode state and PCM queue correspondence using inventory, reference-classification and Ghidra scripts. Selected frequency, radio state, filesystem, timing and UI services were resolved against callers. TX references and several shared-state meanings remained unresolved; automatic candidates were not promoted into implemented TX services. [Service boundary](../architecture/service-adaptation.md).
