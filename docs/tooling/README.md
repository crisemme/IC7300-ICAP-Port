# Engineering tools

Original project tooling complements inherited Homebrew and SQ6EMM tools:

- [Semantic matching](firmware-semantic-matching.md): cross-model function/data candidates.
- [Firmware verification](firmware-verification.md): scoped binary provenance and preflight.
- [Diagnostics](diagnostics.md): SKDIAG, XFPU and historical controller evidence.
- [QEMU infrastructure](qemu-test-infrastructure.md): original scenarios against inherited models.

The [v1.0 developer ZIP](../porting/README.md) contains the loader, SDK, runtime, application builder, examples and SKIM port. The [same release implementation](../../source/v1.0/SOURCE_TREE.md) and [standalone catalog patch](../../patches/homebrew/catalog-index/README.md) are browsable in Git.

The [engineering source index](../../tools/README.md) links to the verifiers, diagnostics, historical static catalog audit, firmware-analysis tools and synthetic tests. The [QEMU environment](../../tools/emulator/README.md) includes the pinned reproduction recipe, frozen regression harness and selected dynamic controllers. [Standalone fwmatch](https://github.com/crisemme/fwmatch) includes the matcher, optional Ghidra exporters and corpus builder. Users generate firmware corpora locally.
