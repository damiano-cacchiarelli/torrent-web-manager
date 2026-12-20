# Documentation maintenance

[Development guide](README.md) · [Contributing](../../CONTRIBUTING.md) · [Planning](../planning/README.md)

## Branches and releases

Maintain a single set of guides that matches the code on the current branch. Follow the [milestone workflow](development-workflow.md) for acceptance and the [release checklists](releases.md#release-checklists) for publication.

1. On a feature branch, update affected guides in the same pull request as the implementation.
2. Merge both into `develop` so its guides describe the integrated behavior for the milestone.
3. When the milestone is ready, merge `develop` into `main` with its documentation. Verify the guides against the release commit before [tagging it](releases.md#cut-a-version).

For a specific stable or beta release, read the documentation at its Git tag. Each tag preserves the guides alongside the code it identifies.

## Who does what

1. **Author or agent, before implementation.** Identify the affected workflows and readers. Check the current guides against the code, tests and acceptance criteria. For a tracked change, record the affected pages in the step.
2. **Author or agent, during implementation.** Update the authoritative pages in the same change. Keep documentation in English, preserve stable IDs and link to shared procedures. Retain dated evidence in completed steps. A small wording correction only needs the relevant page and checks.
3. **Reviewer, before merge.** Compare the final diff with the guides. Follow a changed procedure or check a request and response against the implementation. Review any exception after the last push. Ask for corrections when a reader would get a different result.
4. **Maintainer, at release.** Reconcile [Unreleased](../../CHANGELOG.md#unreleased) with the changes since the previous tag. Verify the supported versions, upgrade and rollback instructions, then record the release under its version. Keep an Unreleased heading for the next cycle.

## Where to make changes

Use all applicable rows. For example, adding a task field can affect the form, API, database migration and user guide.

| Change | Pages to review | Evidence |
| --- | --- | --- |
| New or changed behavior | [Features](../product/features.md), [use cases](../product/use-cases.md), [user guide](../user/README.md) and [coverage](../planning/plan.md#requirement-coverage) | Acceptance test or reproducible walkthrough |
| User interface | [UI guide](ui-guide.md), [preferences](../user/README.md), [translations](internationalization.md), [torrents](../user/torrents.md), [media tasks](../user/media-tasks.md) and affected screenshots | Desktop and phone checks with synthetic data |
| HTTP contract | [API](api.md) and relevant callers | Check each changed method, request, response and error against the service |
| Client, architecture or storage | [Architecture](architecture.md), [decisions](decisions/README.md), [recovery](../user/backup-restore.md) | State transitions or a disposable migration and restore |
| Configuration, deployment or logs | [Configuration](../user/configuration.md), [examples](../../config.yaml.example), [environment](../../.env.example), [setup](../user/getting-started.md), [diagnostics](../user/troubleshooting.md) and [security](../../SECURITY.md) | Start with the documented defaults and check a failure path |
| Preview environment | [Isolated previews](preview-environments.md) and [Compose file](../../compose.preview.yaml) | Verify the running revision, loopback binding and task isolation |
| Repository administration | [GitHub configuration](github.md) and [milestone workflow](development-workflow.md) | Verify live settings separately from local configuration |
| Tests, build or publication | [Testing](testing.md), [release procedures](releases.md) and [changelog](../../CHANGELOG.md) | Run the affected local checks and record any remote checks still pending |

## Definition of done

Apply this checklist to each change. Mark conditional items complete when reviewed and either addressed or explained as inapplicable.

- [ ] The implementation meets the agreed scope and acceptance criteria.
- [ ] For tracked work, the [step record](../planning/README.md#update-progress) and tracker let a new contributor continue after closure without the chat history. Approved work and backlog proposals are distinguishable.
- [ ] Relevant tests pass and any unavailable checks and their impact are recorded.
- [ ] The author assessed the documentation impact of the final diff.
- [ ] Affected user instructions, requirements and screenshots match the behavior.
- [ ] Technical references, examples and recovery procedures match the implementation.
- [ ] New or superseded architectural decisions have dated records.
- [ ] Tracked work has an updated checklist, evidence and tracker status.
- [ ] Release notes cover user-visible changes, compatibility and migration where applicable.
- [ ] Documentation checks pass and the reviewer has examined warnings and exceptions.

## Pull request warnings

The [review workflow](../../.github/workflows/documentation.yml) runs when a PR opens, changes, reopens, becomes ready for review or has its description edited. It compares the PR head with its merge base. A missing guide produces a **non-blocking warning** for each affected area. Deleting a guide does not count as updating it. Changes to unrelated guides cannot clear the warning.

The [path rules](../../.github/scripts/docs_impact.py) cover `documentation`, `api`, `ui`, `config`, `preview`, `github`, `storage`, `client`, `logging`, `release` and `testing`. The warning lists candidate pages. The script can detect a changed file but cannot verify that its contents are complete. Review other changes manually, including new features and release notes.

When the existing text is still accurate, add a separate line to the **PR description** for each exception. For example, paste the following line without the code fence and replace the reason with your own.

```text
Docs-exception[api]: Extracted a helper. Request fields, response bodies and error codes are unchanged.
```

The reviewer checks the explanation against the diff. An exception applies only to its named area. It cannot waive [link, tracker and coverage checks](../../.github/scripts/check_docs.py). Editing the PR description reruns the review without another commit.

### Local checks

Run from the repository root with Python 3.14 and Git 2.30 or later. The first command checks document structure. The second reviews changes since HEAD, including staged and untracked files. The third includes branch commits when the target ref is available locally. Substitute the actual target branch.

```sh
python .github/scripts/check_docs.py
python .github/scripts/docs_impact.py
python .github/scripts/docs_impact.py --base origin/develop
```

## Periodic review

Once per calendar quarter, a maintainer opens or updates a [documentation review issue](../../.github/ISSUE_TEMPLATE/documentation_review.md). Record the date, reviewed commit, owner and next review quarter. A release review can cover the same quarter if it includes these checks.

1. Run the local structural checks and follow the setup and recovery guides on a disposable installation.
2. Compare the documented routes with OpenAPI and the boundary tests. Check defaults against the configuration examples and Compose.
3. Walk through the user workflows, compare screenshots and verify the external links used for installation and releases.
4. Record results, skipped checks and reasons in the issue. Assign an owner and follow-up issue to each unresolved discrepancy. Update the path rules when files move or new areas appear.

This review is scheduled by the maintainer. The pull request workflow runs on PR events only.
