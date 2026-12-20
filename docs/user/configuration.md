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
| `TWM_CONFIG` | Defaults to `config.yaml` in the working directory. | Set explicitly to `/config/config.yaml`, mounted read-only from the host. |
| `TWM_TASK_DB` | Defaults to `media-tasks.sqlite3`. Its parent directory must exist and be writable. | Set explicitly to `/data/media-tasks.sqlite3` in the `tasks` volume. |
| `TWM_IMAGE_TAG` | Unused. | Compose selects an image tag, default `latest`. |
| `TWM_BIND_ADDRESS` | Use the Uvicorn `--host` option. | Host address for port 8000, default `127.0.0.1`. |

The explicit `environment` paths in [compose.yaml](../../compose.yaml) override the same keys in its `env_file`. To change those paths, update the mounts together with the service settings. Keep the default binding unless you have [restricted network access](../../SECURITY.md).

After changes, restart the Python process or run `docker compose up -d --force-recreate manager`. [Verify the installation](getting-started.md#verify-the-installation) again.
