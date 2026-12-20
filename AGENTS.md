# Working in Torrent Web Manager

Follow the user's scope. Keep project documentation in English. Preserve feature, actor, use case, decision and step IDs, including when moving files. See [contribution conventions](CONTRIBUTING.md) and [documentation navigation](docs/README.md).

Keep guides aligned with the code on the current branch. Assess the [documentation impact](docs/development/documentation.md#where-to-make-changes) of each change and update affected guides alongside the implementation. Follow the same [branch and release process](docs/development/documentation.md#branches-and-releases) for both.

Run the [local checks](docs/development/documentation.md#local-checks) against the intended base when available. Follow the [definition of done](docs/development/documentation.md#definition-of-done). Record unresolved warnings or proposed exception reasons in the handoff if no PR is being prepared.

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
- After merging into `develop`, verify that the merged changes are present, then delete the task's local and remote branches and remove its temporary checkouts. Verify that the development checkout is clean before reporting completion.
