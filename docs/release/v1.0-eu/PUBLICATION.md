# Manual publication of the v1.0 documentation revision

These are instructions for the repository owner. No commands that upload, edit a release or push have been executed during preparation.

Publish to the existing `v1.0` release. Keep its title, firmware version, tag and original assets. The new `EU-docs` filenames identify revised documentation, not a new firmware release.

## 1. Review and verify locally

Review [REPORT.md](REPORT.md), [FILE_COMPARISON.md](FILE_COMPARISON.md), the updated PDF, and [GITHUB_RELEASE_NOTES.md](GITHUB_RELEASE_NOTES.md).
Compare the current GitHub release description with the saved original at `/home/crt/github/release-staging/v1.0-eu-docs-2026-12-15/reports/original-release-notes.md`. If it has changed since preparation, preserve those later changes in the proposed notes before publishing.

Use Bash with an authenticated GitHub CLI account that can edit this repository's releases. Run each step separately and stop on any error or hash mismatch.

```bash
revision_stage=/home/crt/github/release-staging/v1.0-eu-docs-2026-12-15
revision_repo=/home/crt/github/IC7300-ICAP-Port
cd "$revision_stage/artifacts"
sha256sum -c IC7300-ICAP-Port-v1.0-EU-docs-SHA256SUMS
sha256sum IC7300-ICAP-Port-v1.0-EU-docs-SHA256SUMS
```

The first command must report OK for both ZIPs and the PDF. The checksum list itself must hash to:

```text
f7a33a0792250c9221f0cbd127cfcdc7bafae35559d659ebff716570ce8541c9
```

Keep the original artifacts and the pre-build inventory at their existing paths. Keep the staging reports as the record of this documentation revision.

## 2. Upload the four uniquely named assets

Upload all four staged files to the existing release. Do not select the original filenames or rename these files during upload. Do not use `--clobber`; [GitHub CLI documents that it deletes existing assets before replacing them](https://cli.github.com/manual/gh_release_upload). If an `EU-docs` name already exists, stop and compare its identity instead of overwriting it.

```bash
gh release upload v1.0 \
  "$revision_stage/artifacts/IC7300-ICAP-Port-v1.0-EU-docs.zip" \
  "$revision_stage/artifacts/IC7300-ICAP-Port-v1.0-source-EU-docs.zip" \
  "$revision_stage/artifacts/IC7300-ICAP-Port-v1.0-User-Manual-EU-docs.pdf" \
  "$revision_stage/artifacts/IC7300-ICAP-Port-v1.0-EU-docs-SHA256SUMS" \
  --repo crisemme/IC7300-ICAP-Port
```

This adds assets without replacing the original ZIPs, PDF or checksum list. Do not create a release or recreate/move the `v1.0` tag.

## 3. Verify the uploaded files

Download the new assets into a fresh directory, then check their identities. The [download command supports filename patterns and a destination directory](https://cli.github.com/manual/gh_release_download).

```bash
revision_download=$(mktemp -d /tmp/icap-eu-docs-download.XXXXXX)
gh release download v1.0 \
  --repo crisemme/IC7300-ICAP-Port \
  --pattern '*EU-docs*' \
  --dir "$revision_download"
```

After the download succeeds:

```bash
cd "$revision_download"
sha256sum -c IC7300-ICAP-Port-v1.0-EU-docs-SHA256SUMS
cmp IC7300-ICAP-Port-v1.0-EU-docs-SHA256SUMS \
  "$revision_stage/artifacts/IC7300-ICAP-Port-v1.0-EU-docs-SHA256SUMS"
```

The three artifact checks must report OK and `cmp` must exit successfully. Confirm that all original assets remain listed on the release.

## 4. Publish the proposed description

Publish only the proposed description to the existing release. This uses the documented [`--notes-file` option](https://cli.github.com/manual/gh_release_edit), and does not change the tag, title or release status.

```bash
gh release edit v1.0 \
  --repo crisemme/IC7300-ICAP-Port \
  --notes-file "$revision_repo/docs/release/v1.0-eu/GITHUB_RELEASE_NOTES.md"
```

Open <https://github.com/crisemme/IC7300-ICAP-Port/releases/tag/v1.0>. Confirm that the IMPORTANT regional warning appears before installation instructions, the revised asset table names the four `EU-docs` files, all previous safety caveats remain, and the original asset table is clearly historical. Open the uploaded PDF and verify its warning on page 2.

## 5. Push the reviewed repository commit manually

Only after the revised assets and description are available should the owner push the reviewed local documentation commit to `main`. The repository's updated download links point to the new asset filenames and otherwise return 404 until upload.

From the repository, inspect the final commit and status, then push the branch:

```bash
cd "$revision_repo"
git show --stat HEAD
git status --short
git push origin main
```

Do not push tags or force-push. Check the README and installation download links after the push. Historical assets and the original checksum list remain unchanged; the new checksum list applies only to the uniquely named documentation-revised assets.
