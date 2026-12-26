# Configuration reference

[User guide](README.md) · [Installation](getting-started.md)

## Connection settings

Copy [config.yaml.example](../../config.yaml.example) for a new installation. The dashboard selects the first item in `instances`. Every entry must be valid and have a unique name. One invalid entry prevents torrent access. The service can still serve tasks.

| YAML field | Meaning |
| --- | --- |
| `app_name` | Name returned by the version endpoint. Defaults to Torrent Web Manager. |
| `instances[].name` | Required nonblank identifier shown in the dashboard. |
| `type` | Use `QBITTORRENT`. The remaining fields also belong to each instance. |
| `host` | Hostname or IP with optional HTTP or HTTPS scheme. Defaults to HTTP. Put the port in its own field and omit credentials and paths. |
| `port` | Web UI port, 1–65535. Default 8080. |
| `username` | Required nonblank Web UI user. |
| `password` | Use a full variable reference such as `${EXAMPLE_QBIT_SECRET}`. Missing or empty values fail validation. |
| `timeout` | Client request timeout in seconds, 1–300. Default 30. |

Legacy YAML version fields have no effect on the reported build version. See [settings validation](../../src/config.py).

## Environment variables

Use a private [local .env file](../../.env.example) or set variables in the process environment. For local Python, existing process variables take precedence over dotenv values.

| Variable | Local Python | Supplied Compose service |
| --- | --- | --- |
| `EXAMPLE_QBIT_SECRET` | Password referenced by the example YAML. | Passed through `.env`. Replace the placeholder. |
| `TWM_LOG_LEVEL` | Default `INFO`. | Passed through `.env`. |
| `TWM_LOG_FILE_ENABLED` | Default `false`. Set `true` for JSON Lines files alongside stderr. | Passed through `.env`. |
| `TWM_LOG_DIR` | Default `/logs`. Choose a dedicated writable local directory. | The `logs` volume mounts at `/logs`. |
| `TWM_LOG_MAX_SIZE_MB` | Default 10 MiB per file. | Passed through `.env`. |
| `TWM_LOG_RETENTION_DAYS` | Default 30 UTC calendar days including today. | Passed through `.env`. |
| `TWM_LOG_MAX_TOTAL_MB` | Default 500 MiB across managed files. | Passed through `.env`. |
| `TWM_LOG_VIEWER_ENABLED` | Default `false`. Set `true` with file logging for the [Logs page](README.md#logs) and [read APIs](../development/api.md#application-logs). | Passed through `.env`. |
| `TWM_CONFIG` | Defaults to `config.yaml` in the working directory. | Set explicitly to `/config/config.yaml`, mounted read-only from the host. |
| `TWM_TASK_DB` | Defaults to `media-tasks.sqlite3`. Its parent directory must exist and be writable. | Set explicitly to `/data/media-tasks.sqlite3` in the `tasks` volume. |
| Bulk queue | The manager appends `.bulk.sqlite3` to the task file path. This separate file holds group and per-torrent progress. | `/data/media-tasks.sqlite3.bulk.sqlite3` shares the project volume. Keep one manager process per queue. |
| `TWM_IMAGE_TAG` | Unused. | Compose selects an image tag, default `latest`. |
| `TWM_BIND_ADDRESS` | Use the Uvicorn `--host` option. | Host address for port 8000, default `127.0.0.1`. |

The explicit `environment` paths in [compose.yaml](../../compose.yaml) override the same keys in its `env_file`. To change those paths, update the mounts together with the service settings. Keep the default binding unless you have [restricted network access](../../SECURITY.md).

After changes, restart the Python process or run `docker compose up -d --force-recreate manager`. [Verify the installation](getting-started.md#verify-the-installation) again.

## Persistent logs

The default `TWM_LOG_LEVEL=INFO` records add stages. Set `TWM_LOG_LEVEL=DEBUG` temporarily to [diagnose individual calls and confirmation checks](troubleshooting.md#inspect-logs). Dashboard polling and pending requests can fill the archive faster at this level. Return to `INFO` and recreate the service after testing.

Set `TWM_LOG_FILE_ENABLED=true` to retain application events across container recreation. Keep `INFO` or `DEBUG` to capture complete add sequences. Only the value `true` (case insensitive) enables either switch. Use positive integers for size and retention. Invalid numbers produce a warning and revert to defaults. Use one process per directory. Choose non-sensitive instance names, preferably letters, digits, spaces, dots, underscores or hyphens.

For local Docker storage use the supplied named volume. For SMB/CIFS, mount the share on the **host** using its own credentials. Verify the mount before starting the manager. Replace only `- logs:/logs` in the manager volumes with this entry.

```yaml
      - type: bind
        source: /mnt/nas/torrent-web-manager/logs
        target: /logs
        bind:
          create_host_path: false
```

Give UID/GID `10001:10001` permission to list, create, read, append and delete files in that directory. Check both share permissions and the host mount. Keep SQLite on its own local volume. Never mount logs under the web root. See [access restrictions](../../SECURITY.md) before enabling reads.

The first event of a UTC day starts `twm-YYYY-MM-DD-001.jsonl`. Sequence numbers advance before the next record exceeds either size limit. Restarts append to the last complete eligible file. On rotation, restart or size pressure the writer removes expired files first and then the oldest closed files as needed. A quiet service can retain old files until the next write. [Investigate a request](troubleshooting.md#trace-an-add-request).
