# Cross-model firmware semantic matching

IC-01–02. Project matcher revision `7480591faa457eea31a47015aaabcd7604784148` combines original normalization/export/matching with upstream single-model maps and ARM/Thumb tools as seeds. SQ6EMM's working IC-705 service architecture supplies the contract being analyzed; Icom owns native implementations.

Ghidra `FwSeed.java` seeds ARM/Thumb functions, then `FwSigExport.java` exports normalized instructions, strings, literals and call relationships. Corpus imports use consistent ARM:LE:32:v7 coordinates (body base `0x20005000`). Exact fingerprints and heuristic mnemonic/string/call-graph/call-position/n-gram evidence propose function pairs. Instruction alignment votes on data addresses, including literal pools; resolution distinguishes function, code offset, data, fuzzy and unresolved addresses.

`functions.tsv` records method/confidence, `data.tsv` records votes, `resolve.tsv` requested resolutions, and truth/summary outputs record regression results. Confidence is not calibrated probability; method and disassembly matter. Training anchors and regression anchors are disjoint, checked at startup. The recorded later result is **14/14 hand-checked regression pairs**, after an earlier 7/7 snapshot. These are STATIC VERIFIED corpus results, not proof of arbitrary firmware coverage.

The existing tool's invocation shape is:

```sh
python3 fwmatch.py db/A.jsonl.gz db/B.jsonl.gz -o out/A__B   --seed truth/training/A__B.tsv --truth truth/regression/A__B.tsv   --resolve addresses.txt
```

This describes tooling not yet distributed here; generated firmware corpora are excluded. Fuzzy/unresolved results require manual disassembly. Directional asymmetry and indirect calls limit automation. **A function match does not establish ABI equivalence**, parameter/structure layout, ownership, side effects or safe hook sites.

Service analysis additionally traced ICAP table roots, patched closures, RAM readers/writers, mode state and PCM queue correspondence using inventory, reference-classification and Ghidra scripts. Selected frequency, radio state, filesystem, timing and UI services were resolved against callers. TX references and several shared-state meanings remained unresolved; automatic candidates were not promoted into implemented TX services. [Service boundary](../architecture/service-adaptation.md).
