# Working with the development plan

For work covered by the product wiki, start with [the development guide](docs/development/README.md). Read the tracker and the relevant step before editing application code.

- Use `docs/development/tracker.json` as the source of truth for step status and dependencies.
- Follow the user's requested scope. The plan supplies implementation context and a sequence for that work.
- Update the affected step's checklist and implementation record as work progresses. Record changed paths, decisions, validation results, and the next action so another contributor can resume.
- Mark a step `done` when its completion criteria have evidence. Record a blocker with its concrete cause and the work needed to resolve it.
- Keep documentation in English and preserve feature, actor, use case, and step IDs when editing links.

For work outside the existing plan, add or revise the relevant step when it helps track the requested change.

## Finish development work

- Check `git status --short` before closing the task. Commit the intended changes, trace any remaining modified or untracked files to their source, and remove temporary files and superseded drafts. Preserve unrelated work in its existing checkout or in a recoverable Git snapshot.
- After merging into `develop`, verify that the merged changes are present, then delete the task's local and remote branches and remove its temporary checkouts. Verify that the development checkout is clean before reporting completion.
