# S13 Container distribution and releases

## Checklist

- [x] Package the service and persistent task storage for Docker Compose.
- [x] Gate GHCR publications on reusable checks and enforce branch, version and channel rules.
- [x] Document deployment, GitHub setup, releases and rollback.
- [x] Validate container startup, version reporting and channel selection.

## Implementation record

- **Changed files** — `Dockerfile`, `.dockerignore`, `compose.yaml`, `src/config.py` and `config.yaml.example` package the service and report its build version. The two workflows under `.github/workflows/`, `.github/scripts/publish.py` and `tests/test_release.py` implement and check the release policy. The README and [release guide](../releases.md) document operator and maintainer procedures.
- **Decisions** — Publish the exact version first. Promote its index to the eligible channel after comparing the published version. A serialized publication queue protects this comparison across concurrent runs.
- **Validation** — Built Linux AMD64 and ARM64 images locally with Buildx. All 18 offline tests passed inside the AMD64 image. Compose configuration validation passed. With a temporary configuration and volume, the service reported the baked beta version despite a legacy YAML version and retained a task after forced container recreation. The test stack and volume were removed. Actionlint 1.7.12 passed except for its unrecognized `queue: max` concurrency setting, which is documented in the [GitHub Actions workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#concurrency).
- **Follow-up** — Remote package permissions, rulesets and publication require the target GitHub repository.
- **Next action** — Apply the repository rules in the release guide and verify the first GHCR development package after merging to `develop`.

### Work history

- 2026-11-29 — Implemented the Docker deployment and GHCR release policy and verified the local build and deployment paths.
- 2026-11-29 — Push run 46269898158 and PR run 46270170863 both exited with curl error 56 on the first container readiness probe. Updated the shared checks workflow to retry transient startup errors with bounded attempts. A delayed local container returned four empty responses before ping, version and task storage all succeeded.
