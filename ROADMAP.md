# Roadmap

These are areas for further work, not release dates or commitments.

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
