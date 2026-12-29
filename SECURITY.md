# Security

## Deployment boundary

Torrent Web Manager has no separate user authentication or role checks. Anyone who can reach the service can use its API, operate the configured client, browse directories accessible to qBittorrent, read saved links and change or delete tasks. Keep the loopback defaults. Restrict any remote access to trusted clients using network controls and authenticated, encrypted access. Avoid exposing port 8000 directly to the Internet.

Use HTTPS for the qBittorrent Web UI across untrusted networks. Only submit links you trust. qBittorrent fetches URLs from its own network and performs file operations with its own permissions.

Keep `.env`, local configuration and database backups private. Rotate credentials if exposed. Treat task descriptions, magnet links, hostnames, file paths and screenshots as potentially sensitive.

The bulk queue stores torrent names, hashes, paths and client endpoints in a separate SQLite file beside the task database. Any caller with access to the manager can inspect groups and submit or cancel work. Keep the queue private and [review recovery precautions](docs/user/backup-restore.md#bulk-operation-history) before restoring a snapshot.

## Application diagnostics

The [optional log API](docs/development/api.md#application-logs) shares the manager's access boundary. Anyone with network access to the manager can search all retained events when both logging switches are enabled. Leave the viewer disabled unless every such user may read instance labels, activity times, operation IDs and failures. Give only the manager and trusted operators access to the dedicated directory. Keep share credentials on the host. Use non-sensitive instance names.

The manager records predefined messages and omits submitted links and payloads. Reverse proxies and other infrastructure have separate logging policies. Prefer JSON submissions and review external logs independently.

## Report a vulnerability

If GitHub offers **Report a vulnerability** in this repository's Security tab, use that private channel. Otherwise contact the maintainer privately or request a private contact channel without disclosing details publicly. Include affected versions, impact and safe reproduction steps using synthetic data. Avoid posting secrets, private torrent data or sensitive reports in public issues or pull requests.
