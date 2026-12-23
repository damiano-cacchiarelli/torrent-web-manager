# Publishing container releases

The release image is `ghcr.io/damiano-cacchiarelli/torrent-web-manager`. One image index contains Linux AMD64 and ARM64 builds. Docker selects the platform when pulling. Use an exact release tag in a deployment that should upgrade on the operator's schedule. [Compose setup](../user/getting-started.md#docker-compose)

| Trigger | Required commit | Published tags |
| --- | --- | --- |
| Trusted same-repository PR targeting `develop` | Exact PR head after checks | [Temporary `pr-<number>` preview](preview-environments.md#pull-a-pr-image) |
| Other pull request or ordinary feature branch push | Tested checkout | Checks and a local smoke build |
| Push to `develop` | Commit on `develop` | `sha-<full-commit>` and, for the current tip, `dev` |
| Push a tag such as `v0.2.0-beta.1` | Commit reachable from `develop` | `0.2.0-beta.1` and, when newer, `beta` |
| Push to `main` | Tested checkout | Checks and a local smoke build |
| Push a tag such as `v0.2.0` | Commit reachable from `main` | `0.2.0` and, when newer, `latest` |

See the [publication workflow](../../.github/workflows/container.yml), [channel selection](../../.github/scripts/publish.py) and [release tests](../../tests/test_release.py).

## Image retention

| Image | Retention and removal |
| --- | --- |
| Stable and beta versions | Keep numbered versions indefinitely for rollback and verification. Only the release workflow advances `latest` and `beta`. |
| Development | Keep `dev` and every `sha-<full-commit>` for reproducible integration tests. Review storage during the [quarterly review](documentation.md#periodic-review). Any removal requires a separate decision and a check of deployments and rollback references. |
| Pull request | Keep the latest successful `pr-<number>` and its digest marker while open. Remove superseded preview indexes after promotion and all owned indexes on close or merge. See [cleanup and recovery](preview-environments.md#cleanup). |
| Temporary build archive | GitHub Actions retains it for one day. It contains the same untrusted application code as the PR. |
| Shared or untagged objects | Retain them. Platform manifests can be referenced by live multi-platform indexes. Never bulk-delete untagged versions or rely on age alone. |

The only automated GHCR deletion is in the [preview controller](../../.github/scripts/preview.py). It targets individual version IDs. The policy does not expire copies on users' machines.

## Release checklists

Use these checks with the [milestone workflow](development-workflow.md). Record the selected SHA, evidence, approval and remaining work in the [milestone record](../planning/templates/milestone.md). A merge into `develop` publishes development images. Each beta and stable release requires a separate authorized tag.

### Beta

- [ ] Confirm scope freeze, integrated features, resolved blockers, agreed deferrals and current [tracking records](../planning/README.md).
- [ ] Review the [documentation checklist](documentation.md#definition-of-done), screenshots, compatibility, upgrade instructions and Unreleased changes.
- [ ] Verify CI on the selected `develop` revision. Obtain the maintainer's authorization for the next unused beta number.
- [ ] [Tag the tested revision](#cut-a-version), verify publication and create a GitHub **prerelease**. Record the exact image digest and the `beta` alias for the newest beta.
- [ ] Test the pinned image against the [regression checklist](#regression-checklist). Record failures as issues in this milestone. Repeat with the next beta after fixes.

### Regression checklist

Use isolated data. For each item record the environment, result, evidence and any limitation. Escalate unverified release criteria to the maintainer.

- [ ] Test a fresh installation and an upgrade from the previous stable release with an existing configuration and task database.
- [ ] Verify connection, authentication failure, recovery and availability of tasks when qBittorrent is offline.
- [ ] Exercise the [seven workflows](../product/use-cases.md), including filtering, pagination, addition, stop, removal with files preserved, rename, location change, recheck and task persistence across restarts.
- [ ] Check desktop and phone layouts, keyboard and touch, themes and both languages. Repeat the [live walkthrough](testing.md#optional-windows-walkthrough) for compatibility or file handling changes.
- [ ] Verify [backup and restore](../user/backup-restore.md) on disposable storage and review rollback against the previous schema.
- [ ] Follow the published user procedures and compare observable results with the guides.

### Stable

- [ ] Record the maintainer's approval of the last tested beta and authorization to release the stable version. Resolve blockers and explicitly defer any remaining work.
- [ ] Finalize the [changelog](../../CHANGELOG.md), retaining an Unreleased heading. Prepare the upgrade notes and a release PR from `develop` into `main` in the same milestone.
- [ ] Compare the candidate with the approved beta. Review every difference, including dependencies, Dockerfile, Compose and CI. Allow release notes and documentation updates. If application behavior or packaging changes, test and approve another beta.
- [ ] After review, passing PR checks and authorization, merge. Verify that the resulting `main` tree matches the tested tree and that checks pass. Preserve both permanent branches.
- [ ] [Tag the verified merge commit](#cut-a-version). Verify the image and publish the GitHub release as **Latest**, with prerelease disabled.
- [ ] Confirm the release URL, reconcile issues and temporary resources, record evidence, then close the stable milestone. Verify branch contents and return to `develop` for the next cycle.

## Set up GitHub

1. Enable GitHub Actions and allow the pinned GitHub and Docker actions. Merge the workflows into the branches used for releases. The account pushing workflow files needs permission to update workflows.
2. Apply and verify the [permanent branch rules](github.md#branch-protection). Separately, under **Settings → Rules → Rulesets**, create an active tag ruleset matching `v*`. Restrict creation, updates and deletion and designate the maintainers allowed to create releases. Treat workflows and the publication script as release-sensitive code during review.
3. The publish job logs in with its repository `GITHUB_TOKEN` and requests `packages: write`. If a package with this name already exists, grant this repository **Write** under the package's **Manage Actions access**. For [PR cleanup](preview-environments.md#cleanup), verify that the repository has **Admin** access to this package. Choose the intended package visibility. Private pull clients need a GitHub account with package access and a classic PAT with `read:packages`.
4. Publish the first development build by pushing a reviewed change to `develop`. Check the Actions run, package visibility, and platform list in GHCR.

[GitHub Container Registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry) · [Repository rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)

## Cut a version

Complete the [release documentation review](documentation.md#who-does-what) before tagging the tested commit.

Use a leading `v` on Git tags and increase beta numbers within the target version. For a beta, tag the tested commit reachable from `develop`. For a stable release, tag a tested commit reachable from `main`. [Semantic Versioning](https://semver.org/)

In a POSIX shell set `commit` to the verified full SHA. Set `branch=develop` and, for example, `tag=v0.3.0-beta.1` for a beta. For stable use `branch=main` and, for example, `tag=v0.3.0`. Check the version and branch together before pushing. The push starts publication.

```sh
git fetch origin --tags &&
  git merge-base --is-ancestor "$commit" "origin/$branch" &&
  git tag -a "$tag" "$commit" -m "Torrent Web Manager $tag" &&
  git push origin "refs/tags/$tag"
```

## Publication and recovery

The tag workflow checks documentation, builds the Vue frontend, runs the Python and offline browser checks, and smoke-tests the container. After the checks pass, the publish job validates the tag and branch ancestry, builds both target platforms, and pushes the exact image tag. Beta tags also advance the `beta` alias when their version is newer. The image includes the application version and source revision in its OCI metadata.

Wait for the tag workflow to succeed. Inspect the exact version and its channel with `docker buildx imagetools inspect`. Confirm Linux AMD64 and ARM64. For the newest release in that channel the two index digests must match. Use `--raw` to verify the OCI version and revision against the tag and commit. Check `/api/version` on a disposable deployment of the pinned image.

Publish the GitHub release from the verified tag with its exact container reference, change summary, upgrade notes and links to the tagged guides. Confirm the release title and status on GitHub. If a check fails, pause publication and record the failing stage and last verified digest.

Set the GitHub release title using the product name and the version from the Git tag.

| Release type | Title format | Example |
| --- | --- | --- |
| Beta prerelease | `Torrent Web Manager <major>.<minor>.<patch> beta <number>` | `Torrent Web Manager 0.2.0 beta 4` |
| Stable release | `Torrent Web Manager <major>.<minor>.<patch>` | `Torrent Web Manager 0.2.0` |

Retry a failed publication job after a transient problem. A retry for an already published version reuses the image for that revision. Create a new tag for a different commit.
