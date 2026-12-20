# S29 GitHub Projects board

## Goal

Track issues through the six milestone states.

## Implementation tasks

- [x] Provide a repeatable board setup with six Status columns and open issues.
- [ ] Create and verify the linked board under the repository owner's account.

## Implementation record

- **Changed files** — The [setup script](../../../.github/scripts/setup_github.py) configures GitHub Projects. The [setup guide](../../development/github.md#milestone-board) and [workflow](../../development/development-workflow.md#2-make-each-issue-testable) define transitions and ownership.
- **Validation** — No linked projects were visible. Open issues were #13, #14 and #33. Checked GraphQL field and mutation shapes against the live schema. [Offline tests](../../../tests/test_github_setup.py) verify creation, repeat runs and preservation of existing work.
- **Blocker** — GitHub rejected `createProjectV2` with `Resource not accessible by integration`. No project was created or issue changed.
- **Next action** — Run `python .github/scripts/setup_github.py board` with an authorized project owner login. Verify the six columns, issue cards and repository link, then record the URL and close S29. S30 is independent.

### Work history

- 2026-12-20 — Prepared the setup and confirmed the permission failure.
