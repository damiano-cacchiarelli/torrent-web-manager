# Torrent Web Manager

Torrent Web Manager serves a torrent dashboard and a persistent media task list from one FastAPI process. It operates on the first configured qBittorrent instance through its Web API. The desktop workbench keeps the list and selected torrent side by side. Phones open the same inspector on a dedicated page.

> This project's code was written with the assistance of artificial intelligence (AI).

## Run with Docker Compose

After the first GHCR publication, copy `compose.yaml`, `config.yaml.example` and `.env.example` to the host. Create `config.yaml` and `.env` from the examples. Set the qBittorrent credentials and a host address reachable from inside the container. A qBittorrent container on the same Docker network can be reached by its service name.

Set `TWM_IMAGE_TAG` in `.env` to a published version for a reproducible deployment. For example, use `0.2.0` once that release exists. The default is `latest`. For a private image, authenticate to `ghcr.io` with `docker login ghcr.io` and an account with package read access before pulling.

```sh
docker compose pull
docker compose up -d
```

Open the dashboard at <http://127.0.0.1:8000/>. To serve trusted LAN clients, set `TWM_BIND_ADDRESS` to the host's LAN IP and recreate the container. Anyone who can reach the dashboard can operate the configured torrent client. Compose mounts configuration read-only and persists SQLite in the `tasks` named volume. Keep this volume across upgrades. A host database from an earlier installation must be backed up and copied into the volume separately, with write access for UID 10001.

To update or roll back, select the desired published tag and repeat the two commands above. Back up the database before upgrades involving schema changes. `/api/version` reports the version embedded in the image. Source checkouts report `dev`; existing YAML files containing a version remain usable.

See the [release guide](docs/development/releases.md) for dev, beta and stable channels, tag protection and GHCR setup.

## Run locally

The verified combination is Python 3.14.2, qBittorrent 5.1.2, Web API 2.11.4 and `qbittorrent-api` 2025.11.1. Enable the Web UI in qBittorrent settings and note its address, port and credentials.

Install Node.js 22.12 or later within the 22.x line, or Node.js 24 and later. From the repository root on Windows, create a Python environment, install dependencies and build the frontend.

```powershell
py -3.14 -m venv venv
.\venv\Scripts\python -m pip install -r requirements.txt
npm --prefix src/web-ui ci
npm --prefix src/web-ui run build
```

On macOS or Linux, use `python3.14 -m venv venv` and `venv/bin/python` for the remaining Python commands.

1. For a new installation, copy `config.yaml.example` to `config.yaml` and `.env.example` to `.env`.
2. Set the first instance's name, host, port and username. Set `EXAMPLE_QBIT_SECRET` in the environment or local `.env`. The host may include the HTTP or HTTPS scheme. Set the port separately. The optional `timeout` is in seconds and defaults to 30.
3. Start the service from the same working directory.

```powershell
.\venv\Scripts\python -m uvicorn src.main:app --host 127.0.0.1 --port 8000
```

