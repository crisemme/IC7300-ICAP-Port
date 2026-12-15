# v1.0 EU regional compatibility documentation revision

Prepared on 2026-12-15 from local commit `2e768f50300b1dee721154322a36ca362a32e8a8`.
This is a documentation-only revision of v1.0. No firmware version, Git tag, executable component, patch, application data or expected firmware hash changed. Nothing has been uploaded or pushed.

## Staging and preservation

Original published artifacts remain untouched at `/home/crt/github/release-staging/v1.0`.
Their SHA-256 values match GitHub's published asset digests read before rebuilding.
The original repository PDF is also retained there and in the parent Git commit.

Updated deliverables are in `/home/crt/github/release-staging/v1.0-eu-docs-2026-12-15/artifacts`.
`EU-docs` is an asset filename suffix, not a firmware version or a new release tag.
Unique publication names preserve the original release assets and their checksum list.
Archive root directory names and the bundled PDF filename remain unchanged for compatibility with the instructions.

## Documentation changes

- End-user `README.md`: inserted the exact repository IMPORTANT warning after the introduction; restricted its opening compatibility claim to EU/1.42.
- End-user `INSTALL.md`: synchronized with the repository; retained the exact warning before procedures and replaced the obsolete PDF discrepancy notice.
- End-user `WARNING.md`: inserted the exact warning before installation precautions; restricted its target statement to EU/1.42. All existing safety text remains.
- All four `docs/user/*.md` files: synchronized with the repository. README, INSTALLATION and TROUBLESHOOTING retain the exact warning; installation requires a confirmed EU radio with original Icom firmware 1.42.
- `OPERATION.md`: brought the already documented optional suggested SKIM configuration into the bundled manual. Its download link is now absolute so it works from the ZIP and PDF. No configuration file was changed or added.
- Source ZIP `README.md`: synchronized with `source/v1.0/README.md`, including the exact warning before firmware generation instructions. No source code changed.
- Repository README, installation guide, porting guide and release identity: select the documentation-revised download filenames. Removed obsolete claims that the current manual lacks the warning.
- Printable manual: regenerated with the original ReportLab renderer's fonts, styles, A4 dimensions, tables, warning panels, section numbering and running identification. Added a dedicated IMPORTANT page after the cover. The existing optional configuration note is included, with section 10.1 kept together on its own page. The manual expands from 10 to 12 pages; contents references and folios were updated. Document and firmware versions remain 1.0.
- Both package `RELEASE_MANIFEST.json` files: identical updated inventories, EU validation scope, documentation revision description and 12-page PDF identity. All firmware, source revision, compiler, patch, application and binary identity fields are unchanged.
- Both package `SHA256SUMS` files and the separate publication checksum list: regenerated for the intended documentation/metadata changes.
- Proposed release notes: [GITHUB_RELEASE_NOTES.md](GITHUB_RELEASE_NOTES.md), preserving existing release information and safety warnings, adding the exact warning near the beginning, directing users to the revised assets and retaining the original asset table for reference.

Package-specific entry documents are preserved here as [END_USER_README.md](END_USER_README.md) and [WARNING.md](WARNING.md).
Common installation/user documents are maintained at their normal repository paths.

## Artifact identities

Each pair below maps an original filename to the separate documentation-revised deliverable.

- Original: `IC7300-ICAP-Port-v1.0.zip`
  - Path: `/home/crt/github/release-staging/v1.0/IC7300-ICAP-Port-v1.0.zip`
  - SHA-256: `e50bc505ef723cbf8f08afa979dbd0c04fd11c0a8fb5cdf692f6a9aafd9a9267`
- Updated: `IC7300-ICAP-Port-v1.0-EU-docs.zip`
  - Path: `/home/crt/github/release-staging/v1.0-eu-docs-2026-12-15/artifacts/IC7300-ICAP-Port-v1.0-EU-docs.zip`
  - SHA-256: `eb05f29b20a913335d15a1b4019a4135ef83c134e58693f63c800df328778ed4`

- Original: `IC7300-ICAP-Port-v1.0-source.zip`
  - Path: `/home/crt/github/release-staging/v1.0/IC7300-ICAP-Port-v1.0-source.zip`
  - SHA-256: `4b6db20ee0a4abcda7202d121e5f09340c0ad04ee062049422db14d9638cdc90`
- Updated: `IC7300-ICAP-Port-v1.0-source-EU-docs.zip`
  - Path: `/home/crt/github/release-staging/v1.0-eu-docs-2026-12-15/artifacts/IC7300-ICAP-Port-v1.0-source-EU-docs.zip`
  - SHA-256: `dbfb84b97aafacdb91d1cfedb7977fd70bf0f7f115dc327eae334ed1f9186890`

- Original: `IC7300-ICAP-Port-v1.0-User-Manual.pdf`
  - Path: `/home/crt/github/release-staging/v1.0/IC7300-ICAP-Port-v1.0-User-Manual.pdf`
  - SHA-256: `4af7870c0db370806455cb4c0d1c781c957175782ec331a8bd5ce34a24eead97`
