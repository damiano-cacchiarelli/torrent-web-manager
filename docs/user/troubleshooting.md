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
