# S30 Permanent branch protection

## Goal

Require pull requests, resolved discussions and CI on both permanent branches.

## Implementation tasks

- [x] Identify the required check and prepare one ruleset for both permanent branches.
- [ ] Apply it and verify effective protection on both branches.

## Implementation record

- **Changed files** — The [ruleset](../../../.github/branch-rules.json), [setup script](../../../.github/scripts/setup_github.py) and [setup guide](../../development/github.md#branch-protection) cover PRs, CI, resolved discussions, deletion and force pushes.
- **Decisions** — A single repository collaborator was visible. Require zero additional reviewers to permit the maintainer's own PRs. Keep functional acceptance and merge authorization explicit.
- **Validation** — GitHub reported `checks / test` from Actions app 15368 on `e759a35`. [Offline tests](../../../tests/test_github_setup.py) cover application, repeat runs and missing enforcement.
- **Blocker** — GitHub rejected ruleset creation with HTTP 403 and requested `administration=write`. Effective rules were empty on both branches.
- **Next action** — Run `python .github/scripts/setup_github.py branches` with an authorized administrator login. Record the verified ruleset ID and close S30. Check the [tracker](../tracker.json) for S29.

### Work history

- 2026-12-20 — Prepared the ruleset and confirmed the permission failure.
