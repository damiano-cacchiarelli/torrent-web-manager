# S28 Pull request image cleanup

## Goal

Retire only owned preview versions on replacement or closure.

## Implementation tasks

- [x] Serialize changes per PR and handle closure with or without a merge.
- [x] Verify ownership and tags immediately before requesting a package version deletion.
- [x] Test replacement, closure, reopening, stale builds and protected images. Document recovery.

## Implementation record

- **Changed files** — The [workflow](../../../.github/workflows/container.yml) handles `closed` even when the build is skipped. The [controller](../../../.github/scripts/preview.py) enumerates versions before deletion and checks the live PR, OCI annotations, digest and complete tag set. The [preview guide](../../development/preview-environments.md#cleanup) covers registry and local cleanup.
- **Decisions** — Delete only a verified preview index by version ID. Preserve shared tags and untagged platform manifests. Stop on inconsistent metadata. Reopened PRs are checked again before deletion.
- **Validation** — Nine [preview tests](../../../tests/test_preview.py) passed, including simulated GitHub version and tag changes before the deletion request. No live GHCR data was deleted.
- **Limitations** — Verify package Admin access for the repository token and confirm tag removal on the first eligible PR closure. If the event was missed or access denied, use the documented recovery procedure.
- **Next action** — S31 records the retention policy and review duties.

### Work history

- 2026-12-20 — Added guarded deletion on replacement and closure.
