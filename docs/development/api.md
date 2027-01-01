# HTTP API

[Development guide](README.md) · [Architecture](architecture.md)

All paths below start with `/api`. Inspect the running service at `/docs`, `/redoc` or `/openapi.json`. The current generated schema omits several success bodies and application errors. Use the tables below with the [boundary tests](../../tests/test_workflows.py). Only send requests to a trusted instance. Interactive requests can change real data.

## Service

| Method and path | HTTP 200 result |
| --- | --- |
| GET /ping | `{"pong":true}` |
| GET /version | `app_name`, `version` and boolean `log_viewer_enabled` for shared navigation. |
| GET /instance | `name`, `status` (configured or unconfigured) and nullable diagnostic `detail`. No client connection is attempted. |

## Torrents

Supply the URL-encoded `client_name` query parameter on **every** torrent route. Use the name from GET /instance. Replace `{hash}` with 40 or 64 hexadecimal characters. Use JSON for requests that take a body.

| Method and path | Input and successful result |
| --- | --- |
| GET /torrents | Array of torrents, including name, hash, progress fraction, raw state, normalized state group, category, transfer rates, addition time and total size. |
| GET /torrents/categories | Sorted array of category names configured on `client_name`, including empty categories. |
| GET /torrents/categories/details | Array in the same order with `name`, direct torrent `count`, and `has_subcategories` for each category. |
| POST /torrents/categories | JSON `{"name":"Film"}`. Create a category on `client_name` using the default qBittorrent paths. |
| POST /torrents/categories/remove | JSON `{"name":"Film","expected_count":2}`. Remove one category. The service checks that the category exists, has no subcategories, and still has the reviewed count. |
| GET /torrents/{hash} | [Torrent data](../../src/clients/base_client.py) including file indexes and names, save path, management mode and available piece counts. |
| POST /torrents/add | `magnet` accepts a magnet or HTTP(S) URL. Optional `category`. Returns acceptance and a hash from the magnet or a single added torrent ID reported by Web API 2.14, otherwise null. Prefer JSON over legacy query parameters to keep links out of URLs. |
| POST /torrents/inspect-file | Multipart `file` part containing one local `.torrent`. Returns `{"hashes":[...]}` with the v1, v2 or hybrid info hashes. Validation only. This route does not contact qBittorrent. |
| POST /torrents/add-file | Multipart `file` and optional text `category`, with `client_name` in the query. Validates and forwards one file. Returns the same acceptance shape as a link add, including the expected torrent ID if the client supplies none. |
| POST /torrents/{hash}/stop | No body. Stops the transfer. An already stopped torrent counts as confirmed. |
| POST /torrents/{hash}/remove | No body. Removes the torrent from qBittorrent and keeps its files on disk. |
| POST /torrents/{hash}/recheck | No body. Returns acceptance. |
| POST /torrents/{hash}/rename | `kind` is file or folder. Send `old_path`, `new_name` and, for files, `file_index`. Returns acceptance and proposed relative `path`. |
| GET /torrents/{hash}/location/contents | Supply an absolute `path` on the qBittorrent host. Returns `path`, `windows`, `parents`, `folders` and `files`. Set `include_files=true` to include file names and sizes when available. The default is false. |
| POST /torrents/{hash}/location | Send the observed `current_path` and absolute target `location`. Returns the path and one of the outcomes below. |

