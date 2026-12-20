# S11 Media task interface

## Goal

Let users create, consult, and complete media tasks from the browser. [F-07](../../product/features.md#f-07-media-to-do-list) · [UC-07](../../product/use-cases.md#uc-07-manage-a-media-task)

## Context at the start of this step

There is no task interface. Use the task API from S10 and shared UI handling from S04. [Web UI entry point](../../../src/web-ui/index.html), [browser API](../../../src/web-ui/app/api.js), [shared status component](../../../src/web-ui/app/components/StatusMessage.vue)

## Implementation tasks

- [x] Add navigation between torrents and media tasks and a task page or section that follows the existing Bootstrap layout.
- [x] Add a title input and a category control containing `Files`, `Movies`, `TV Series`, and `Music`.
- [x] Display saved tasks with their category and completion state. Add a labeled completion action using the repeatable API operation.
- [x] Handle loading, empty list, saving, and errors. Preserve the input after a failed create and show saved state after a failed completion request.
- [x] Reconcile an uncertain create response with the stored list before the user retries. Refresh saved task state after page reload.
- [x] Keep navigation and task actions usable while torrent connectivity is unavailable. Render task text safely and support keyboard and narrow-screen use.

## Validation

Create and complete a task in each category. Check empty and long titles, markup-like text, failed create and completion, rapid repeat clicks, reload, service restart, and an unavailable qBittorrent instance. Verify the UI reflects the values saved by the API.

## Completion criteria

- Users can reach the task list, create tasks, and mark tasks complete through normal controls.
- Saved title, category, and status survive browser reload and service restart.
- Errors preserve recoverable input and accurate saved state.

## Implementation record

- **Changed files** — `src/web-ui/tasks.html`, `resources/js/tasks.js`, shared styles and navigation implement the media task workflow.
- **Validation** — Chrome created and completed tasks in all four categories, reloaded and observed all four saved statuses after a service restart and qBittorrent outage. Markup-like task titles remained text and the page fit a 320-pixel viewport.
- **Decisions and deviations** — Task refresh and reconciliation use the API's stored data and the submitted request ID. The page is directly reachable independently of the torrent list.
- **Follow-up** — Rerun the media task walkthrough when changing persistence or form behavior.
- **Next action at completion** — Retain these checks in the integrated S12 walkthrough.

### Work history

- 2026-11-21 — Implemented and verified the scope above in the working tree.
