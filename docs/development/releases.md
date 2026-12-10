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
4. P…2186 tokens truncated… S07 | S01, S03, S04, S12 |
| F-07 / UC-07 media tasks | A-01 | S10, S11, S14 | S03, S04, S12, S15 |

## Verification approach

Use isolated adapter responses for error and state sequences, FastAPI boundary checks for route behavior, and browser walkthroughs for user flows. Exercise file and location operations against disposable torrent data on a test qBittorrent instance. The tests added during implementation should cover the specific regressions and failure modes listed in each step.

Verification covers empty data, upstream failures, stale responses, duplicate submissions, missing torrents, partial completion, and persisted data after restart. Record the exact supported Python, qBittorrent, Web API, and wrapper versions in S01 and repeat the integrated workflows against that combination in S12.

## Completion criteria

- Each of the seven use cases has passing acceptance evidence through its normal browser entry point.
- Configuration and upstream failures are visible, and accepted asynchronous requests have distinguishable progress and outcomes.
- File and folder operations are performed by qBittorrent, and renamed or reused complete data can still be located for seeding.
- Media tasks retain saved values across page reloads and service restarts and remain available while qBittorrent is offline.
- A clean installation can run the single FastAPI service using the documented commands and configuration.
- Tracker statuses, step records, technical decisions, and product documentation agree with the delivered behavior.

Multiple-instance management, additional torrent clients, bulk actions, external metadata, and automation are recorded as potential extensions in the wiki. Add development steps when those capabilities enter the requested scope. [Potential extensions](../wiki/features.md#potential-extensions)
