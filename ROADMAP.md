# Roadmap

## Engineering publication

E0–E4 are complete. The [v1.0 release](https://github.com/crisemme/IC7300-ICAP-Port/releases/tag/v1.0) is the frozen firmware baseline.

| Phase | Published material |
| --- | --- |
| E0 | v1.0 release assets and consolidated documentation |
| E1 | [Browsable v1.0 implementation](source/v1.0/SOURCE_TREE.md) |
| E2A and E2B | [Firmware verification, diagnostics and historical engineering tools](tools/README.md) |
| E3 | [Pinned QEMU environment and regression harness](tools/emulator/README.md) |
| E4 | [Standalone fwmatch v0.1.0](https://github.com/crisemme/fwmatch/releases/tag/v0.1.0) |

## Further work

The following investigations have no scheduled release dates.

| Workstream | Next evidence or engineering need |
| --- | --- |
| Independent Homebrew corrections | Complete catalog runtime matrix; validate the v1.0 cache-ordering correction under physical reload stress |
| Outstanding Homebrew research | Real bus/L2 routing, conditional framebuffer coherency, loader query/read/allocation concerns |
| ICAP runtime | Exercise SD fault and lifecycle stress, improve native UI parity and service capability reporting |
| Additional applications | Inventory required services and source licenses; use manifest workflow and per-app evidence records |
| Hardware validation | Individually cover launch/mode/pitch/interlock cases, lifecycle/SD stress, physical rollback/external recovery and sustained operation |
| Release and reproducibility | Extend host coverage for the standalone generator and prototype local-only browser generation |
| Hardware acceleration | Extend demonstrated VFP decoding with scheduler-context stress, additional application workloads, longer operation and multi-radio measurements |

Maintain independent Homebrew corrections separately from platform/application changes. Extend [existing architecture](docs/architecture/README.md) and [application records](docs/applications/README.md) as evidence grows.
