# Torrent Web Manager

Torrent Web Manager serves a torrent dashboard and a persistent media task list from one FastAPI process. It operates on the first configured qBittorrent instance through its Web API. The desktop workbench keeps the list and selected torrent side by side. Phones open the same inspector on a dedicated page.

## Run locally

The verified combination is Python 3.14.2, qBittorrent 5.1.2, Web API 2.11.4 and `qbittorrent-api` 2025.11.1. Enable the Web UI in qBittorrent settings and note its address, port and credentials.

From the repository root on Windows, create an environment and install the runtime dependencies.

```powershell
py -3.14 -m venv venv
.\venv\Scripts\python -m pip install -r requirements.txt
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

- **Browse.** Search by name, combine category and status, or choose Errors, Checking or Seeding. Refresh updates the list and the last successful refresh time. A failed read leaves the previous data visible.
- **Add.** Enter a magnet link or HTTP(S) torrent URL. For URL submissions, qBittorrent can acknowledge the request while it is still retrieving metadata. Refresh to check visibility. Edit and resubmit a rejected link.
- **Rename.** Select a file or folder in the inspector, edit its final path component and confirm. The server validates the original path and checks for collisions. Refresh reads back qBittorrent's current names.
- **Recheck.** The inspector follows queued and active checks. After observing an active check, it uses the client's reported piece counts to distinguish complete and incomplete data. Short checks can finish between observations. In that case the outcome is shown as unconfirmed.
- **Reuse existing data.** Enter the parent directory containing the relative paths listed under Files. The directory must be accessible to the qBittorrent process. qBittorrent can create the directory, move files from their old location and switch the torrent to manual management. Confirm the proposed location. The manager waits for qBittorrent to report the requested save path before asking for a check. The client controls downloading and seeding according to its settings.
- **Media tasks.** Create a task in Files, Movies, TV Series or Music and mark it complete. A retried save from the form uses the same request ID.

## Storage and recovery

The default runtime database is `media-tasks.sqlite3` in the working directory. Set `TWM_TASK_DB` to another writable SQLite file to use a persistent volume. Its parent directory must exist. First use creates the versioned task table in a missing or empty database. Restarts reuse existing rows.

To back up or restore tasks, stop Torrent Web Manager, copy the database file to or from the backup location, and restart with the same database path. Torrent content and qBittorrent configuration are managed separately by qBittorrent.

| Symptom | Recovery |
| --- | --- |
| Missing or invalid configuration | Check the indicated field and environment reference, then restart. |
| Access denied or instance unreachable | Check Web UI credentials, scheme, port and network reachability from the FastAPI host. Retry Refresh. |
| Lost response to an operation | Refresh the client data. Inspect the list, files or current location before resubmitting. |
| Incomplete or missing data | Check the relative hierarchy and the qBittorrent host's access. A separate incomplete-download directory can be reviewed in qBittorrent before retrying. |
| Task storage unavailable | Verify the database directory, permissions and disk space. A failed transaction leaves previously stored tasks available on recovery. |

## Development and verification

Install `requirements-dev.txt` into the environment. Run the offline API, configuration and storage checks from the repository root.

```sh
python -m unittest discover -s tests -v
```

The optional live walkthrough starts qBittorrent with a temporary profile, private synthetic torrents, a loopback torrent URL, a temporary task database and a local FastAPI service. It requires an installed Chrome browser and the desktop qBittorrent executable on Windows. It closes the test processes when finished.

```powershell
.\venv\Scripts\python tests/browser_workflows.py "C:\Program Files\qBittorrent\qbittorrent.exe"
```

The product wiki defines the seven use cases. The development tracker links each step to its implementation and evidence. [Product wiki](docs/wiki/README.md) · [Development guide](docs/development/README.md) · [Interface guide](docs/development/ui-guide.md)
