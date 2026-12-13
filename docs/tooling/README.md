# Engineering tools

Original project tooling complements inherited Homebrew and SQ6EMM tools:

- [Semantic matching](firmware-semantic-matching.md): cross-model function/data candidates.
- [Firmware verification](firmware-verification.md): scoped binary provenance and preflight.
- [Diagnostics](diagnostics.md): independent static/dynamic controllers and SKDIAG.
- [QEMU infrastructure](qemu-test-infrastructure.md): original scenarios against inherited models.

The [v1.0 developer ZIP](../porting/README.md) contains the loader, SDK, runtime, application builder, examples and SKIM port. The [same release implementation](../../source/v1.0/SOURCE_TREE.md) and [standalone catalog patch](../../patches/homebrew/catalog-index/README.md) are browsable in Git.

The original matcher, independent verifier, diagnostic controllers, regression harness and pinned emulator reproduction recipe remain unpublished. The pages above document their scope, evidence and dependencies. Firmware corpora stay local.
