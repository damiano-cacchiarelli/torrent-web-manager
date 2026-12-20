# S27 Pull request images

## Goal

Build the tested PR head for two platforms and publish a verified preview.

## Implementation tasks

- [x] Run a read-only multi-platform build after checks on eligible PRs.
- [x] Validate the archive and current head before updating the alias. Keep package access separate from PR source.
- [x] Document pull, version and isolation checks and validate publication locally.

## Implementation record

- **Changed files** — The [container workflow](../../../.github/workflows/container.yml) builds the PR head for Linux AMD64 and ARM64. The [controller](../../../.github/scripts/preview.py) checks source, revision, platforms and version. The [preview guide](../../development/preview-environments.md), [release guide](../../development/releases.md) and changelog explain the behavior.
- **Decisions** — Use one moving tag per trusted PR and a digest-specific ownership tag. Keep the existing development and release jobs. Load the controller from `develop` on a fresh runner.
- **Validation** — Ran the workflow build command with a disposable scratch Dockerfile and SHA `0f3028f`. Verified both architectures, source and version. Copied the archive to a loopback registry and promoted `pr-35` with Skopeo. Both tags retained the index digest beginning `sha256:604091a00a60`. [Offline tests](../../../tests/test_preview.py) cover failures, stale heads and malformed archives.
- **Limitations** — Local publication used simulated GitHub state. The workflow needs the trusted controller on `develop`. On the first eligible PR after integration, verify the hosted job, pull the image and confirm the application version and full revision.
- **Next action** — S28 covers retirement. PR integration and release remain separate maintainer decisions.

### Work history

- 2026-12-20 — Implemented and exercised preview publication following S26.
