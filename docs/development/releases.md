# Publishing container releases

The release image is `ghcr.io/damiano-cacchiarelli/torrent-web-manager`. One image index contains Linux AMD64 and ARM64 builds. Docker selects the platform when pulling. Use an exact release tag in a deployment that should upgrade on the operator's schedule. [Compose setup](../user/getting-started.md#docker-compose)

| Trigger | Required commit | Published tags |
| --- | --- | --- |
| Pull request or ordinary feature branch push | Tested checkout | Checks and a local smoke build |
| Push to `develop` | Commit on `develop` | `sha-<full-commit>` and, for the current tip, `dev` |
| Push a tag such as `v0.2.0-beta.1` | Commit reachable from `develop` | `0.2.0-beta.1` and, when newer, `beta` |
| Push to `main` | Tested checkout | Checks and a local smoke build |
| Push a tag such as `v0.2.0` | Commit reachable from `main` | `0.2.0` and, when newer, `latest` |

See the [publication workflow](../../.github/workflows/container.yml), [channel selection](../../.github/scripts/publish.py) and [release tests](../../tests/test_release.py).

## Set up GitHub

1. Enable GitHub Actions and allow the pinned GitHub and Docker actions. Merge the workflows into the branches used for releases. The account pushing workflow files needs permission to update workflows.
2. In **Settings → Rules → Rulesets**, protect `main` and `develop` with pull request review and the container checks. Create an active tag ruleset matching `v*`. Restrict creation, updates and deletion and designate the maintainers allowed to create releases. Treat workflows and the publication script as release-sensitive code during review.
3. The publish job logs in with its repository `GITHUB_TOKEN` and requests `packages: write`. If a package with this name already exists, grant this repository **Write** under the package's **Manage Actions access**. Choose the intended package visibility. Private pull clients need a GitHub account with package access and a classic PAT with `read:packages`.
4. Publish the first development build by pushing a reviewed change to `develop`. Check the Actions run, package visibility, and platform list in GHCR.

[GitHub Container Registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry) · [Repository rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)

## Cut a version

Complete the [release documentation review](documentation.md#who-does-what) before tagging the tested commit.

Use a leading `v` on Git tags and increase beta numbers within the target version. For a beta, tag the tested commit reachable from `develop`. For a stable release, tag a tested commit reachable from `main`. [Semantic Versioning](https://semver.org/)

```sh
git fetch origin --tags
git tag -a v0.2.0-beta.4 <verified-develop-commit> -m "0.2.0 beta 4"
git push origin refs/tags/v0.2.0-beta.4
```

## Publication and recovery

The tag workflow checks documentation, builds the Vue frontend, runs the Python and offline browser checks, and smoke-tests the container. After the checks pass, the publish job validates the tag and branch ancestry, builds both target platforms, and pushes the exact image tag. Beta tags also advance the `beta` alias when their version is newer. The image includes the application version and source revision in its OCI metadata.

Wait for the tag workflow to complete and inspect the published image index. For example, run `docker buildx imagetools inspect ghcr.io/damiano-cacchiarelli/torrent-web-manager:0.2.0-beta.4` and confirm Linux AMD64 and ARM64 are present. Publish the corresponding GitHub release from that tag with the exact container reference and change summary. Mark a beta as a prerelease.

Set the GitHub release title using the product name and the version from the Git tag.

| Release type | Title format | Example |
| --- | --- | --- |
| Beta prerelease | `Torrent Web Manager <major>.<minor>.<patch> beta <number>` | `Torrent Web Manager 0.2.0 beta 4` |
| Stable release | `Torrent Web Manager <major>.<minor>.<patch>` | `Torrent Web Manager 0.2.0` |

Retry a failed publication job after a transient problem. A retry for an already published version reuses the image for that revision. Create a new tag for a different commit.
