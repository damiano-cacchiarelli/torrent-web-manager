# S29 GitHub Projects board

## Goal

Track issues through the six milestone states.

## Implementation tasks

- [x] Provide a repeatable board setup with six Status columns and open issues.
- [x] Create and verify the linked board under the repository owner's account.

## Implementation record

- **Changed files** — The [setup script](../../../.github/scripts/setup_github.py) configures GitHub Projects. The [setup guide](../../development/github.md#milestone-board) and [workflow](../../development/development-workflow.md#2-make-each-issue-testable) define transitions and ownership.
- **Result** — [Torrent Web Manager](https://github.com/users/damiano-cacchiarelli/projects/1) is linked to `damiano-cacchiarelli/torrent-web-manager`. Open the [Milestone board](https://github.com/users/damiano-cacchiarelli/projects/1/views/2) for the six columns. The original table remains available.
- **Implementation** — The first owner run created the project and configured Status. Python then rejected the view's `name` argument because the mutation helper used the same parameter name. Making the helper arguments positional-only allowed the command to resume on the same project. The [offline tests](../../../tests/test_github_setup.py) now check the call signature and reject a board grouped by another field.
- **Validation** — Ran `python .github/scripts/setup_github.py board` twice after the fix with the owner's `project` scope. GraphQL confirmed the repository link in both directions. View 2 had `BOARD_LAYOUT`, no filter and the Status field ID in `verticalGroupByFields`. Its options were Backlog, Ready, In Progress, In Review, In Testing and Done in that order. The three open issues (#13, #14 and #33) each matched one unarchived Backlog card after the repeat run.
- **Local checks** — All 51 unit tests, `pip check`, the Vue build, the offline Chrome walkthrough, `check_docs.py` and `docs_impact.py` (working tree and `origin/develop`) passed.
- **Next action** — Add new issues during triage or rerun the setup command. No further setup is scheduled.

### Work history

- 2026-12-20 — Prepared the setup in `f097749`. The cloud integration could not run `createProjectV2`.
- 2026-12-23 — Used the owner login, fixed view creation in `9aff896` and verified project 1, view 2 and all open issues. Updated the [tracker](../tracker.json).
