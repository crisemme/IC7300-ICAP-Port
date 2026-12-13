# Engineering tools

Original project tooling complements inherited Homebrew and SQ6EMM tools:

- [Semantic matching](firmware-semantic-matching.md): cross-model function/data candidates.
- [Firmware verification](firmware-verification.md): scoped binary provenance and preflight.
- [Diagnostics](diagnostics.md): SKDIAG, XFPU and historical controller evidence.
- [QEMU infrastructure](qemu-test-infrastructure.md): original scenarios against inherited models.

The [v1.0 developer ZIP](../porting/README.md) contains the loader, SDK, runtime, application builder, examples and SKIM port. The [same release implementation](../../source/v1.0/SOURCE_TREE.md) and [standalone catalog patch](../../patches/homebrew/catalog-index/README.md) are browsable in Git.

The [engineering source index](../../tools/README.md) links to the standalone verifier, SKDIAG, XFPU, the historical Checkpoint 5B checker and synthetic tests. The original matcher, catalog and updater controllers, full emulator regression harness and pinned QEMU reproduction recipe remain unpublished. Firmware corpora stay local.
