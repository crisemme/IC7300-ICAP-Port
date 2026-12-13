# Checkpoint 3A static catalog audit

This historical tool reads a user-supplied IC-7300 1.42 DAT, a corresponding locally extracted stock main body, a matching stock flash image and the checkpoint loader ELF. Python 3 and GNU Arm `nm` are required. The report inventories the candidate high and aliased low records, selected instruction/data references, memory ranges and the relationship between the DAT and its stock flash fixture. It does not evaluate dynamic behavior or replace the v1.0 verifier.

Use the pinned Homebrew unpack CLI at `84fb65b457f00bddcf5fb3d044e9f29dad3be48b` to obtain the body locally as described in the Checkpoint 0 guide. The same pinned Homebrew `qemu-machine/tools/build_flash.py` accepts stock DAT and output path to create the local stock flash representation. Use a private scratch directory. The precise historical replay also requires the Checkpoint 3A uncorrected loader ELF. The historical ELF was available for this review. A user-built ELF must match that baseline before comparing exact symbol output. A newer loader ELF provides a different symbol comparison.

```sh
python3 -B tools/catalog/cp3a_static.py \
  "$stock_dat" "$stock_body" "$stock_flash" "$cp3a_loader_elf" "$scratch/catalog.json"
```

The tool writes a new JSON file and prints a summary. The JSON and terminal output contain firmware-derived details and should stay local. The catalog body checks and flash flags are observations. A successful process exit does not assert that every observation is true or that the loader is safe. The historical dynamic controller attempts and their coverage remain separate.
