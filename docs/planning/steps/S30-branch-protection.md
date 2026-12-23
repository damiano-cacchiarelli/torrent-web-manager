# S30 Permanent branch protection

## Goal

Require pull requests, resolved discussions and CI on both permanent branches.

## Implementation tasks

- [x] Identify the required check and prepare one ruleset for both permanent branches.
- [x] Apply it and verify effective protection on both branches.

## Implementation record

- **Changed files** — The [ruleset](../../../.github/branch-rules.json), [setup script](../../../.github/scripts/setup_github.py) and [setup guide](../../development/github.md#branch-protection) cover PRs, CI, resolved discussions, deletion and force pushes.
- **Decisions** — A single repository collaborator was visible. Require zero additional reviewers to permit the maintainer's own PRs. Keep functional acceptance and merge authorization explicit.
- **CI identity** — The check runs API for [PR #34](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/34) at `e759a35` confirmed [checks / test](https://github.com/damiano-cacchiarelli/torrent-web-manager/actions/runs/50659901872/job/156320137631) from GitHub Actions app 15368.
- **Result** — Ran `python .github/scripts/setup_github.py branches` as a repository administrator. A second run verified the same [ruleset 30360377](https://github.com/damiano-cacchiarelli/torrent-web-manager/rules/30360377). REST returned active enforcement for exactly `refs/heads/main` and `refs/heads/develop`, no exclusions, no bypass actors and `current_user_can_bypass: never`.
- **Effective rules** — Both branch endpoints returned `protected: true`. The [main](https://api.github.com/repos/damiano-cacchiarelli/torrent-web-manager/rules/branches/main) and [develop](https://api.github.com/repos/damiano-cacchiarelli/torrent-web-manager/rules/branches/develop) rules require a PR, resolved review threads and `checks / test` from app 15368. Both prohibit deletion and non-fast-forward pushes. Both require zero approvals, with no required reviewers, code owner review or last-push approval.
- **Validation** — All 51 unit tests passed, including the [offline ruleset tests](../../../tests/test_github_setup.py). Documentation structure and impact checks passed. Verification used read-only API calls after setup. No merge, force push or branch deletion was attempted.
- **Next action** — Confirm the required check in the next authorized PR. Revisit the approval count if another maintainer joins. No further setup is scheduled.

### Work history

- 2026-12-20 — Prepared the ruleset in `f097749`. GitHub returned HTTP 403 because the cloud integration lacked administration write access.
- 2026-12-23 — Applied and verified ruleset 30360377 on both branches. Updated the setup guide in `9aff896` and recorded completion in the [tracker](../tracker.json).
