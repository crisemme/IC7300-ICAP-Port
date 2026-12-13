# Emulator regression architecture

The [frozen harness and reproduction recipe](../../tools/emulator/README.md) identify the source revisions, dependency versions and local fixture requirements. The results below are historical.

Project fixtures build on jeskko's existing machine models, audio stimulus, SDK tests and QMP/GDB helpers. They add scoped lifecycle, RF policy, metadata and decoder scenarios. The frozen v1.0 engineering regression records the following results for the same firmware and app binaries reconstructed during release preparation.

| Suite | v1.0 checkpoints |
| --- | --- |
| MODE cycle and native DECODE | 20/20 and 9/9 |
| Scope and live CW pitch | 9/9 and 5/5 |
| Synthetic CW and Homebrew launcher | 1/1 and 20/20 |
| RTX lifecycle and kill during outstanding I/O | 38/38 and 9/9 |
| App metadata and ABI | 7/7 and 5/5 |
| VFP context isolation | 11/11 |
| Stock, single and multiple decoder behavior | 5/5, 18/18 and 3/3 |
| Legacy app and rejected launch | 5/5 |
| DECODE clear-generation wrap | 11/11 |

Release preparation repeated MODE (20/20), DECODE UI (9/9), forced termination during I/O (9/9), and synthetic CW from the SD files in the staged v1.0 end-user archive (1/1). Additional time-bounded VFP and native lifecycle checks confirmed portions of the frozen results. Spectrum sampling varied between stock-only windows in the emulator.

The [historical software artifact record](software-floating-point-baseline.md) retains the earlier test context. Emulator coverage addresses the exercised control paths. Real cache and SD timing, physical recovery and radio throughput require hardware evidence.