Open the [dashboard](http://127.0.0.1:8000/). The [media task list](http://127.0.0.1:8000/tasks.html) also works when qBittorrent is offline. To read a different configuration file, set `TWM_CONFIG` before starting. Restart the service after editing configuration. The default bind address limits access to the local machine. Anyone given access to this service can perform its torrent operations.

## Using the workbench

- **Navigation.** The desktop sidebar and mobile menu open Torrents, Media tasks, and Settings. Page controls stay with the torrent list, selected torrent, or media task.
- **Appearance.** Open **Settings → Appearance** and choose **System**, **Light**, or **Dark**. The browser remembers the choice across views and reloads.
- **Browse.** Search by name, combine category and status, or choose Errors, Checking or Seeding. Choose 20, 50 or 100 results per page. The dashboard restores your filters and page when you return from a torrent's details. Refresh updates the list and the last successful refresh time. A failed read leaves the previous data visible.
- **Language.** Open **Settings → Language** to switch between English and Italian. The browser applies the choice immediately and remembers it across views and reloads.
- **Add.** Enter a magnet link or HTTP(S) torrent URL. For URL submissions, qBittorrent can acknowledge the request while it is still retrieving metadata. Refresh to check visibility. Edit and resubmit a rejected link.
- **Stop or remove a torrent.** Open its details and choose **Stop** to halt the transfer while keeping it in the list. Choose **Remove torrent** and confirm the named torrent to remove it from qBittorrent and keep its downloaded files on disk.
- **Rename.** Select a file or folder in the inspector, edit its final path component and confirm. The server validates the original path and checks for collisions. Refresh reads back qBittorrent's current names.
- **Recheck.** The inspector follows queued and active checks. After observing an active check, it uses the client's reported piece counts to distinguish complete and incomplete data. Short checks can finish between observations. In that case the outcome is shown as unconfirmed.
- **Change save location and recheck.** Enter the parent directory containing the relative paths listed under Files. Use **Browse** to open that directory on the qBittorrent host, inspect its contents, and select a folder. Selecting **New folder** proposes a path. On confirmation, qBittorrent can create the folder, move existing files, and switch the torrent to manual management. The manager waits for qBittorrent to report the requested save path before asking for a check.
- **Media tasks.** Create a task in Files, Movies, TV Series or Music. Add a description and enter one magnet link per line. Open Edit to change the details and links of a saved task. Mark the task complete or delete its record and saved links after confirmation. A retried create from the form uses the same request ID.

## Logs and recovery

Follow the manager's console output with `docker compose logs -f manager`. Application entries show the UTC timestamp, severity, component and event. qBittorrent failures report the operation and configured instance when available. HTTP access entries omit query strings. Application diagnostics omit credentials, authentication headers and torrent links.

The default application log level is `INFO`. For troubleshooting, set `TWM_LOG_LEVEL=DEBUG` in `.env` and apply the change with `docker compose up -d manager`. For a local run, set the variable in the shell or `.env` before starting the service. Supported levels are `DEBUG`, `INFO`, `WARNING`, `ERROR` and `CRITICAL`. Invalid values fall back to `INFO`. Uvicorn keeps its own log level.

### Task storage

The default runtime database is `media-tasks.sqlite3` in the working directory. Set `TWM_TASK_DB` to another writable SQLite file to use a persistent volume. Its parent directory must exist. First use creates the versioned task table in a missing or empty database. Upgrading from beta.1 adds empty descriptions and magnet lists to existing tasks automatically. Restarts reuse existing rows.

To back up or restore tasks, stop Torrent Web Manager, copy the database file to or from the backup location, and restart with the same database path. Torrent content and qBittorrent configuration are managed separately by qBittorrent.

| Symptom | Recovery |
| --- | --- |
| Missing or invalid configuration | Check the indicated field and environment reference, then restart. |
| Access denied or instance unreachable | Check Web UI credentials, scheme, port and network reachability from the FastAPI host. Retry Refresh. |
| Lost response to an operation | Refresh the client data. Inspect the list, files or current location before resubmitting. |
| Incomplete or missing data | Check the relative hierarchy and the qBittorrent host's access. A separate incomplete-download directory can be reviewed in qBittorrent before retrying. |
| Task storage unavailable | Verify the database directory, permissions and disk space. A failed transaction leaves previously stored tasks available on recovery. |

## Development and verification

Start FastAPI on port 8000, then run `npm --prefix src/web-ui run dev` in a second terminal and open <http://127.0.0.1:5173/>. Vite reloads the Vue pages as you edit and forwards `/api` requests to FastAPI. Rebuild the frontend to use the updated UI on port 8000.

Open the approved redesign mockup directly in a browser to try the new navigation and Settings with sample data. The Vue integration is tracked in S19. [Interactive mockup](docs/development/previews/ui-redesign.html) · [Integration step](docs/development/steps/S19-ui-redesign-integration.md)

### Adding a language

1. Add a JSON dictionary under [`src/web-ui/app/locales/`](src/web-ui/app/locales/) named for the language's BCP 47 code. Use `en.json` as the reference for keys and preserve interpolation tokens such as `{title}`. Set `language.name` to the name used by speakers of that language.
2. Import the dictionary in [`i18n.js`](src/web-ui/app/i18n.js) and add it to `dictionaries` under that code. The shared selector lists it automatically. Missing entries use English.
3. Build the UI and check the dashboard, standalone details, media tasks, and settings in both languages. Keep stored category identifiers, filter values and user text independent of translated labels.

### Running the checks

Install `requirements-dev.txt` into the environment. Run the offline API and browser checks from the repository root.

```sh
python -m unittest discover -s tests -v
npm --prefix src/web-ui ci
npm --prefix src/web-ui run build
python -m playwright install chromium
python tests/browser_workflows.py --offline --browser chromium
```

The optional live walkthrough starts qBittorrent with a temporary profile, private synthetic torrents, a loopback torrent URL, a temporary task database and a local FastAPI service. It requires an installed Chrome browser and the desktop qBittorrent executable on Windows. It closes the test processes when finished.

```powershell
.\venv\Scripts\python tests/browser_workflows.py "C:\Program Files\qBittorrent\qbittorrent.exe"
```

The product wiki defines the seven use cases. The development tracker links each step to its implementation and evidence. [Product wiki](docs/wiki/README.md) · [Development guide](docs/development/README.md) · [Interface guide](docs/development/ui-guide.md)
