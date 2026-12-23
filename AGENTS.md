# Working in Torrent Web Manager

Follow the user's scope. Keep project documentation in English. Preserve feature, actor, use case, decision and step IDs, including when moving files. See [contribution conventions](CONTRIBUTING.md) and [documentation navigation](docs/README.md).

Keep guides aligned with the code on the current branch. Assess the [documentation impact](docs/development/documentation.md#where-to-make-changes) of each change and update affected guides alongside the implementation. Follow the same [branch and release process](docs/development/documentation.md#branches-and-releases) for both.

Run the [local checks](docs/development/documentation.md#local-checks) against the intended base when available. Follow the [definition of done](docs/development/documentation.md#definition-of-done). Record unresolved warnings or proposed exception reasons in the handoff if no PR is being prepared.

## Follow the milestone workflow

Use the [milestone workflow](docs/development/development-workflow.md) for issue work and the [release checklists](docs/development/releases.md#release-checklists) for publication. For analysis alone, report findings without changing the repository.

- Confirm the maintainer's scope and priorities. Link the issue, milestone, acceptance criteria and applicable step. Obtain design approval before implementing significant UI changes.
- For normal work, branch from `develop`. When authorized, push the branch and open a Draft PR into `develop`. Follow the workflow for production hotfixes. Provide the exact SHA, [isolated preview](docs/development/preview-environments.md), test procedure and known limitations. State which checks need the maintainer's environment.
- Record the maintainer's functional decision before marking a feature ready for review. If behavior changes, repeat affected checks and request acceptance of the revised behavior. CI success alone cannot establish approval.
- Act within the authorization already given. If a necessary decision is missing, pause that action and report the revision, evidence and decision needed. Keep functional acceptance, permission to merge and permission to release distinct. A merge into `develop` alone does not authorize a beta.
- Keep the same milestone open through beta rounds. For stable publication, verify the approved candidate, the release PR into `main`, the tag and both container platforms before recording completion.

## Start a new session

For tracked work, check the branch, base and working tree. Follow [Select and resume work](docs/planning/README.md#select-and-resume-work). Read the tracker, selected step, dependency records, applicable decisions and linked issue, milestone and PR before choosing the next action. Reconcile them with the current code. Resume at the boundary between completed activities. The maintainer coordinates any interruption within a step.

For a general request to continue, take only approved, unblocked work. If no such step exists, report blockers and proposals for a decision. A historical next action or backlog item does not authorize implementation.

## Select relevant context

- **Documentation only** — Read the affected guide and its source of truth. Run `python .github/scripts/check_docs.py`. Check changed commands or examples in isolation. A wording fix needs no new step.
- **Application changes** — Start with the [development guide](docs/development/README.md). Read the [tracker](docs/planning/tracker.json), applicable step and relevant dependency records before editing code. Compare the [use case](docs/product/use-cases.md) with the actual implementation.
- **UI** — Review the [interface guide](docs/development/ui-guide.md) and affected user workflow.
- **Backend or storage** — Check the [API](docs/development/api.md), [architecture](docs/development/architecture.md) and relevant [decisions](docs/development/decisions/README.md).
- **Release** — Read the [release guide](docs/development/releases.md) and inspect the workflows before changing publication logic.

## Record and verify

Use the [planning guide](docs/planning/README.md) for tracked changes. The tracker owns status and dependencies. Update the affected checklist and implementation record with paths, decisions, checks, results, blockers and next action. Mark a step done only with evidence. For work outside the existing plan, add or revise a step when useful.

Run the applicable [tests](docs/development/testing.md). Use disposable profiles and synthetic data for live operations. Keep credentials and personal data out of documentation, logs and screenshots.

## Finish development work

- Check `git status --short` before closing the task. Commit the intended changes, trace any remaining modified or untracked files to their source, and remove temporary files and superseded drafts. Preserve unrelated work in its existing checkout or in a recoverable Git snapshot.
- After a task merges into `develop`, verify integration and check for later commits or unrelated work before deleting its local and remote task branches and temporary checkouts. Retire only that task's [preview resources](docs/development/preview-environments.md#cleanup). Preserve `develop` and `main` across releases. Confirm a clean development checkout and report any remaining work.
