# Troubleshooting

[User guide](README.md) · [Startup checks](getting-started.md#verify-the-installation)

| Symptom | What to check |
| --- | --- |
| Dashboard unreachable | Check the service process, port 8000, bind address and `/api/ping`. For Docker use `docker compose ps`. |
| API responds but the dashboard returns 404 locally | Follow the [frontend build steps](getting-started.md#local-python) and restart FastAPI so it can serve `src/web-ui/dist`. |
| Configuration unavailable | Check `/api/instance` for the diagnostic, then [YAML fields and environment references](configuration.md). Restart after edits. |
| Access denied | Verify Web UI credentials and permissions in qBittorrent. The dashboard itself has no login. |
| Configured but disconnected | Check the scheme, host, port and connectivity from the manager's network. A configured instance has only passed settings validation. |
| Empty list | Confirm **Connected**, then clear filters. A failed refresh can leave stale data on screen. |
| Lost response or uncertain action | Refresh the list, files, task or reported save path before retrying a write. See [check outcomes](torrents.md#recheck-data). |
| Incomplete data | Check the parent directory, the relative hierarchy, client permissions and separate incomplete-download path. |
| Task storage unavailable | Check free space, the parent directory and write permissions for the SQLite file and directory. A failed transaction leaves earlier committed tasks available. |
| Tasks disappeared after redeployment | Check the Compose project name and mounted volume before [restoring a backup](backup-restore.md). |

## Inspect logs

Run `docker compose logs -f manager` or watch the local Uvicorn terminal. Application entries include UTC time, severity, component and event. A qBittorrent failure can identify the operation and configured instance. Access logs omit query strings. [Redact personal data](../../SECURITY.md) before sharing any output.

For extra detail set `TWM_LOG_LEVEL=DEBUG` in `.env` and run `docker compose up -d manager` or restart the local server. Return to `INFO` after diagnosis. The other supported levels are `WARNING`, `ERROR` and `CRITICAL`. An invalid level falls back to `INFO`. Uvicorn keeps its own log level.

At `DEBUG`, expand a client event to see the qBittorrent method and call time. Search for `torrents_info` to see how many torrents a lookup or list read returned. A returned call may still report a rejection. The container console also shows archive query times and match counts, file rotation reasons and retention counts. These diagnostics stay out of the archive to avoid recursive writes and changes to search results.

## Trace an add request

If **Logs** is missing from the menu, check that `/api/version` reports `log_viewer_enabled` as true. Recreate the service after enabling both switches and reload the page. In [Logs](README.md#logs), choose **Filters**, set **Operation** to `add_torrent` and **Outcome** to `received`. Expand one event and choose **Related events**.

Enable [persistent logs](configuration.md#persistent-logs) before reproducing a problem. Look for `operation=add_torrent` and group events by `operation_id`. With the optional [read API](../development/api.md#application-logs), count `received` events for the original UTC day and instance. Then query each ID without the date filter to include later observations.

- `validated` means the link or uploaded metadata passed validation. A known duplicate stops before forwarding. `forwarding` records a call attempt. A returned add response produces `response`.
- At `DEBUG`, check whether the duplicate lookup matched, found nothing or was skipped because the link had no known hash. Expand `add_counts` for successful, pending and failed totals as reported by qBittorrent. Older responses such as `Ok.` have no counts. Select **Related events** to see all levels for the same ID.
- Each subsequent list read on the instance can record a numbered check for an outstanding add. A miss means the torrent was absent from that list. The first read after the one-hour window reports expiration. Reaching the tracking limit can evict an older request sooner. Neither event establishes that the add failed.
- `accepted_pending` acknowledges submission. Only `confirmed_presence` establishes a match in a later list. The match establishes presence without proving which request created it.
- After `timeout`, `unavailable` or `unknown`, use **Check again** or refresh the torrent list. This only reads state. Correlation requires a known hash and the same running process within one hour. Unknown URL hashes, restarts or the 1,024-entry limit can leave outcomes unresolved.
- If storage degrades, check the console, mount, free space and permissions. Writes retry automatically. A full queue or failed write can lose events. Look for `gap` and its dropped count after recovery. An abrupt shutdown can also lose queued events without a marker. Missing entries cannot establish that an operation never occurred.
