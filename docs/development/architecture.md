# Service architecture

[Development guide](README.md) · [API](api.md) · [Decisions](decisions/README.md)

One Uvicorn process serves the UI and API on the same origin. The browser never needs the qBittorrent password. Network access to the manager grants access to the operations it exposes. See [security](../../SECURITY.md).

```mermaid
flowchart LR
    Browser -->|Pages and assets| UI["Static files"]
    Browser -->|JSON| API["/api"]
    subgraph FastAPI
        UI
        API --> Public["Settings and version"]
        API --> Torrents["Torrent routes"]
        API --> Tasks["Task routes"]
        Torrents --> Adapter["Client manager and adapter"]
        Tasks --> Storage["SQLAlchemy"]
    end
    Adapter -->|Web API| Client["qBittorrent"]
    Client --> Files["Torrent content"]
    Storage --> DB[(SQLite)]
```

## Startup and fault isolation

[Configuration](../../src/config.py) resolves environment references when the module loads. [FastAPI](../../src/main.py) registers the [API router](../../src/api/router.py) and gated Logs page before mounting the [Vite build](../../src/web-ui/vite.config.js) at the root. Build the five Vue 3 pages before starting the server. If `src/web-ui/dist` is missing at startup, only the API and its documentation are available. Startup initializes console logging. A configuration failure is available through the instance endpoint and leaves the task routes usable.

[Client selection](../../src/services/client_manager.py) creates sessions lazily, one per named instance per worker thread. The UI uses the first configured instance. A list read verifies connectivity. [The adapter](../../src/clients/qbittorrent/qbitttorrent_client.py) maps qBittorrent responses to the [common interface](../../src/clients/base_client.py). All torrent paths refer to the qBittorrent host.

## Application diagnostics

[Request diagnostics](../../src/main.py) carry a server-generated ID into synchronous handlers. The [event model](../../src/services/log_events.py) limits output to predefined fields and messages. The next matching list read can establish presence for an accepted or uncertain add. The process keeps at most 1,024 pending correlations, using only hashes and operation metadata. Reads ignore correlations older than an hour. Restart clears them. See [D-05](decisions/D-05.md).

The [archive writer](../../src/services/log_archive.py) consumes a bounded queue on a daemon thread. It retries storage errors after two seconds, reports losses and waits at most one second for shutdown. Files belong to a single writer. [Read APIs](api.md#application-logs) use two separate scan slots and a 30-second deadline. Scans traverse files and 64 KiB blocks in reverse, skipping malformed or unfinished records. A blocked OS read can retain a slot after timeout. Status uses in-memory counters so it remains accessible during a share stall.

At DEBUG the [qBittorrent adapter](../../src/clients/qbittorrent/qbitttorrent_client.py) times individual wrapper calls with a monotonic clock. Only predefined method names and numeric metrics enter events. List reads drive confirmation attempts and expiration without extra network calls. Archive maintenance and search timings use ordinary console records without an event payload so the writer ignores them.

## Browser state

The [dashboard](../../src/web-ui/app/Dashboard.vue) stores filters in URL parameters and keeps the last successful list after read errors. The [status predicates](../../src/web-ui/app/torrent-status.js) evaluate raw states and rates from the same list snapshot. The dashboard counts every match before search, category selection and pagination. Rows and details keep the original activity labels. The inspector and standalone page share [one detail component](../../src/web-ui/app/components/TorrentDetails.vue). It polls sequentially and saves pending checks by instance and hash in tab session storage when available. Leaving the view interrupts observation. A missed active phase can leave the outcome unknown. See [operation tracking](decisions/D-05.md).

[Settings](../../src/web-ui/app/SettingsPage.vue) controls the [theme](../../src/web-ui/app/appearance.js), [language](../../src/web-ui/app/i18n.js) and [default torrent order](../../src/web-ui/app/torrent-list.js). The browser stores these preferences locally across pages. See [interface translations](internationalization.md).

The dashboard uses a valid `sort` URL value first, then the browser's `torrent-web-manager.torrent-order`, then client order. The order can be `client` or a field and direction such as `added_on-desc`. The [dashboard query](../../src/web-ui/app/dashboard-query.js) preserves overrides through details, including a return to client order when the default is different. Sort the filtered copy before paging. Ties use natural name order and then the hash. Selection remains keyed by hash.

The add dialog sends link requests in sequence and keeps their results in the current page. File inspection computes identity from the original metadata before the browser requests an add. Both multipart routes enforce a request and file limit and close the parsed upload on completion or error. qBittorrent receives the validated bytes under a fixed filename. Link and file additions use the same qBittorrent session settings as bulk writes to avoid transport retries after an ambiguous response.

Category settings read and write the active qBittorrent instance. The manager reads back category names to verify each write and checks the direct torrent count and child names before removal. qBittorrent stores the categories and controls how an affected torrent's save location is adjusted.

## Bulk queue

The [bulk routes](../../src/api/bulk.py) save a preview and freeze its membership before submission. [Storage](../../src/services/bulk_storage.py) creates versioned group and item tables in a separate SQLite file beside the task database. Unsubmitted previews expire after one hour and are purged on the next preview. Submitted history stays on disk. A group belongs to an instance name and the configured endpoint at preview time. A different endpoint pauses dispatch.

One [worker](../../src/services/bulk.py) starts with the FastAPI lifespan on configured installations. Run one process per queue. It advances one item per active instance per pass, including the observation phase, so the instance has at most one move or check in flight from this queue. A new group wakes the worker. A lost connection pauses that group and the next attempt starts with a read. No SQL transaction spans a client call.

An immediate transaction claims each phase before sending it. Cancellation and claims compete on the expected state. On restart a claimed phase resumes observation. Explicit rejection allows a manual retry, while lost responses require reconciliation. The worker uses a dedicated session with transport retries disabled and converts ambiguous failures before the pinned wrapper can repeat the call. Recheck this behavior when upgrading the wrapper. Group and item IDs appear in operation events without adding torrent names, hashes or paths to the archive. Queue tracking works with the archive disabled.

## Persistent tasks

[Task storage](../../src/services/task_storage.py) initializes on first access. A process lock and SQLite immediate transaction serialize initialization. The `media_tasks_v1` table gains missing description and magnet columns in place. [Task writes](../../src/api/tasks.py) use short transactions. Separate update operations allow completion and metadata edits to coexist. The manager stores magnet strings as an ordered JSON list. It does not store torrent payloads.

In Compose, the configuration is mounted read-only and the task file lives on a named volume. See [paths](../user/configuration.md) and [backup](../user/backup-restore.md).
