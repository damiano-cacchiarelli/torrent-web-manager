# Test a change before merging

[Milestone workflow](development-workflow.md#4-validate-before-merging) · [Testing](testing.md) · [Image channels](releases.md) · [Security](../../SECURITY.md)

| What to verify | Image available today |
| --- | --- |
| A trusted PR before integration | Build its exact head locally as shown below. CI builds a temporary smoke image on its runner. |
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

## Planned PR image automation

The current [publication workflow](../../.github/workflows/container.yml) publishes development and release images only. The following requirements describe a future workflow. Use the local build above until it is deployed.

| Event | Desired behavior |
| --- | --- |
| Trusted same-repository PR into `develop` opens, including a draft, or reopens | After checks pass, publish `pr-<number>` for Linux AMD64 and ARM64. Include the head SHA in the OCI revision and the PR number and short SHA in the displayed version. |
| Head changes | Rebuild and update the same tag. Check that the PR is still open at that head before promoting it. |
| Checks or build fail | Keep the last successful image and report the failed revision. |
| PR merges or closes without merging | Cancel outstanding work and retire only that PR's preview. Reopening triggers a fresh build. |

Keep registry write credentials out of untrusted builds. Track preview ownership and digests before removing obsolete versions. Preserve shared indexes, platform manifests and every development, beta and stable tag. Skip deletion when ownership is uncertain.
