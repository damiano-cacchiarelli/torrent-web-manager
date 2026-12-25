# Install and verify

[User guide](README.md) · [Configuration reference](configuration.md)

For torrent operations, enable the qBittorrent Web UI and note its address, port and credentials. The tested combination is Python 3.14.2, qBittorrent 5.1.2, Web API 2.11.4 and qbittorrent-api 2025.11.1. Media tasks remain usable when the client is unavailable.

## Docker Compose

Use Docker with Compose v2. Save [compose.yaml](../../compose.yaml), [config.yaml.example](../../config.yaml.example) and [.env.example](../../.env.example) together. In that directory, for a **new** installation only, run these shell commands.

```sh
cp -n config.yaml.example config.yaml
cp -n .env.example .env
```

1. In `config.yaml`, set the instance name, host, port and username. Use a host reachable **from the container**. On a shared Docker network this can be the qBittorrent service name. Loopback inside the manager points back to the manager itself. Ensure container UID 10001 can read the mounted YAML file. Keep the password in the private environment file.
2. In `.env`, replace the sample password. Set `TWM_IMAGE_TAG` to an available exact image version for repeatable deployments. Git tags include a leading `v` and image tags omit it. The default `latest` follows stable releases.
3. For a private package, authenticate with `docker login ghcr.io` using an account with package read access. See [registry permissions](../development/releases.md#set-up-github).
4. Validate the settings and start the service.

```sh
docker compose config --quiet
docker compose pull
docker compose up -d
```

Keep the default loopback binding unless all clients are trusted. To update or roll back, [back up the database](backup-restore.md), check [version compatibility](../../CHANGELOG.md), select the desired image tag and repeat the pull and startup commands. Keep the same Compose project and volume. Rolling back an image does not undo a database migration.

## Local Python

For either installation, [persistent logs](configuration.md#persistent-logs) are optional. The Compose project keeps them in a separate volume. For local Python, set `TWM_LOG_DIR` to a writable test directory before enabling file logging.

Install Python 3.14 and [Node.js](../../src/web-ui/package.json) 22.12 or later within the 22.x line, or Node.js 24 and later. From a source checkout, create an isolated environment and install the pinned runtime dependencies. The following commands create missing configuration files without replacing existing ones.

**Linux and macOS**

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp -n config.yaml.example config.yaml
cp -n .env.example .env
```

**Windows PowerShell**

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path config.yaml)) { Copy-Item config.yaml.example config.yaml }
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

On either platform, build the interface from the repository root before starting FastAPI. Repeat the build after changing the frontend.

```sh
npm --prefix src/web-ui ci
npm --prefix src/web-ui run build
```

Edit [the settings](configuration.md) as above, using a host reachable from your machine. Start the server from the repository root.

```sh
.venv/bin/python -m uvicorn src.main:app --host 127.0.0.1 --port 8000
```

On Windows use `.\.venv\Scripts\python.exe` in place of `.venv/bin/python`.

## Verify the installation

Open these paths on <http://127.0.0.1:8000/> in order.

| Path | Expected result |
| --- | --- |
| `/api/ping` | `{"pong":true}` confirms that FastAPI is running. |
| `/api/version` | The image version or `dev` for a source checkout. |
| `/api/instance` | The first instance name and `configured` confirm valid settings. |
| `/` | **Connected** and a list or an empty result confirm actual qBittorrent access. |
| `/tasks.html` | Refresh loads the saved list or an empty list without a storage error. |
| `/settings.html` | [Appearance and language preferences](README.md#settings) are available. |
| `/logs.html` | With both [log switches](configuration.md#persistent-logs) enabled, the viewer shows archive health and events. Otherwise expect 404. |

If any check fails, follow [troubleshooting](troubleshooting.md).
