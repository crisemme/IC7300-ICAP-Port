# Contributing

Keep contributions reviewable and tied to evidence. Identify firmware version, upstream reference, original project delta and validation scope. Preserve third-party notices and separate reusable runtime work from application-specific patches.

Use STATIC VERIFIED, QEMU VERIFIED, HARDWARE VERIFIED — OWNER REPORTED, INFERRED and NOT TESTED as defined in the [validation index](docs/validation/README.md). Historical prototypes and proposed corrections must not appear as current features. Function matches are candidates until ABI and state behavior are checked.

For documentation, update the section index and relevant architecture page, link application-specific consequences, and assign a new finding number only for a separately scoped result. Never reuse Finding 001 or break its reproduction URL. Follow the [application record structure](docs/applications/README.md) for additional ports. Add roadmap items without committing to releases.

For source candidates, state an exact base, limit the diff to one independent change, verify application in a disposable tree, preserve licensing and document untested cases. Do not include proprietary firmware, executables, extracted assets, EEPROM/flash images, private logs, credentials or engineering archives. The deny-by-default ignore policy admits the reviewed catalog patch, the exact paths listed in the [v1.0 source inventory](source/v1.0/SOURCE_TREE.md) and the [reviewed tooling paths](tools/E2_PUBLICATION_MANIFEST.md).

Check relative links, Markdown fences, attribution consistency and `git diff --check`. Publication, releases and upstream contact require a separate owner decision. This preparation remains local; no automatic commit or push is part of the workflow.
