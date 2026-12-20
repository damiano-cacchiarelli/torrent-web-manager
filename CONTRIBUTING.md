# Contributing

Start with the [development guide](docs/development/README.md). Report a [bug](.github/ISSUE_TEMPLATE/bug_report.md) or propose a [feature](.github/ISSUE_TEMPLATE/feature_request.md). Use the [private reporting guidance](SECURITY.md) for security issues.

## Prepare a change

- Start from the intended integration branch. For normal development, target `develop`. Coordinate stable releases on `main` using the [release guide](docs/development/releases.md).
- Suggested branch names include `feature/docs-review` and `fix/task-validation`. Use a short commit subject such as `docs: clarify the backup procedure`. Keep unrelated changes separate.
- Keep documentation in English. For a small correction, edit the authoritative page and check its links. For a change spanning several steps, follow the [planning process](docs/planning/README.md). Agents should also read [AGENTS.md](AGENTS.md).

## Keep references current

Use the [documentation maintenance policy](docs/development/documentation.md) to identify affected readers and pages. Update the relevant guides alongside the change. Review the [definition of done](docs/development/documentation.md#definition-of-done) before submitting. If the guides are already accurate, explain each [documentation warning](docs/development/documentation.md#pull-request-warnings) in the PR description.

## Submit for review

Run the applicable [checks](docs/development/testing.md). Complete the [pull request template](.github/pull_request_template.md), link the issue, assign a milestone before merge and record verification results and any checks skipped. Remove credentials, private paths, torrent names and magnet links from evidence.
