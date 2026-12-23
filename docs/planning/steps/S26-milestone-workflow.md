# S26 Milestone development and release process

## Goal

Enable a maintainer and an agent to take an issue from analysis through functional approval and a stable release. Build on [S13](S13-container-releases.md) and [S25](S25-documentation-maintenance.md).

## Implementation tasks

- [x] Define who selects scope, validates a change, authorizes a merge and approves publication.
- [x] Connect the milestone, issue, PR and implementation templates to the workflow.
- [x] Provide an isolated way to test a proposed revision before integration.
- [x] Check the release instructions against the publication workflow and validate the documentation.

## Completion criteria

A contributor can follow the process using today's tools, identify the tested revision, handle a failed check and distinguish available capabilities from planned automation.

## Implementation record

- **Changed files** — Added the [workflow](../../development/development-workflow.md), [preview guide](../../development/preview-environments.md), `compose.preview.yaml`, an ignored preview directory and a [milestone template](../templates/milestone.md). Updated the release and testing guides, navigation, agent and contribution instructions, planning records and GitHub templates.
- **Documentation impact** — The new `preview` area in `.github/scripts/docs_impact.py` and `tests/test_docs_impact.py` maps changes to the standalone Compose file to its guide.
- **Validation** — Structural and impact checks passed, as did 36 offline tests. Parsed issue template metadata. In a disposable Git repository, the release commands created annotated beta and stable tags and rejected a stable commit outside the selected main branch.
- **Preview validation** — Two isolated Compose projects ran on loopback ports 18026 and 18027 because 8001 was occupied. Verified the running revision, four UI pages, read-only YAML and separate SQLite volumes. A synthetic task survived recreation and was absent from the other project. Removed both test stacks, volumes and the temporary image.
- **Limitations** — The cloud proxy required the host CA bundle during dependency installation. The local test used temporary build instructions with a BuildKit secret and readable source modes. The repository Dockerfile was unchanged. No live qBittorrent operations or hosted publication were needed.
- **Next action** — The maintainer approved S27–S31. Start with S27 for PR images. S29 and S30 can proceed independently. Consult the [tracker](../tracker.json) for current status.

### Work history

- 2026-12-20 — Started from `develop` at `e759a35` after the 0.2.0 release. Recorded the process in `093fa5c`.
- 2026-12-20 — Clarified restart and closure in `AGENTS.md`, the planning guide, the step template and the documentation checklist. The maintainer handles interruptions within steps.
