# Publishing container releases

The release image is `ghcr.io/damiano-cacchiarelli/torrent-web-manager`. One image index contains Linux AMD64 and ARM64 builds. Docker selects the platform when pulling. Use an exact release tag in a deployment that should upgrade on the operator's schedule. [Compose setup](../../README.md#run-with-docker-compose)

| Trigger | Required commit | Published tags |
| --- | --- | --- |
| Pull request or ordinary feature branch push | Tested checkout | Checks and a local smoke build |
| Push to `develop` | Commit on `develop` | `sha-<full-commit>` and, for the current tip, `dev` |
| Push a tag such as `v0.2.0-beta.1` | Commit reachable from `develop` | `0.2.0-beta.1` and, when newer, `beta` |
| Push to `main` | Tested checkout | Checks and a local smoke build |
| Push a tag such as `v0.2.0` | Commit reachable from `main` | `0.2.0` and, when newer, `latest` |

## Set up GitHub

1. Enable GitHub Actions and allow the pinned GitHub and Docker actions. Merge the workflows into the branches used for releases. The account pushing workflow files needs permission to update workflows.
2. In **Settings → Rules → Rulesets**, protect `main` and `develop` with pull request review and the container checks. Create an active tag ruleset matching `v*`. Restrict creation, updates and deletion and designate the maintainers allowed to create releases. Treat workflows and the publication script as release-sensitive code during review.
3. The publish job logs in with its repository `GITHUB_TOKEN` and requests `packages: write`. If a package with this name already exists, grant this repository **Write** under the package's **Manage Actions access**. Choose the intended package visibility. Private pull clients need a GitHub account with package access and a classic PAT with `read:packages`.
4. Publish the first development build by pushing a reviewed change to `develop`. Check the Actions run, package visibility and platform list in GHCR before using it on another host.

[GitHub Container Registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry) · [Repository rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)

## Cut a version

Use `MAJOR.MINOR.PATCH` with a leading `v` on the Git tag. Increment PATCH for a compatible fix, MINOR for a compatible feature and MAJOR for an incompatible public interface change once the project is at 1.0. During the initial 0.x series, document compatibility changes in the release notes. Beta numbers increase within the target release, for example `v0.2.0-beta.1`, `v0.2.0-beta.2`, then `v0.2.0`. [Semantic Versioning](https://semver.org/)

For a beta, fetch the branches and tag the chosen tested commit. The following example selects the current remote development tip.

```sh
git fetch origin --tags
git tag -a v0.2.0-beta.1 origin/develop -m "0.2.0 beta 1"
git push origin refs/tags/v0.2.0-beta.1
```

For the stable release, merge the approved changes into `main`, fetch again, then tag the chosen main commit.

```sh
git fetch origin --tags
git tag -a v0.2.0 origin/main -m "Release 0.2.0"
git push origin refs/tags/v0.2.0
```

## Publication and recovery

The reusable checks run the Python suite, JavaScript syntax checks and a Linux container smoke test. Only a successful checks job enables publication. The publish job validates the full tag format and branch ancestry, then builds the image with Buildx. The Git tag supplies the application version. Both the multi-platform index and its images carry the version, source and Git revision in OCI metadata.

Publication jobs share a queue. Each builds the exact tag first and then copies that image index to its eligible channel. A retry for the same version and revision reuses the published image. A conflicting revision fails. A late stable or beta run compares versions numerically against the published channel before moving it. This allows a patch for an older release line without rolling back `latest`. Re-run a failed Actions job after fixing a transient registry problem. For a code change, create a new version.

Inspect the published platforms and digest with `docker buildx imagetools inspect ghcr.io/damiano-cacchiarelli/torrent-web-manager:0.2.0`. Compare the OCI revision with the release commit and the running service's `/api/version` with the selected release. For a deployment pinned to exact registry contents, use the index digest in its Compose image reference.
