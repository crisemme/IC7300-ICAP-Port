# Independent Homebrew engineering

The Homebrew work stands independently of ICAP and SKIM. Jeskko's pinned loader and SDK provide the baseline; Icom owns native firmware functionality.

- [Original contributions and evidence](original-contributions.md): HB-01–13.
- [Loader architecture and audit boundaries](loader-architecture.md).
- [Catalog correction](catalog-correction.md): implemented December 10 and retained in software floating-point baseline.
- [Scoped findings](../findings/README.md) and [verification tooling](../tooling/firmware-verification.md).

v1.0 includes the catalog repair and the [instruction-cache ordering correction](../findings/003-instruction-cache-ordering.md). The project independently exercised the inherited [updater and boot-slot behavior](../validation/native-update-and-rollback.md).
