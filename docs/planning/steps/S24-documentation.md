# S24 Documentation navigation and consistency

## Goal

Separate operating instructions, current contracts and historical implementation evidence. Preserve the existing IDs.

## Implementation tasks

- [x] Provide starting points for users, operators, maintainers and agents.
- [x] Reconcile cross-references, product coverage and historical records.
- [x] Check internal links, tracker integrity and coverage in CI.

## Completion criteria

Readers can find a verified startup procedure, the current architecture and the history behind each requirement. Documentation checks run locally and in CI.

## Original implementation record

These checks describe commit `6b1e9a9` on `feature/docs-review`, where this step was S16. The develop branch already uses that ID. The original implementation evidence is preserved below.

- **Changed files** — Root guides, configuration examples, GitHub templates, `docs/user`, `docs/product`, `docs/development`, `docs/planning`, screenshots and the documentation check in the reusable workflow.
- **Validation** — `python .github/scripts/check_docs.py` checked 52 Markdown files, 16 steps, seven coverage rows and six decisions. A temporary copy of the staged tree rejected missing targets and anchors, duplicate and unknown IDs, a dependency cycle, incorrect actors and mismatched coverage. All 22 offline tests and six JavaScript syntax checks passed. The API table matched all 14 method and path pairs in OpenAPI. Chromium rendered the two user screens with synthetic data.
- **Operational verification** — Validated Compose configuration and exercised ping, version, instance selection, task creation, backup, deletion, restore and completion on a disposable stack. The local test build mounted the system CA bundle for pip and made source files readable by UID 10001 because the cloud checkout restricts permissions. The test used a local image, a different loopback port and a readable sample YAML file. The repository Dockerfile was unchanged. No live Windows qBittorrent walkthrough or remote publication was attempted.
- **Decisions and deviations** — The plan follows explicit tracker assignments. S07 remains a dependency of S09. Historical records retain the original evidence. The API guide documents responses without changing runtime models.
- **Follow-up** — Complete the generated response schemas when changing the API implementation.
- **Next action at completion** — Review the documentation and CI changes together.

### Work history

- 2026-12-19 — Reorganized the guides and validated the staged documentation and operational examples on `feature/docs-review`.

## Adaptation to develop

- [x] Validate against the Vue application and the existing development records.

On 2026-12-20, adapted the guides to `develop` at `db886f0` on a new branch. Preserved all 23 existing tracker entries and the navigation decision D-07. Assigned S24 and S25 to the documentation work. Updated `docs/user`, `docs/assets/screenshots`, `docs/development`, `docs/product`, `docs/planning`, configuration examples and root guides. The coverage table and `.github/scripts/check_docs.py` now distinguish S23's extra UC-03 assignment.

- **Validation** — The Vue production build and offline browser suite passed with system Chromium and synthetic data. FastAPI served four pages and their assets. The documented routes matched all 17 OpenAPI method and path pairs. The sample configuration loaded and the task example succeeded against temporary storage. The documentation check passed for 65 Markdown files, 25 steps and seven decisions.
- **Follow-up** — No blocker. The Windows walkthrough and Docker build were outside this documentation update. Check the published guides against the deployed version at release.
