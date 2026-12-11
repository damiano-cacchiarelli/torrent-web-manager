# Technical decisions

This register records planning assumptions and questions that affect implementation. Each entry identifies the step responsible for validating or resolving it. Add dated implementation evidence when a choice is confirmed or superseded.

## D-01 Configured instance selection

**Planning assumption** — Validate the product workflows with one qBittorrent instance while retaining the existing `instances` configuration list and explicit `client_name` API parameter. The frontend obtains its active instance from backend configuration. Preserve configured names.

**Owning step** — S02. Document the deterministic active-instance rule and the behavior when configuration is missing. A disconnected client must allow media tasks to remain usable.

**Implementation, 2026-11-21.** The first YAML entry is active. `GET /api/instance` publishes its name, configuration status and a sanitized diagnostic. A successful list read establishes connectivity. Explicit `client_name` calls still resolve the named entry. Each worker thread owns its wrapper sessions, configured request timeout and automatic reauthentication. Invalid torrent configuration leaves SQLite tasks available.

## D-02 Client compatibility and operation outcomes

**Open question** — Which qBittorrent and `qbittorrent-api` versions are supported, which rename signatures apply, and what evidence can prove that a requested check finished?

**Owning step** — S01, consumed by S06 through S09. Record exact versions, observed responses, state transitions, and error cases. The current wrapper calls need validation against the chosen combination. Consult the official specifications and wrapper reference for that version. [qBittorrent Web API](https://github.com/qbittorrent/qBittorrent/wiki/WebUI-API-%28qBittorrent-5.0%29), [wrapper torrent methods](https://qbittorrent-api.readthedocs.io/en/latest/apidoc/torrents.html)

**Implementation, 2026-11-21.** Verified Windows, Python 3.14.2, qBittorrent 5.1.2, Web API 2.11.4 and wrapper 2025.11.1. `Ok.` acknowledges an add request. The adapter handles explicit `Fails.` and upstream exceptions. Magnet hashes allow detection of known duplicates. URL acceptance can precede metadata visibility. The client exposes piece counts and raw check states. This combination supplies no check completion timestamp.

## D-03 Rename proposals

**Planning assumption** — Start with an editable proposal initialized from the current name and a preview before confirmation. Users control the resulting file or folder name.

**Owning step** — S01, implemented by S08. Define any automatic suggestion rules before adding them. Document which part of a folder path can be renamed and how collisions and stale previews are handled.

**Implementation, 2026-11-21.** The editable proposal starts at the current basename. Confirmation supplies the original relative path and the file index for files. The server rereads the client contents, checks for a changed target and sibling collisions, and passes `old_path` and `new_path` to renameFile or renameFolder. Parent directories are derived from reported files.

## D-04 Reusing data at a different location

**Open question** — Which verified client sequence can associate the selected torrent with existing data while maintaining a correct torrent state if location selection or verification fails?

**Owning step** — S01, implemented by S09. Check the effects of location changes, automatic torrent management, and stopped or running states on disposable data. Record any file movement or download effects and recovery steps before implementing the workflow. The application sends torrent operations through the client API.

**Implementation, 2026-11-21.** Read the current path, state and management settings. Confirm the new client-host directory and call `torrents_set_location` only for a changed location. qBittorrent can create the target, move existing files and switch to manual management. Recheck after the new path is reported and movement ends. Longer moves continue through browser polling and a second path precondition. A stopped torrent reused complete data and remained stopped. A running automatically managed torrent found partial data and continued in manual management. A wrongly nested directory had missing pieces. A regular file as a destination was rejected. [qBittorrent 5.1.2 source](https://github.com/qbittorrent/qBittorrent/blob/release-5.1.2/src/webui/api/torrentscontroller.cpp#L1186-L1205)

## D-05 Contract and operation tracking

**Planning assumption** — Keep current torrent routes, query parameters, and response fields compatible. Add explicit request models for new operations and a consistent error translation at the API boundary. Use the client's reported state and bounded browser polling for long-running operations.

**Owning step** — S03, consumed by S04 and S07. Specify how an uncertain outcome is shown after a lost connection, missed state transition, or page reload. Reconcile the observed torrent state before retrying an operation whose result is uncertain.

**Implementation, 2026-11-21.** Accepted mutations retain `status: ok` and add `outcome: accepted`. A pending move returns `location_pending`. A confirmed move followed by a failed recheck submission returns `check_unconfirmed`. The tab tracks checks per instance and hash, polls sequentially and reconciles on reload. After an active check ends, piece counts establish complete or incomplete data. A missed transition leaves the result unconfirmed. Read back the torrent list, contents or saved tasks before retrying an uncertain write.

## D-06 Media task storage

**Planning assumption** — Use the existing SQLAlchemy dependency with SQLite and short transactions for media tasks. Keep persistence independent of qBittorrent connectivity. Store task ID, title, category, and completion state.

**Owning step** — S10. The baseline `database.db` is an empty file. Define initialization for missing and empty databases and additive handling for databases already initialized by the app. Record the schema version strategy, database location, and transaction behavior.

**Implementation, 2026-11-21.** First use initializes `media_tasks_v1` in `media-tasks.sqlite3` or the file selected by `TWM_TASK_DB`. The table name records its schema version. Each write uses one short SQLAlchemy transaction. Request UUIDs make retried creates idempotent. Completion sets an explicit boolean. Incompatible future schemas require an explicit migration. [Backup and recovery](../../README.md#task-storage)

**S14 follow-up, 2026-11-29.** First use adds missing description and magnet list columns in a single SQLite transaction. Existing rows acquire empty defaults. The ordered links are stored as a JSON array on the task row, so deleting a task removes its details and links in one transaction. Metadata edits use a separate operation from completion so concurrent changes to those fields can both be saved. [S14](steps/S14-task-management.md)

## D-07 Navigation and appearance

**Approved design, 2026-12-11.** Show **Torrents**, **Media tasks**, and **Settings** in the desktop sidebar and mobile menu. Keep filters and actions beside the list, torrent, or task they affect. Place **Appearance** in **Settings** on both layouts and preserve existing saved choices when integrating the redesign. [Interface guide](ui-guide.md) · [Approved preview](previews/ui-redesign.html)

**Owning step** — S19. Integrate and verify the design against the existing Vue entry points and workflows. S18 records the prototype evidence. [S18](steps/S18-ui-redesign-preview.md) · [S19](steps/S19-ui-redesign-integration.md)
