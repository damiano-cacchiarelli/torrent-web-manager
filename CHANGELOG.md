# Release history

This record covers the releases in the history of this branch. See [release procedures](docs/development/releases.md) and [upgrade instructions](docs/user/getting-started.md#docker-compose).

## Unreleased

- Added documentation review guidance and per-area pull request warnings with an option to explain unchanged guides.
- Reorganized user, product, development and planning documentation. Added documentation checks and recovery procedures.

## 0.2.0 beta development

- Migrated the four browser pages to Vue. Local installations now require a [Vite build](docs/user/getting-started.md#local-python).
- Added Settings for language and appearance, revised navigation and refined status filters.
- Added save location browsing, stopping transfers and removing torrents while preserving downloaded files.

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
