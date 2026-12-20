# Planning and implementation records

This directory connects the product requirements to implementation work and verification evidence. The documents are written for contributors and AI coding agents working in the same repository.

## Milestones and implementation steps

Use the [milestone workflow](../development/development-workflow.md) and [milestone template](templates/milestone.md) to plan a stable version. GitHub issues track deliverables. Steps track technical work and its evidence. Link them by ID where relevant. A step marked `done` does not automatically close an issue or authorize a merge.

## Start here

1. Start with the [development guide](../development/README.md) for the current system. Use the [general plan](plan.md) for historical context.
2. Read [tracker.json](tracker.json) to find the current status and dependencies of each step.
3. Open the relevant step and its linked feature, use case, and decisions.
4. Read the listed source files and verify their current behavior before changing them.

The [container release guide](../development/releases.md) describes GHCR setup, version selection and the publishing workflow.

The general plan records the original baseline. Each step records its implementation evidence and the checks to repeat when behavior changes. The tracker shows its current status.

## File responsibilities

| Location | Responsibility |
| --- | --- |
| [Product requirements](../product/README.md) | User needs, actors, expected behavior, and acceptance criteria. |
| [Interface guide](../development/ui-guide.md) | [Approved workbench mockup](../development/previews/ui-redesign.html) and rules for future browser screens. |
| [plan.md](plan.md) | Code baseline, sequence, requirement coverage, and overall completion criteria. |
| [tracker.json](tracker.json) | Canonical step IDs, file paths, statuses, dependencies, owners, and dates. Paths are relative to this directory. |
| [steps](steps/) | Implementation tasks, validation scenarios, completion criteria, and work records for each step. |
| [Decision records](../development/decisions/README.md) | Technical choices, assumptions, and unresolved questions with an owning step. |

## Select and resume work

Follow the user's task and select the applicable step. For general continuation, select the earliest `pending` step whose dependencies are `done`. A step may be `in_progress` while an independent step is being worked on by another contributor. Record ownership in the tracker before starting overlapping work.

Read the selected step and the implementation records of its dependencies. Use the feature and use case IDs in the tracker to load the relevant product requirements. Read additional files as implementation requires them.

## Update progress

1. Change the step status to `in_progress` and record the start date and owner in the tracker.
2. Check a task when its described work is complete. Record changed files and any design choices in the step's implementation record. Keep partial work and remaining tasks visible.
3. Run the validation appropriate to the change and record the command or manual procedure, result, and any relevant evidence path. Record skipped or unavailable checks and the reason.
4. Update decisions when a question is resolved or an existing choice changes. Keep the earlier rationale when superseding a choice.
5. Record the pages updated or the reason the existing guidance still applies. Use the [definition of done](../development/documentation.md#definition-of-done) to check the final change.
6. Set the tracker status to `done` and record the completion date after the completion criteria are met. Otherwise, leave an actionable next step in the work record.

Use the same update procedure for follow-up fixes. Reopen a completed step if its completion evidence becomes invalid, retaining its history. A blocked step records the cause, the affected tasks, and what would unblock them. Continue independent work when it is useful.

## Status values

| Value | Meaning |
| --- | --- |
| `pending` | Implementation work has yet to start. |
| `in_progress` | Work has started and completion criteria remain. |
| `blocked` | A concrete dependency or external condition prevents the remaining work. |
| `done` | Completion criteria have been met and validation evidence has been recorded. |

Tracker dates use `YYYY-MM-DD`. Unassigned owners and unset dates use JSON `null`. Step IDs remain stable as titles and paths evolve. Add a new ID for an independently trackable addition and update the coverage table when requirements change.

## Record implementation

Copy the [step template](templates/step.md) for new work. Historical records describe conditions and next actions at the time of implementation. Check the tracker and Git history before resuming them.

- **Changed files** includes repository paths and the behavior added or changed.
- **Validation** includes actual checks, outcomes, and evidence paths. Evidence can be recorded inline for small checks.
- **Decisions and deviations** links to the decision register and explains material changes to the planned approach.
- **Follow-up** identifies remaining work or dependent steps affected by the implementation.
- **Next action** gives the next concrete action for another contributor.

When commits or pull requests exist, include their identifiers in the step's work history. Each history entry records the date, action, result, and reference when available. Keep credentials and personal torrent data out of evidence.
