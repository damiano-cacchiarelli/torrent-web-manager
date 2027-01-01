# Release history

This record covers the releases in the history of this branch. See [release procedures](docs/development/releases.md) and [upgrade instructions](docs/user/getting-started.md#docker-compose).

## Unreleased

- Added [torrent category management in Settings](docs/user/README.md#settings), with qBittorrent-backed creation and confirmed removal.

- Added [qBittorrent category selection, multiple links and local `.torrent` upload](docs/user/torrents.md#add-a-torrent) to the Add torrent dialog. Each entry has its own result.

- Improved [torrent search](docs/user/torrents.md#find-a-torrent) with partial terms in any order. Sort matches by name, addition time, progress, total size or category and save a default in [Settings](docs/user/README.md#settings). Torrent responses include nullable addition time and total size.

- Aligned [status filters and counts](docs/user/torrents.md#find-a-torrent) with qBittorrent. Seeding now includes queued and checking uploads. The Status menu shows 15 options with instance totals. The torrent API includes both transfer rates.

- Added [multiple selection and group operations](docs/user/torrents.md#work-with-several-torrents) for stop, removal with files preserved and move with recheck. **Select page** and **All items** can select or deselect their group. Selection mode stays active at zero selected. The manager stores progress in a separate SQLite file beside the media task database.

- Added a [Raw view and copy controls](docs/user/README.md#copy-log-events) for individual JSON events and the current filtered page in JSONL. Both the list and Raw view show up to 50 events per page.

- Expanded [DEBUG logging](docs/user/troubleshooting.md#inspect-logs) with qBittorrent call times, torrent and add counts, duplicate checks and confirmation attempts. Archive maintenance and search timings appear in the console.

- Added operation IDs for add requests, [optional rotating JSONL archives](docs/user/configuration.md#persistent-logs) and a read-only [Logs page](docs/user/README.md#logs) with related events and filters. File logging, the viewer and its APIs default to off. No database migration is required.

- Added [temporary PR images and isolated testing instructions](docs/development/preview-environments.md) for trusted changes targeting `develop`. Preview cleanup preserves development and release tags.

## [0.2.0](https://github.com/damiano-cacchiarelli/torrent-web-manager/tree/v0.2.0)

### Changes since 0.1.0

- Browse torrents in a responsive Vue dashboard with pagination, quick views and clearer activity labels. The Completed filter includes completed torrents that are stopped, seeding, queued or being checked.
- Choose English or Italian and a light, dark or system theme in Settings. The header shows the running version.
- Check whether a magnet was added after an uncertain response without resending the link.
- Browse folders on the qBittorrent host, preview a new save path and confirm the move before rechecking.
- Stop a transfer or remove a torrent from qBittorrent while keeping the downloaded files.
- Added [user guides](docs/user/README.md), [API documentation](docs/development/api.md), [recovery instructions](docs/user/backup-restore.md) and [documentation checks](docs/development/documentation.md).

### Upgrading from 0.1.0

- **Docker Compose** — [Back up media tasks](docs/user/backup-restore.md), keep the existing configuration and volume, set `TWM_IMAGE_TAG=0.2.0` and follow the [upgrade steps](docs/user/getting-started.md#docker-compose). The image includes the compiled UI.
- **Source installations** — Install a supported Node.js version and [build the Vue pages with Vite](docs/user/getting-started.md#local-python) before starting FastAPI. The SQLite schema is unchanged from 0.1.0.

## [0.1.0](https://github.com/damiano-cacchiarelli/torrent-web-manager/tree/v0.1.0)

Stable release of the workflows below. Source checkouts report `dev`. Container builds report their embedded version.

### 0.1.0-beta.3

- Added configurable service diagnostics with UTC timestamps and sanitized access logs. Set `TWM_LOG_LEVEL` in the environment. See [troubleshooting](docs/user/troubleshooting.md).

### 0.1.0-beta.2

- Added editing, deletion, descriptions and ordered magnet links to media tasks.
- Existing beta.1 databases gain the new fields on first use. [Back up the task database](docs/user/backup-restore.md) before upgrading.

### 0.1.0-beta.1

- Introduced the single-instance torrent workbench, assisted file operations and persistent media tasks.
- Added Docker Compose deployment and versioned container publication workflows.
