# Outstanding investigations

- Catalog: complete reliable standalone 15-row/14-app, stock/sentinel and register-preservation tests. The implemented fix remains scoped to allocated indices.
- Cache: intermediate DSB proposal needs a new reviewed implementation/baseline and reload stress; conditional framebuffer outer-cache work needs actual RZ/A1H bus/L2 routing, AUX/revision and coherency evidence. QEMU cannot prove the effect.
- Loader: query signature, allocation/read protocol and whole-system memory collision risks remain scoped audit concerns.
- Runtime: investigate wrong hardware RTC conversion, occasional `ICAP_E_IO`, hung SD RPC handling, picker stale page and incomplete tuning-bar parity.
- Research: unresolved cross-model data/indirect calls, directional asymmetry and ABI/state equivalence need manual verification. Automatic TX candidates do not justify enabling TX services.
- Hardware: physical rollback, external recovery, flash interruption, repeated lifecycle/SD-fault/TX-interlock stress, multi-unit coverage and long-duration stability remain NOT TESTED.
- Performance: characterize acquisition gaps, delivery rate and preemption physically; single-channel zero overruns does not settle every audio discontinuity question. FPU work is separate and pending its own validation.

No release dates or general hardware-readiness promises follow from these investigations. [Roadmap](../../ROADMAP.md).
