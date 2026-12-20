# Actors

[Product requirements](README.md) · [Features](features.md) · [Use cases](use-cases.md)

These actors describe responsibilities. The dashboard has no role-based permissions. One person can act as both a user and an administrator. qBittorrent is the external system that executes torrent operations.

## A-01 User

Uses the dashboard to manage torrents and keep track of media tasks. The user chooses which torrents to add, which files or folders to rename, and when to reuse or recheck existing data.

Related use cases include [browsing torrents](use-cases.md#uc-02-browse-torrents), [adding a torrent](use-cases.md#uc-03-add-a-torrent), [renaming files or folders](use-cases.md#uc-04-rename-a-file-or-folder), [reusing data for seeding](use-cases.md#uc-05-reuse-existing-data-for-seeding), [forcing a recheck](use-cases.md#uc-06-force-a-recheck), and [managing media tasks](use-cases.md#uc-07-manage-a-media-task).

## A-02 Administrator

Runs Torrent Web Manager, configures its connection to qBittorrent, and resolves connectivity or authentication failures. [UC-01 Connect to qBittorrent](use-cases.md#uc-01-connect-to-qbittorrent)

## A-03 qBittorrent

Provides torrent and file information through its Web API and executes requests to add, stop or remove torrents, rename content, list directories, change locations and check data. It controls seeding according to the torrent's state and the client's settings.

qBittorrent supports [connecting](use-cases.md#uc-01-connect-to-qbittorrent), [browsing](use-cases.md#uc-02-browse-torrents), [adding](use-cases.md#uc-03-add-a-torrent), [renaming](use-cases.md#uc-04-rename-a-file-or-folder), [reseeding](use-cases.md#uc-05-reuse-existing-data-for-seeding), and [rechecking](use-cases.md#uc-06-force-a-recheck).
