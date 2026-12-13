# SKDIAG and XFPU diagnostic applications

The source and manifests below belong to the engineering worktree used for v1.0. These apps were engineering probes and were outside the released SD application bundle.

- [SKDIAG](skdiag/skdiag.c) measures the audio read loop, then adds unmodified SKIM CW decoding. It logs delivery, read gaps, overruns, gap fill, decoder time and decoded characters. The [diagnostic evidence](../../docs/tooling/diagnostics.md#skdiag-throughput-probe) records the historical QEMU smoke run. There is no physical SKDIAG result in the reviewed record.
- [XFPU](xfpu/xfpu.c) checks d0–d15, FPSCR and repeated floating-point results across task preemption. The frozen v1.0 emulator regression recorded 11/11 for context isolation. [Emulator validation](../../docs/validation/emulator-regression.md)

## Developer build entry points

These developer commands build application probes, using Python and the reference Arm toolchain described in the [v1.0 source guide](../../source/v1.0/SOURCE_TREE.md). They do not generate a DAT. From the repository root, direct the outputs to a disposable directory outside version control.

```sh
python3 -B source/v1.0/compat/build_icap_app.py \
  tools/diagnostics/skdiag/skdiag.json --out /path/to/scratch/skdiag
python3 -B source/v1.0/compat/build_icap_app.py \
  tools/diagnostics/xfpu/xfpu.json --out /path/to/scratch/xfpu
```

SKDIAG uses the bundled, pinned EA5JLJ decoder in soft-float mode. XFPU uses the pinned ICAP header and the existing VFP manifest opt-in. The E2 preparation checked C syntax without compiling or linking binaries. The exact emulator harness, radio state setup and result extraction remain part of E3. The displayed counters and SKDIAG log layout are documented in the source.
