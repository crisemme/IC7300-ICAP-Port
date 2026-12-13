# Historical stock checks and v1.0 patcher QA

These are companion tools. The independent v1.0 loader verifier remains the reference for comparing the final candidate with the stock body and checking the linked loader.

## Checkpoint 0 stock container verification

Use Python 3 with assertions enabled and obtain the exact original IC-7300 1.42 DAT from Icom. Compare its SHA-256 with the v1.0 release identity. Obtain Homebrew at commit `84fb65b457f00bddcf5fb3d044e9f29dad3be48b`. Its full unpack CLI is required for the historical manifest schema. Use the same input path spelling in both extraction commands and the verifier. These commands create local extraction files and do not change or repack the DAT.

```sh
PYTHONPATH="$homebrew/tools" python3 -B -m icom_fw.cli unpack "$stock_dat" "$scratch/run1"
PYTHONPATH="$homebrew/tools" python3 -B -m icom_fw.cli unpack "$stock_dat" "$scratch/run2"
python3 -B tools/verification/checkpoint0_verify.py "$stock_dat" "$scratch/run1" "$scratch/run2"
```

The checker reads both extractions and prints hashes, range checks, internal checksum checks and the vector observations. A failed assertion or missing input exits nonzero. Its exact-format and known-stock digest assertions require the historical 1.42 input for a positive replay. Keep the extracted chunks, manifests and any raw output local.

## v1.0 patcher rejection checks

Use Python 3 with assertions enabled, the unmodified `firmware-patcher/` directory from the official v1.0 end-user ZIP, stock 1.42 from Icom and an **existing** v1.0 generated DAT. Check both DAT hashes against the release identity. Specify a new directory outside the patcher checkout and on the same filesystem as the stock DAT, because one test uses a hard link. The test deliberately prepares modified inputs and a modified **copy** of the loader in the isolated directory. Keep that entire directory private.

```sh
python3 -B tools/verification/patcher_qa.py \
  "$end_user_package/firmware-patcher" "$stock_dat" "$existing_v1_dat" "$scratch/new-qa-run"
```

The original checks require the generator to reject wrong size, wrong hash, modified input, invalid output targets, a tampered loader and optimized Python. A success or an unexpected error fails the QA script. This is the historical rejection workflow. The prepared copy has been checked for CLI and input preflight only. No generator was invoked during E2B preparation.