- Updated: `IC7300-ICAP-Port-v1.0-User-Manual-EU-docs.pdf`
  - Path: `/home/crt/github/release-staging/v1.0-eu-docs-2026-12-15/artifacts/IC7300-ICAP-Port-v1.0-User-Manual-EU-docs.pdf`
  - SHA-256: `06bcf76d22ca911e3cf501c86e1c386106915b805e65f38ee27a2cf79b600330`

- Original: `IC7300-ICAP-Port-v1.0-SHA256SUMS`
  - Path: `/home/crt/github/release-staging/v1.0/IC7300-ICAP-Port-v1.0-SHA256SUMS`
  - SHA-256: `43684d741b0ba7d7d71b4167f26ca6b52acf92b960e38b34565e177ebbde10f9`
- Updated: `IC7300-ICAP-Port-v1.0-EU-docs-SHA256SUMS`
  - Path: `/home/crt/github/release-staging/v1.0-eu-docs-2026-12-15/artifacts/IC7300-ICAP-Port-v1.0-EU-docs-SHA256SUMS`
  - SHA-256: `f7a33a0792250c9221f0cbd127cfcdc7bafae35559d659ebff716570ce8541c9`

The tracked repository PDF and the ZIP's `IC7300-ICAP-Port-v1.0-User-Manual.pdf` have the same bytes and SHA-256 as the standalone `IC7300-ICAP-Port-v1.0-User-Manual-EU-docs.pdf`.

## File-by-file comparison and regression checks

[FILE_COMPARISON.md](FILE_COMPARISON.md) records the result for every member.

- End-user ZIP: exactly 26 members retained; 16 unchanged, 8 documentation/PDF changes and 2 checksum/manifest changes.
- Source ZIP: exactly 105 members retained; 102 unchanged, 1 README change and 2 checksum/manifest changes.
- All 131 members were compared directly with their original bytes; all 118 unchanged members are byte-for-byte identical. Every changed member is explicitly allowed documentation or release inventory metadata.
- Exact member names and order retained. No added or removed files, including development files, temporary files, firmware inputs or generated firmware outputs.
- Generator scripts, loader, SKIM binary, dictionary, configuration, patches, source code, build scripts, linker scripts, manifests used by the application builder and all other executable/data components remain byte-for-byte identical.
- Both ZIP CRC checks pass. Both internal checksum lists, the external checksum list, and every entry of both cross-package manifest inventories were independently checked against the final artifacts.
- Existing safety caveats and all SHA-256 literals in modified Markdown were checked against the originals. Exact regional warning text was checked in every applicable entry point.
- Bundled user Markdown and INSTALL match the repository exactly. Source README matches the repository exactly.
- All four original release artifacts still match the recorded pre-build baseline.

Expected input firmware SHA-256 remains:

```text
8cf5324a126f105cd2307c30b191b9dd8183f86b2c8bf229e61bf9a6a8c32f32
```

Expected generated firmware SHA-256 remains:

```text
5ea3e60a571fde4a8f0c7be3780411cd411b9433481011935f1ad1183ea10314
```

The mandatory fail-closed input gate verified in the parent commit is unchanged. No generator was invoked to produce firmware during this documentation revision.

## PDF validation

- All 12 A4 pages rendered successfully. Visual review covered the page montage and full-size compatibility, supported-equipment, configuration and checksum pages; no clipped or missing content was observed.
- All 248 source paragraph/table-cell instances and 18 command/diagram lines were found in extracted PDF text.
- The complete compatibility title and all four exact warning paragraphs appear on page 2, before generation/installation instructions.
- All 13 section/appendix contents references and all 12 running footers/folios were checked.
- Every text bounding box lies within the checked page margins; all original PDF firmware/component hashes are preserved.
- Embedded DejaVu Sans, DejaVu Sans Bold and DejaVu Sans Mono fonts match the original manual's font families.
- Repository, standalone and bundled PDF bytes are identical.

## Evidence and remaining publication work

Machine-readable records, rendered pages and the packaging/rendering helpers are retained outside the distributions at:

`/home/crt/github/release-staging/v1.0-eu-docs-2026-12-15`

Key evidence under `reports/`: `baseline-inventory.json`, `published-release.json`, `original-release-notes.md`, `file-by-file-comparison.json`, `new-artifact-identities.json`, `publication-name-map.json`, `integrity-validation.txt`, `pdf-validation.txt`, `manual-raw.txt`, `manual-layout.txt`, `manual-bbox.html`, and `page-01.png` through `page-12.png`.
The renderer and comparison helpers are under `work/`; no helper or report entered either ZIP.

No unexpected non-documentation difference remains. Regional variants outside EU are still unvalidated; a firmware file hash cannot establish physical radio compatibility. Physical rollback and recovery limitations remain unchanged.

GitHub still serves the original assets and release notes. The new download URLs will not work until the owner uploads the staged assets. Publish the revised assets and notes before pushing the repository commit. Original assets must remain available as historical artifacts, clearly superseded by the revised documentation in the release notes.

Publication must add the new ZIPs, PDF and checksum list; it must not replace the original checksums, modify expected firmware hashes, or recreate the `v1.0` tag. The new package manifests and checksums already reflect the documentation revision. Keep old private release-preparation reports as historical evidence rather than overwriting them.

Follow [PUBLICATION.md](PUBLICATION.md) for the exact manual steps.
