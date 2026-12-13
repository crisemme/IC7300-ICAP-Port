# Static and dynamic diagnostics

Original controllers supplemented upstream SDK smoke tests, QMP and GDB helpers. Loader analysis scripts decoded the helper and five consumer callers, asserted alias arithmetic, inspected registers/stack and probed MMU/marker state. Standalone catalog correction prepared fixtures for fifteen rows and fourteen apps and used bounded headless transports with pipe/QMP and GDB/MI orchestration.

The intended assertion matrix was broader than execution coverage. Three standalone catalog correction attempts stopped before flag checks or with debugger/controller errors; boot, branch/thunk loading and SD entry were reached, but full per-row execution remains incomplete. The [static reproducer](../findings/001-reproduction.md) is publicly executable with separately obtained firmware; the [historical dynamic catalog controllers](../../tools/emulator/controllers/catalog/) preserve the attempted runs. The [historical static catalog audit](../../tools/catalog/README.md) operates on separately supplied local inputs.

Later diagnostic scripts inspected decoder picker/launch state, traced 2,827 sector DMA setups, recorded updater flash writes and compared marker-only images. Their model IDs and ABI fields place them after the early audit; they are not evidence of an earlier guest-memory remap.

## SKDIAG throughput probe

[SKDIAG](../../tools/diagnostics/README.md#skdiag-and-xfpu-diagnostic-applications) (`f5c5caa92bb75871881db6fcffb985bda4c1bfcf`) is a diagnostic introduced after the initial software baseline and present in the v1.0 engineering sources. It measures the read loop for 30 seconds, then adds unmodified upstream `cwdec.c` for 90 seconds. It records sample delivery, read gaps, overruns, gap-fill count, processing time and decoded characters, alongside an arithmetic benchmark. Generation-to-native-display latency was outside its scope.

In the historical QEMU smoke test, both phases ran. Phase B reported 14% load, a 4 ms longest block, a 9 ms maximum read gap, zero overruns and 517 characters with the test stimulus. Physical SKDIAG operation remains unverified. These results belong to the diagnostic. Physical SKIM data is in the [hardware benchmark](../validation/hardware-vfp-benchmark.md).

## Runtime fixtures

[XFPU source and manifest](../../tools/diagnostics/README.md) accompany the frozen [VFP context isolation result](../validation/emulator-regression.md). The [QEMU harness](../../tools/emulator/README.md) provides the emulator scenarios and local input requirements.

Generic TICK/WORK/XDEC/XFIO/XKIO fixtures isolate runtime concerns rather than modifying SKIM to test everything. Historical tool errors are preserved as limits, not reclassified as product failures or passing assertions.
