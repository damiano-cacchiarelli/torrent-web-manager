# Security

## Deployment boundary

Torrent Web Manager has no separate user authentication or role checks. Anyone who can reach the service can use its API, operate the configured client, browse directories accessible to qBittorrent, read saved links and change or delete tasks. Keep the loopback defaults. Restrict any remote access to trusted clients using network controls and authenticated, encrypted access. Avoid exposing port 8000 directly to the Internet.

Use HTTPS for the qBittorrent Web UI across untrusted networks. Only submit links you trust. qBittorrent fetches URLs from its own network and performs file operations with its own permissions.

Keep `.env`, local configuration and database backups private. Rotate credentials if exposed. Treat task descriptions, magnet links, hostnames, file paths and screenshots as potentially sensitive.

## Report a vulnerability

If GitHub offers **Report a vulnerability** in this repository's Security tab, use that private channel. Otherwise contact the maintainer privately or request a private contact channel without disclosing details publicly. Include affected versions, impact and safe reproduction steps using synthetic data. Avoid posting secrets, private torrent data or sensitive reports in public issues or pull requests.
