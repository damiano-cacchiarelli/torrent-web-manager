# S10 Media task persistence and API

## Goal

Persist media tasks and expose creation, listing, and completion independently of qBittorrent connectivity. [F-07](../../product/features.md#f-07-media-to-do-list) · [UC-07](../../product/use-cases.md#uc-07-manage-a-media-task) · [Storage decision](../../development/decisions/D-06.md)

## Context at the start of this step

SQLAlchemy and SQLite-related dependencies exist, but the tracked database file is empty and there are no task models, storage services, or routes. [Dependencies](../../../requirements.txt), [startup](../../../src/main.py), [API router](../../../src/api/router.py), [configuration](../../../src/config.py)

## Implementation tasks

- [x] Define a media task with a generated stable ID, non-empty title, one of the four specified categories, and *To do* or *Completed* status.
- [x] Add a small storage module using SQLAlchemy and SQLite. Define initialization for missing and empty databases and additive handling for existing initialized schemas.
- [x] Define the runtime database path and schema version handling. Update ignore rules for runtime data and document how the existing empty tracked file is handled.
- [x] Add create, list, and set-completion API operations with validated models and shared error handling. Setting a desired completion state should be safe to repeat.
- [x] Use short transactions and request-scoped sessions. Roll back failed writes and return the stored state only after a successful commit.
- [x] Handle concurrent creates and completion requests without losing unrelated tasks. Report storage errors clearly and retain already committed data.
- [x] Record initialization, database location, transaction behavior, and recovery instructions in D-06.

## Validation

Use temporary databases to check missing, empty, and already initialized files, creation in all categories, blank title, invalid category, unknown ID, repeated completion, concurrent requests, and a failed write. Restart the service against the same database and confirm tasks persist. Repeat API calls while qBittorrent is unavailable.

## Completion criteria

- Create, list, and completion routes persist the correct values across service restarts.
- Initialization is repeatable and preserves existing task records.
- Failed writes leave the database consistent, and torrent connectivity is independent of task storage.

## Implementation record

- **Changed files** — `src/services/task_storage.py`, `src/api/tasks.py`, `src/api/router.py`, `.gitignore` and the README implement and document transactional SQLite storage.
- **Validation** — Temporary databases covered missing, empty and populated files, four categories, invalid input, repeated creation/completion, concurrent writes, failure and restart. A real service restart reopened the same populated database with torrent connectivity unavailable.
- **Decisions and deviations** — D-06 chooses an independently created runtime file, versioned table, explicit desired completion state and optional stable create request ID.
- **Follow-up** — Supply an explicit migration before making incompatible schema changes.
- **Next action at completion** — Retain these checks in the integrated S12 walkthrough.

### Work history

- 2026-11-21 — Implemented and verified the scope above in the working tree.
- 2026-11-21 — Removed the zero-byte `database.db` placeholder after confirming the application initializes the configured runtime database on first use.
