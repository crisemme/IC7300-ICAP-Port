# Outstanding investigations

- Catalog: complete reliable standalone 15-row/14-app, stock/sentinel and register-preservation tests. The implemented fix remains scoped to allocated indices.
- Cache: v1.0 implements the intermediate DSB; physical reload stress remains open; conditional framebuffer outer-cache work needs actual RZ/A1H bus/L2 routing, AUX/revision and coherency evidence. QEMU cannot prove the effect.
- Loader: query signature, allocation/read protocol and whole-system memory collision risks remain scoped audit concerns.
- Runtime: investigate hung SD RPC handling and incomplete tuning-bar parity. The earlier `ICAP_E_IO` and stale picker-page observations need confirmation against v1.0.
- Research: unresolved cross-model data/indirect calls, directional asymmetry and ABI/state equivalence need manual verification. Automatic TX candidates do not justify enabling TX services.
- Hardware: physical rollback, external recovery, flash interruption, repeated lifecycle/SD-fault/TX-interlock stress, multi-unit coverage and long-duration stability remain NOT TESTED.
- Performance: characterize acquisition gaps, delivery rate and preemption physically; zero observed audio loss does not settle every audio discontinuity question. Extend the hardware-accelerated benchmark with context stress, additional workloads and longer runs.

No release dates or general hardware-readiness promises follow from these investigations. [Roadmap](../../ROADMAP.md).
