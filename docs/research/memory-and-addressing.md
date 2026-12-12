# Memory and addressing provenance

The distinction is between verifying an inherited address map and changing an address calculation, pointer or allocation. The inspected evidence does **not** establish an early project QEMU MMIO or guest-memory remapping correction.

| ID | Evidence and technical result | Disposition in software floating-point baseline |
| --- | --- | --- |
| AM-01 | Upstream flash `0x18000000`, RAM `0x20000000`, reset mapping and overlapping peripherals inspected in emulator setup | Inherited, unchanged; local setup/GUI changes are development tooling |
| AM-02 | VDC5 `0xfcff7400`, RIIC2 `0xfcfee800`, SDHI0 `0xe804e000`, DMAC `0xe8200000`, SSIF `0xe820b000`; firmware touch/RX/DMA references checked | Identification/verification, no project MMIO fix |
| AM-03 | Container offsets, flash and CPU load coordinates separated; reset `0x20005050`, body base `0x20005000`; Ghidra memory block correct despite raw program imageBase zero | Original load base retained; explicit GNU ARM decoding corrected local BX/BLX interpretation |
| AM-04 | QUICK callbacks `0x2004f748/54/60/6c` are 12-byte A32 sequences; rows 2–4 `+0x34` point to empty string `0x20359e5c`; low catalog records 0x81/82 are nonzero | Analytical corrections; catalog observation leads to AM-05 |
| AM-05 | Wrong-width catalog flags arithmetic repaired from original saved row halfword | Implemented December 10, retained exactly; [catalog correction](../homebrew/catalog-correction.md) |
| AM-06 | Loader/app/GR3/heap boundaries and runtime MMU sampled; allocation/stack traced; marker preservation | Inherited layout confirmed; no new global RAM reservation; [loader audit](../homebrew/loader-architecture.md) |
| AM-07 | DAT header is 44 bytes; `size1` payload maps to flash zero, remainder erased; chunk/checksum and byte comparisons | Upstream conversion retained; later slot-B fixture places stock at `0x400000` with marker for QEMU tests |
| AM-08 | Three low-index zero candidates insufficient/unproved; intermediate cache DSB and conditional outer-clean proposals | Low-index alternative rejected; cache proposals unapplied |
| AM-09 | Prototype linker retained app origin/ceiling, added `__hb_load_end`, `__hb_stack_bottom` and explicit `__hb_image_end <= 0x20710000`; fixed 64 KiB stack | Symbols/guard carried to generic builder; fixed stack superseded by 8 KiB bootstrap plus SKIM's separate 16 KiB task stack |
| AM-10 | Historical even→Thumb-tagged RTX pointers, then kernel-literal following and 11→12 table/pool relocation | Implemented; [RTX details](../architecture/rtx-task-management.md) |
| AM-11 | Trailer seek at file-size-minus-64 via native wrapper `0x200bc754`; native command pointers `0x2018dc2c/0x2018db9c/0x2018de0c`, runtime DECODE title ownership | Implemented metadata/UI addressing; not a firmware or QEMU memory-map replacement |

Evidence: upstream `rz_a1h.{c,h}`, linker/ABI files and flash tools; vector verification vector checks; semantic-map research Ghidra import/seed/table exports and GNU mode probes; loader analysis MMU and stack probes; prototype linker comparison; pinned software floating-point baseline loader/runtime literals. Analytical results are STATIC VERIFIED on inspected selections; absence of all future conflicts is INFERRED. AM-10/11 also have scoped QEMU evidence; they do not gain exhaustive hardware validation from a successful boot.
