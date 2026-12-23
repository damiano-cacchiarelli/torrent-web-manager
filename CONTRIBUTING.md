# Contributing

Start with the [development guide](docs/development/README.md). Report a [bug](.github/ISSUE_TEMPLATE/bug_report.md) or propose a [feature](.github/ISSUE_TEMPLATE/feature_request.md). Use the [private reporting guidance](SECURITY.md) for security issues.

## Prepare a change

- Follow the [milestone workflow](docs/development/development-workflow.md). Agree on the issue scope and acceptance criteria. Use one stable milestone across its beta rounds.
- Branch from current `develop` for normal work. Include the issue number when available, for example `feature/33-torrent-category`. Use a short commit subject such as `docs: clarify the backup procedure`. Keep unrelated changes separate.
- Keep documentation in English. For a small correction, edit the authoritative page and check its links. For a change spanning several steps, follow the [planning process](docs/planning/README.md). Agents should also read [AGENTS.md](AGENTS.md).

## Keep references current

Use the [documentation maintenance policy](docs/development/documentation.md) to identify affected readers and pages. Update the relevant guides alongside the change. Review the [definition of done](docs/development/documentation.md#definition-of-done) before submitting. If the guides are already accurate, explain each [documentation warning](docs/development/documentation.md#pull-request-warnings) in the PR description.

## Submit for review

Open a Draft PR into `develop` for each independently testable change. Provide the tested SHA and [preview instructions](docs/development/preview-environments.md). Record the maintainer's functional decision and repeat affected checks after changes. Follow the [release checklists](docs/development/releases.md#release-checklists) when promoting `develop` to `main`.

Run the applicable [checks](docs/development/testing.md). Complete the [pull request template](.github/pull_request_template.md), link the issue, assign a milestone before merge and record verification results and any checks skipped. Remove credentials, private paths, torrent names and magnet links from evidence.
