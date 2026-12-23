# GitHub repository configuration

[Milestone workflow](development-workflow.md) · [Registry and release setup](releases.md#set-up-github) · [Image retention](releases.md#image-retention)

The [setup script](../../.github/scripts/setup_github.py) targets `damiano-cacchiarelli/torrent-web-manager`. Committing these files does not change GitHub settings. Run each command from a trusted checkout as the repository owner using Python and an authenticated GitHub CLI. Check the [tracker](../planning/tracker.json) for outstanding setup work and GitHub for live settings.

## Milestone board

Open the [Milestone board](https://github.com/users/damiano-cacchiarelli/projects/1/views/2) in **Torrent Web Manager**. The project also has a default table view.

Use an account that can create personal projects, link the repository and edit the project. A GitHub CLI OAuth login needs the `project` scope. If needed, use `gh auth refresh -h github.com -s project` with that login. A restricted integration cannot grant itself access.

```sh
python .github/scripts/setup_github.py board
```

Open the printed project URL and select **Milestone**. The command creates a linked **Torrent Web Manager** project if missing, configures the Status field and adds a board view when none exists. It verifies that a board uses Status for its columns before adding open issues. It assigns **Backlog** to cards without a status. Repeating the command preserves assigned statuses. It stops before replacing columns on an already populated project or choosing between ambiguous matches.

Verify the link in the repository's **Projects** tab. Confirm that the board is grouped by Status with **Backlog**, **Ready**, **In Progress**, **In Review**, **In Testing** and **Done**, in that order. Check that the open issues appear once each. Follow the [entry criteria](development-workflow.md#2-make-each-issue-testable) to move cards manually. Add new issues when triaging or repeat the command. Keep milestones, priorities and approvals under maintainer control.

## Branch protection

The login needs repository administration write access. Verify that the GitHub Actions check on a recent PR is named `checks / test` before applying the [branch ruleset](../../.github/branch-rules.json).

```sh
python .github/scripts/setup_github.py branches
```

The command creates the [shared ruleset](https://github.com/damiano-cacchiarelli/torrent-web-manager/rules/30360377) if missing and reads the effective rules for `main` and `develop`. It leaves existing rulesets intact. Review any reported mismatch under **Settings → Rules → Rulesets**. To verify the active rules independently, run `gh api repos/damiano-cacchiarelli/torrent-web-manager/rules/branches/main` and repeat for `develop`.

- Prevent deletion, force pushes and direct pushes. Require a PR, resolved review discussions and the GitHub Actions check `checks / test`.
- With a single maintainer, require zero additional approving reviews so the author can merge their own PR after functional acceptance. Review this count when additional reviewers join.
- The check runs on the proposed merge. The ruleset allows a branch behind the target to avoid requiring a reverse merge into `develop` during release preparation. Review the current diff and rerun checks if the target changes.
- Functional approval and authorization to merge or publish still follow the [milestone workflow](development-workflow.md#4-validate-before-merging). The branch rules do not change tag permissions.

Confirm both branches show protection and that the next PR lists the required check. If GitHub returns `Resource not accessible by integration`, use an authorized login and repeat the corresponding command. Record the verified project URL and ruleset ID in the [planning records](../planning/README.md#update-progress). Keep administrative credentials outside CI and the repository.
