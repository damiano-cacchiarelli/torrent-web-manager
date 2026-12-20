# S13 Container distribution and releases

## Goal

Ship versioned container images and retain task data across container upgrades.

## Implementation tasks

- [x] Package the service and persistent task storage for Docker Compose.
- [x] Gate GHCR publications on reusable checks and enforce branch, version and channel rules.
- [x] Document deployment, GitHub setup, releases and rollback.
- [x] Validate container startup, version reporting and channel selection.
- [x] Document GitHub release titles and apply the beta title format to published prereleases.

## Completion criteria

Both target platforms build, version selection is tested, and storage survives recreation. Remote publication is a separate release operation.

## Implementation record

- **Changed files** — `Dockerfile`, `.dockerignore`, `compose.yaml`, `src/config.py` and `config.yaml.example` package the service and report its build version. The two workflows under `.github/workflows/`, `.github/scripts/publish.py` and `tests/test_release.py` implement and check the release policy. The README and [release guide](../../development/releases.md) document operator and maintainer procedures.
- **Decisions** — Publish the exact version first. Promote its index to the eligible channel after comparing the published version. A serialized publication queue protects this comparison across concurrent runs.
- **Validation** — Built Linux AMD64 and ARM64 images locally with Buildx. All 18 offline tests passed inside the AMD64 image. Compose configuration validation passed. With a temporary configuration and volume, the service reported the baked beta version despite a legacy YAML version and retained a task after forced container recreation. The test stack and volume were removed. Actionlint 1.7.12 passed except for its unrecognized `queue: max` concurrency setting, which is documented in the [GitHub Actions workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#concurrency).
- **Follow-up** — Repository ruleset configuration remains a maintainer task described in the release guide.
- **Next action at completion** — Use the [release guide](../../development/releases.md) to set the next GitHub release title and verify the exact image tag and its channel after publication.

### Work history

- 2026-11-29 — Implemented the Docker deployment and GHCR release policy and verified the local build and deployment paths.
- 2026-11-29 — Push run 46269898158 and PR run 46270170863 both exited with curl error 56 on the first container readiness probe. Updated the shared checks workflow to retry transient startup errors with bounded attempts. A delayed local container returned four empty responses before ping, version and task storage all succeeded.
- 2026-11-29 — [PR #10](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/10) passed the offline and container checks and merged into `main` as `267c8add575fb361a4c48acc9fde990249b9b9a3`. The merge tree matches the tested `develop` tip. Pushed the annotated `v0.1.0` tag to start the [stable publication run](https://github.com/damiano-cacchiarelli/torrent-web-manager/actions/runs/46286175805) and prepared the GitHub release notes.
- 2026-11-29 — The stable publication run passed. Verified through the GHCR registry API that anonymous pulls can resolve `0.1.0` and `latest` to the same index, `sha256:86122cfc35109c43f907ab897ff653fc95bae66239659b7394e357f00fd6d90b`. The index identifies the merge commit and includes Linux AMD64 and ARM64. Published [v0.1.0](https://github.com/damiano-cacchiarelli/torrent-web-manager/releases/tag/v0.1.0) and verified that GitHub marks it as the latest stable release.
- 2026-12-17 — Documented the beta and stable GitHub title formats in `docs/development/releases.md`. Updated the titles of `v0.1.0-beta.2` through `v0.1.0-beta.3` and `v0.2.0-beta.3` through `v0.2.0-beta.7`. Verified through the GitHub Releases API that all 11 published prereleases follow the convention and that release tags, notes, asset IDs, and prerelease status were preserved. [GitHub releases](https://github.com/damiano-cacchiarelli/torrent-web-manager/releases)
- 2026-12-20 — Prepared the stable 0.2.0 entry in `CHANGELOG.md` on top of [the verified develop build](https://github.com/damiano-cacchiarelli/torrent-web-manager/actions/runs/50658257225). Compared with v0.2.0-beta.11, the application source is unchanged. All 36 Python tests and the documentation checks passed. Compose resolved the pinned image to `ghcr.io/damiano-cacchiarelli/torrent-web-manager:0.2.0`. Verify the release merge, tag the tested commit on `main`, then confirm the index and stable channel before publishing the GitHub release.