List and detail records include `dlspeed` and `upspeed` in bytes per second from the same qBittorrent torrent info read. Each missing, negative or non-integer rate defaults to zero. The single `state_group` remains a presentation field. Use the raw `state` and rates for the [overlapping status filters](../user/torrents.md#find-a-torrent).

The same records expose `added_on` (positive integer Unix seconds when qBittorrent added the torrent) and `total_size` (nonnegative integer bytes across all files). Missing or invalid values return `null`. The client supplies both fields in the torrent info response. Search and sort are local display preferences and do not change the API request or queue.

Stop and removal return HTTP 200 with `{"status":"ok","outcome":"confirmed"}` when verified or `{"status":"pending","outcome":"pending"}` when verification is incomplete. Refresh the list before retrying.

An accepted add, recheck, rename or location change includes `{"status":"ok","outcome":"accepted"}`. Read the resource again to confirm what changed. For a check, observe the active phase ending and compare piece counts. See [operation tracking](decisions/D-05.md).

Category writes return `{"status":"ok","outcome":"confirmed"}` after reading back the configured names. A duplicate name, a count mismatch or a category with subcategories returns 409. A missing category returns 404. After a lost response, refresh the list before trying again.

Multipart requests accept files up to 10 MiB and allow an additional 64 KiB for the multipart envelope. A request over either limit returns 413. Missing, empty or invalid metadata returns 422. An already present torrent or a confirmed rejection returns 409. The browser inspects the file before adding it so the identity remains available if the add response is lost. Subsequent result checks read the torrent list.

Two other location responses also use HTTP 200 and carry a `detail` message.

- `pending / location_pending` — Poll the details. Once the move ends at the target, if no check has started, the browser submits that confirmed path as both fields to start the check.
- `uncertain / check_unconfirmed` — The move succeeded but check submission is uncertain. Inspect the client before retrying.

### Bulk operations

Use the same `client_name` query parameter for every request. [Bulk routes](../../src/api/bulk.py) use the prefix `/api/torrents/bulk`. Responses are private to the installation and successful reads specify `Cache-Control: no-store`. Use the server-issued group ID to reconcile an interrupted submission.

| Method and suffix | Contract |
| --- | --- |
| POST `/preview` | Send `action` (stop, remove or move), `items` and, for move, `location`. Each item carries the observed `hash`, `name` and `source` (the list's `save_path`). Saves a preview without writing to qBittorrent. Duplicate hashes and invalid absolute destinations return 422. |
| POST `/{id}/submit` | No body. Starts the reviewed group once. Repeating the request returns its current status. An expired preview or a different active group returns 409. |
| GET collection | Up to 20 submitted groups for this instance, active first, then newest creation time. Each summary has `id`, `action`, `created` (Unix seconds) and `state`. |
| GET `/{id}` | Current group status. An unknown ID or wrong instance returns 404. |
| POST `/{id}/cancel` | Send the current `attempt` in JSON. Cancels waiting items. In-flight work continues. |
| POST `/{id}/retry` | Send the current `attempt` in JSON. Requeue failed items of a finished group and advance the attempt. A stale attempt cannot issue the same retry twice. |

Example request body for a move preview with one synthetic item.

```json
{"action":"move","location":"/data/library","items":[{"hash":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","name":"Sample","source":"/data/incoming"}]}
```

Preview, status and commands return the summary fields plus `instance`, `location`, `attempt`, `processed`, `retryable`, per-state `counts` and ordered `items`. Each item adds an operation `id`, preview `plan` and current `state` to the observed fields. Only `queued` items in a preview may proceed. The plan distinguishes `move`, `manual` (possible management switch), `check` (already there), `stop`, `remove` and exclusions.

Group states are `preview`, `running`, `paused` and `finished`. Poll until finished. The [queue](../../src/services/bulk_storage.py) counts terminal items as processed, including exclusions and cancellation. Only `failed` and `check_failed` are retryable. Inspect `uncertain` and `check_unconfirmed` against qBittorrent. See [D-05](decisions/D-05.md).

### Add correlation

POST /torrents/add and POST /torrents/add-file return a server-generated `X-Operation-ID` response header, including on invalid input. [Interpreting the recorded stages](../user/troubleshooting.md#trace-an-add-request).

## Application logs

Set both [logging switches](../user/configuration.md#persistent-logs) to true for read access. All three routes otherwise return 404. Any caller who can reach the manager can read these records when enabled. The successful responses specify `Cache-Control: no-store`.

| GET path | Result |
| --- | --- |
| /logs | Newest records first in archive order. Returns `items`, `offset`, `limit`, matching `total`, severity `counts` and filter `options` (up to 256 values per field from the files scanned). |
| /logs/summary | Matching `total` and severity `counts` before pagination. |
| /logs/status | Writer `health` (ok or degraded), process `dropped` and `queued` counts, last known `bytes_used`, `max_bytes` per file, `max_total_bytes` and `retention_days`. |

Combine exact `instance`, `severity`, `component`, `operation`, `outcome` and `operation_id` filters. Supply timestamps with offsets for inclusive `start` and exclusive `end`. The `text` filter searches message, operation, ID, component, instance, outcome and client method without case sensitivity. Use `offset` from zero and `limit` from 1 to 100 (default 50). Separate reads can shift as the archive changes. Invalid filters return 422. Busy, unavailable or timed-out scans return 503.

DEBUG items may include `client_method` and a `metrics` object with nonnegative integer values for `torrent_count`, `success_count`, `pending_count`, `failure_count` or `attempt`. Missing counts indicate unavailable data. For `client_returned` and `client_failed`, `duration_ms` measures the individual wrapper call. Other request events measure elapsed time since the request started, including later checks against the original add ID.

```sh
curl -fsS 'http://127.0.0.1:8000/api/logs?instance=Studio&operation=add_torrent&start=2026-12-21T00:00:00Z&end=2026-12-22T00:00:00Z'
```

The [viewer](../../src/web-ui/app/LogsPage.vue) may supply `text_outcomes`, a comma-separated list of outcome codes whose localized messages match the search. These also satisfy the text condition when `text` is present. All other filters still apply.

Each [event](../../src/services/log_events.py) includes UTC `timestamp`, severity, component, operation, operation ID, outcome and message. Instance, `duration_ms`, manager `http_status` and gap count `dropped` can be null. There is no filename parameter or raw download.

## Media tasks

Tasks have a UUID `id`, a title of 1–300 characters, a category (Files, Movies, TV Series or Music), a description up to 4,000 characters, an ordered array of magnet links and a boolean `completed`.

| Method and path | Input and successful result |
| --- | --- |
| GET /tasks | Array in insertion order. |
| POST /tasks | Title and category required. Optional description, `magnet_links` and UUID `request_id`. Returns the saved task. |
| PUT /tasks/{task_id} | Replace task details. Omitted description and links become empty. Completion stays unchanged. Returns the task. |
| PATCH /tasks/{task_id} | Send `{"completed":true}` or false. Returns the task. |
| DELETE /tasks/{task_id} | Returns the deleted UUID in `id`. |

For example, on a disposable service this creates a task. Retrying with the same ID and matching details returns the existing task while it exists. Choose a new UUID for a new task.

```sh
curl -fsS http://127.0.0.1:8000/api/tasks \
  -H 'Content-Type: application/json' \
  -d '{"title":"Archive field notes","category":"Files","request_id":"fa8ccdba-4050-4614-89ba-5b63b84a841d"}'
```

## Errors

Read `detail` as a message or a list of validation issues. For example, a missing task returns HTTP 404 with `{"detail":"Media task no longer exists."}`.

| HTTP | Meaning |
| --- | --- |
| 404 | Unknown instance, torrent, task or client resource |
| 409 | Duplicate, stale input, conflicting request ID, pending operation or client rejection |
| 422 | Invalid parameters, link, name, path or request body |
| 502 | Upstream access denied, unsupported operation or unexpected add response |
| 503 | Configuration, client connection or task storage unavailable |
| 504 | Upstream timeout |

Check the saved state before repeating an uncertain write. See [error handling](../../src/main.py), [torrent routes](../../src/api/torrents.py) and [task routes](../../src/api/tasks.py).
