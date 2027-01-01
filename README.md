# Torrent Web Manager

Manage torrents on a qBittorrent instance and keep a persistent list of media tasks in one Vue web app. On desktop, select a torrent to inspect its files alongside the list. On phones, open the same details on a dedicated page.

[Get started](docs/user/getting-started.md) · [User guide](docs/user/README.md) · [All documentation](docs/README.md) · [Release history](CHANGELOG.md)

![Torrent dashboard with status shortcuts, a selected torrent and its files. Sample data.](docs/assets/screenshots/dashboard.png)

## What you can do

- [Browse and add torrents](docs/user/torrents.md) using filters, magnet links or HTTP(S) URLs.
- [Stop or remove a torrent](docs/user/torrents.md#stop-or-remove-a-torrent) while keeping downloaded files.
- Choose English or Italian, a theme and the default torrent order in [Settings](docs/user/README.md#settings).
- Trace requests across restarts in the optional read-only [Logs viewer](docs/user/README.md#logs).
- Preview a file or folder rename, [recheck a torrent or reuse existing data](docs/user/torrents.md#reuse-existing-data) on the qBittorrent host.
- [Manage media tasks](docs/user/media-tasks.md) with descriptions and magnet links, even when qBittorrent is offline.

## Run with Docker Compose

Keep the service on loopback or a trusted network. **Anyone with access can change torrents, move data and read or delete tasks.** See [security guidance](SECURITY.md).

Start with [compose.yaml](compose.yaml), [config.yaml.example](config.yaml.example) and [.env.example](.env.example). Create `config.yaml` and `.env` from the examples and set the qBittorrent address and credentials using the [setup guide](docs/user/getting-started.md#docker-compose).

```sh
docker compose pull
docker compose up -d
```

Open <http://127.0.0.1:8000/> and [verify the connection](docs/user/getting-started.md#verify-the-installation).

## Run locally

Follow the [Python and Node.js setup](docs/user/getting-started.md#local-python) for Windows, Linux or macOS. For an existing installation, see [configuration](docs/user/configuration.md), [troubleshooting](docs/user/troubleshooting.md) and [backup and recovery](docs/user/backup-restore.md).

## Development and verification

[Contributing](CONTRIBUTING.md) · [Product requirements](docs/product/README.md) · [Development guide](docs/development/README.md) · [Tests](docs/development/testing.md) · [MIT license](LICENSE)

This project's code was written with the assistance of artificial intelligence (AI).
