# S14 Media task editing, deletion, and magnet links

## Goal

Let users maintain saved media tasks independently of qBittorrent. [Issue #3](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/3), [F-07](../../product/features.md#f-07-media-to-do-list), [UC-07](../../product/use-cases.md#uc-07-manage-a-media-task)

## Implementation tasks

- [x] Store a description and an ordered list of magnet links. Initialize both fields for existing tasks.
- [x] Validate magnet links and expose edit and delete operations alongside the existing create, list, and completion operations.
- [x] Add browser controls to enter and edit task details, display saved links, and confirm deletion. Retain entered values when a save fails.

## Validation

Verify an upgrade from a beta.1 task database and exercise task creation, editing, validation, completion, deletion, and service restarts. Verify the corresponding browser actions with qBittorrent offline.

## Completion criteria

- Users can create, edit, complete, and delete media tasks from the browser.
- Task data and deletions survive a restart. Existing tasks remain readable and editable after upgrading.
- Failed saves retain form input. Deleting a task affects its saved record and associated links.

## Implementation record

- **Changed files** — `src/services/task_storage.py` upgrades the SQLite schema. `src/api/tasks.py` adds edit and delete operations. `src/services/torrent_links.py` shares magnet validation with `src/api/torrents.py`. `src/web-ui/tasks.html`, `src/web-ui/resources/js/tasks.js`, and `src/web-ui/resources/css/index.css` provide the task forms and actions. The task tests and documentation cover the updated workflow.
- **Validation** — All 20 offline tests passed with `python -m unittest discover -s tests -v`, including a beta.1 schema upgrade, magnet validation, create retry, edit, completion, deletion, and database reopen. The full `tests/browser_workflows.py` walkthrough passed in Chrome with a disposable qBittorrent profile. Task management also passed with qBittorrent offline, including narrow-screen layout, retained input, cancelled and confirmed deletion, and persistence after reload and service restart.
- **Decisions and deviations** — Descriptions and magnet links are optional. The form accepts one magnet link per line and saves their order. The API validates them independently of qBittorrent availability. See [D-06](../../development/decisions/D-06.md).
- **Follow-up** — Keep the beta.1 upgrade and browser task management checks when changing the task schema or forms.
- **Next action at completion** — Merge the issue's pull request into `develop` after checks pass, then publish the beta.2 container.

### Work history

- 2026-11-29 — Started the media task changes for issue #3.
- 2026-11-29 — Implemented and verified the schema upgrade, API, and browser task management in commit `42f5e37`. Submitted [PR #4](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/4) for merge into `develop`.
- 2026-12-19 — Confirmed PR #4 was integrated in `8f54d61`. See the [release history](../../../CHANGELOG.md).
