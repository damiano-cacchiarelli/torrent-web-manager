# Test a change before merging

[Milestone workflow](development-workflow.md#4-validate-before-merging) · [Testing](testing.md) · [Image channels](releases.md) · [Security](../../SECURITY.md)

| What to verify | Image to use |
| --- | --- |
| A trusted PR before integration | Use `pr-<number>` after publication or build its exact head locally. |
| An integrated change | Use the published `sha-<full-commit>` for reproducibility or `dev` for the latest successful development build. |
| A beta or stable release | Use the exact version without the leading `v`. The `beta` and `latest` aliases can move. |

## Isolate the test environment

Use Docker Compose v2 and a POSIX shell in the repository root. The [standalone preview file](../../compose.preview.yaml) uses loopback port 8001, separate credentials, a read-only configuration mount and a project-specific task volume. Always specify the preview file and a unique project name. The example uses PR 35. Replace that number throughout. For concurrent previews, use separate checkouts. If port 8001 is busy, choose a free port before startup, for example `export TWM_PREVIEW_PORT=18026`.

**A separate manager still controls whichever qBittorrent instance its YAML names.** Use a disposable client with its own profile, credentials, files and directories. Never give a preview production credentials or data. Review the code and Dockerfile before building. Run only trusted changes on this host.

For a new preview, create the ignored directory and a private environment file. If the directory exists, review it before reuse.

```sh
mkdir .preview
cp -n config.yaml.example .preview/config.yaml
(umask 077 && cp -n .env.example .preview/manager.env)
```

Set the host, port and username in `.preview/config.yaml` and replace `EXAMPLE_QBIT_SECRET` in `.preview/manager.env`. Ensure container UID 10001 can read the YAML. For offline UI and media task checks, use only `instances: []` in the YAML. In that case the torrent connection will be unconfigured.

The preview also has a dedicated `preview-logs` volume. To test [persistent diagnostics](../user/configuration.md#persistent-logs), enable the switches only in `.preview/manager.env`. Keep `/logs` mounted and recreate the preview service under the same project name to verify history. Final volume cleanup removes both preview tasks and logs.

## Pull a PR image

Once the [controller](../../.github/scripts/preview.py) is on `develop`, the [container workflow](../../.github/workflows/container.yml) builds same-repository PRs into `develop` from owners, members and collaborators, including drafts. Opening, reopening or pushing a revision triggers checks. Forks and Dependabot do not publish. Ordinary branch pushes alone do not create a preview.

Wait for the **preview** job for the current PR head. A read-only job builds that commit for Linux AMD64 and ARM64. A separate job uses the controller from `develop`, checks the OCI metadata and current PR state, then advances the alias only after staging the complete image. Failed checks or builds leave the previous alias in place. If the controller is absent or publication is unavailable, use the local build below.

For PR 35, copy the full head SHA from GitHub. Pull the tag and compare the label with that SHA before starting. The commands require access to the package. See [registry setup](releases.md#set-up-github).

```sh
export TWM_PREVIEW_IMAGE=ghcr.io/damiano-cacchiarelli/torrent-web-manager:pr-35
docker compose -p twm-pr-35 -f compose.preview.yaml pull
docker image inspect "$TWM_PREVIEW_IMAGE" --format '{{ index .Config.Labels "org.opencontainers.image.revision" }}'
```

If the revision differs, stop. Check the latest run before testing. For a match, [start the preview](#start-and-verify). The version endpoint should show `pr-35-` followed by the first 12 characters of that SHA. Repeat the pull and revision check after each push.

## Build the proposed revision

Check out the PR head and compare `git rev-parse HEAD` with the full SHA on GitHub. From that checkout, build the committed files. The archive excludes local edits and untracked credentials.

```sh
rev=$(git rev-parse HEAD)
export TWM_PREVIEW_IMAGE="twm-preview:$rev"
git archive --format=tar "$rev" | docker build \
  --build-arg APP_VERSION="preview-$rev" --build-arg REVISION="$rev" \
  -t "$TWM_PREVIEW_IMAGE" -
```

Continue only after a successful build. On a host without Docker, follow [local setup](../user/getting-started.md#local-python) in a separate checkout with test settings and a separate task database.

## Start and verify

For a local build, keep the exported image name. For an integrated or released build, export the full image name instead, for example `export TWM_PREVIEW_IMAGE=ghcr.io/damiano-cacchiarelli/torrent-web-manager:dev`, and run `docker compose -p twm-pr-35 -f compose.preview.yaml pull` before startup.

```sh
docker compose -p twm-pr-35 -f compose.preview.yaml config --quiet
docker compose -p twm-pr-35 -f compose.preview.yaml up -d
docker compose -p twm-pr-35 -f compose.preview.yaml ps
curl -fsS --retry 8 --retry-all-errors --retry-delay 1 "http://127.0.0.1:${TWM_PREVIEW_PORT:-8001}/api/version"
running=$(docker compose -p twm-pr-35 -f compose.preview.yaml ps -q preview)
docker inspect "$running" --format '{{ index .Config.Labels "org.opencontainers.image.revision" }}'
```

If startup fails, inspect `docker compose -p twm-pr-35 -f compose.preview.yaml logs preview`. For permission errors, check that UID 10001 can read the mounted YAML and application files. Building directly from the Git archive preserves readable file modes even in restrictive checkouts.

Check that the image revision matches the intended commit. A local build reports `preview-<full-commit>` through the version endpoint. Check the [installation paths](../user/getting-started.md#verify-the-installation) on the preview port. Confirm the test instance before changing any torrent.

Run the issue's acceptance scenarios. Record the PR, SHA, build identifier, environment, outcomes and reviewer decision in the PR. Redact private data. After each fix, repeat the build and startup for the new head. A previous successful build cannot validate a failed or pending revision.

## Cleanup

Keep the same project name, file and image variable. Stop the preview when testing ends or the PR closes.

```sh
docker compose -p twm-pr-35 -f compose.preview.yaml down
```

This retains the test volume for another round. After verifying the project name and that the data is disposable, use `down --volumes` for final removal. Retire the dedicated credentials and remove only the preview's local image tags and configuration when no longer needed. Registry cleanup cannot stop a container running on a tester's machine.

### GHCR cleanup and recovery

Publication and closure share a per-PR queue. Each index also has a `pr-<number>-build-<digest hex>` tag to establish ownership after the moving alias advances. A successful replacement retires superseded indexes. Closing the PR with or without a merge triggers the **preview** job again. It checks that the PR is still closed, then removes only versions whose tags, digest, source, revision, version and platforms match. Shared or unknown versions are preserved under the [retention policy](releases.md#image-retention).

Verify that the closed PR's tags disappear from the GHCR package and that `dev`, `beta` and `latest` still resolve as before. If the job fails, check **Manage Actions access** for the package. GitHub requires package **Admin** access for the repository token to delete versions. Rerun the failed job after restoring access. Never expose a personal token to the PR.

If a close event was missed, for example because of a merge conflict, use a trusted checkout of `develop` with authenticated GitHub CLI and Skopeo access to this package. Confirm that the PR is closed and no preview job for it is running. Replace 35 with the intended PR number. This command deletes matching preview versions.

```sh
GITHUB_REPOSITORY=damiano-cacchiarelli/torrent-web-manager OWNER_TYPE=User PR=35 SHA='' python .github/scripts/preview.py
```

Reopening the PR requests a new build. A local preview and its data require the separate Compose cleanup above.
