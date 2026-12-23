# From a feature request to a stable release

[Development guide](README.md) · [Milestone template](../planning/templates/milestone.md) · [Test a change](preview-environments.md) · [Release checklists](releases.md#release-checklists)

Use **one milestone per stable version**, one pull request per independently testable change and one beta per stabilization round. For example, `0.3.0-beta.1` and `0.3.0-beta.2` both belong to milestone `0.3.0`. The numbers in this guide are examples.

## Responsibilities

| Decision | Maintainer | Contributor or agent |
| --- | --- | --- |
| Scope | Select priorities, exclusions and the target version. | Assess feasibility, dependencies and risk. Draft issues and acceptance criteria. |
| Design | Approve significant UI changes before implementation. | Provide a mockup with realistic sample data and record the decision. |
| Functional acceptance | Test the proposed revision and accept it or report specific failures. | Supply a reproducible build, test steps and evidence. Fix failures on the same branch. |
| Integration | Authorize the merge after functional acceptance and review. | Check the final diff and CI results. Merge only within the granted scope. |
| Publication | Authorize each beta and approve the final candidate for stable release. | Verify the selected commit, publish when authorized and check the registry and release. |

A maintainer can give the relevant decisions together. Record who approved what and which revision the decision covers. An automated test result alone cannot establish functional acceptance.

## 1. Select the milestone

1. Collect feedback, bugs, technical debt and documentation needs in GitHub Issues. Use the [feature](../../.github/ISSUE_TEMPLATE/feature_request.md) or [bug](../../.github/ISSUE_TEMPLATE/bug_report.md) template. Keep security reports [private](../../SECURITY.md).
2. Describe the user benefit, alternatives and cost. Check qBittorrent compatibility, UI and API changes, data migration, dependencies, testing effort and regression risk.
3. Propose **P0** for blockers, **P1** for essential work, **P2** for important improvements and **P3** for optional work. Agree on the scope with the maintainer. Leave unselected issues in the backlog.
4. Copy the [milestone template](../planning/templates/milestone.md) into a GitHub milestone description. Assign the selected issues and their PRs to that milestone. Record the owner, exclusions, completion criteria and any target date.

## 2. Make each issue testable

Define the starting state, expected behavior, failure or cancellation path and observable acceptance criteria. For a category selector, for example, check submission with a category, submission without one and retention of the selection after a failed request.

For substantial UI work, review an interactive mockup on desktop and phone in both themes against the [UI guide](ui-guide.md). Record the approved design on the issue. Link applicable [requirements](../product/README.md), use cases and decisions. Update the [coverage table](../planning/plan.md#requirement-coverage) when assignments change. Identify proposed behavior as planned until implemented.

Use the [planning guide](../planning/README.md) for tracked technical steps. GitHub tracks delivery of issues and PRs. The [tracker](../planning/tracker.json) records implementation evidence and dependencies. A completed step can still await PR integration.

Use the [Milestone board](https://github.com/users/damiano-cacchiarelli/projects/1/views/2) to move each issue through these states. Follow the [setup guide](github.md#milestone-board) to add missing issues. Selecting an issue for delivery requires the maintainer's agreement. Use the [tracker](../planning/README.md#select-and-resume-work) to identify approved implementation steps between sessions.

| State | Entry condition |
| --- | --- |
| Backlog | The need has been reported. |
| Ready | Scope, dependencies, acceptance criteria and applicable design decisions are clear. |
| In Progress | Work has started or a failed check needs a fix. |
| In Review | A Draft PR is available for technical review and CI. |
| In Testing | The revision passed checks and is available for functional testing. |
| Done | The accepted change has merged into `develop` and integration has been verified. |

## 3. Implement one change

Start from current `develop`. Name the branch with the work type, issue number and a short description, for example `feature/33-torrent-category`. Use `fix/`, `docs/` or `refactor/` for the corresponding work. Keep `main` and `develop` permanent.

1. After the first commit, push the branch and open a **Draft PR into `develop`** when authorized. Link the issue, milestone and applicable step. Use the [PR template](../../.github/pull_request_template.md).
2. Deliver code, translations, tests and [affected guides](documentation.md#where-to-make-changes) together. Record user-visible changes under [Unreleased](../../CHANGELOG.md#unreleased). Keep historical evidence intact.
3. Run [local checks](testing.md). Review the CI results for the latest push, including documentation warnings, Python tests, Vue build, offline Chromium and the container smoke test.

## 4. Validate before merging

Give the maintainer the PR number, exact head commit, [preview instructions](preview-environments.md), expected results and known limitations. Test success, failures, cancellation and related workflows. Check both languages and desktop and mobile layouts where relevant. For documentation-only changes, record the procedures or links checked and explain why an application preview is unnecessary.

Record the result on the PR. If a criterion fails, return to **In Progress**, update the same branch and test the new revision. Repeat affected checks and obtain fresh acceptance for changed behavior. Explain any later documentation-only difference from the accepted revision.

After acceptance, mark the PR ready for review. Review the final diff, resolve comments, confirm required checks and obtain merge authorization. Never infer approval from a green build or an available image.

## 5. Integrate and clean up

Merge into `develop`. Verify the merged content and the [publication run](../../.github/workflows/container.yml). Test the integrated change alongside earlier features using the published `sha-<full-commit>` image or the matching `dev` image. If integration fails, keep the issue open and arrange a fix or an authorized revert.

Close resolved issues explicitly when necessary. GitHub closing keywords normally act on the default branch, which is `main`. Mark the work Done. Remove only the merged task branch and its temporary checkouts after verifying that no new work has landed there. Confirm [registry cleanup and stop the local preview](preview-environments.md#cleanup) even if a PR closes without merging. Preserve unmerged work for a decision.

Repeat for the remaining issues. A push to `develop` updates development images. Publishing a beta requires a separate release decision.

## 6. Freeze scope and stabilize

When the planned features are integrated, record any agreed deferrals and freeze feature work on `develop`. Move new requests to the backlog. Limit the milestone to fixes, stability, translations, UI corrections and documentation.

Use the [beta checklist](releases.md#beta) for each candidate. File regressions against the same milestone. Apply fixes through the same review and acceptance process, then group verified fixes into the next numbered beta. Keep the milestone open.

## 7. Release and close

Follow the [stable checklist](releases.md#stable) for the approved beta. Promote the tested application through a release PR from `develop` to `main`. Close the milestone only after verifying publication, reconciling its issues and recording the evidence.

For an urgent production fix, branch `hotfix/<issue>-<summary>` from current `main`, test and review the fix against the stable version, and obtain explicit approval for a patch release. Bring the fix and its documentation back to `develop` before the next candidate. Keep unrelated milestone features out of the hotfix.
