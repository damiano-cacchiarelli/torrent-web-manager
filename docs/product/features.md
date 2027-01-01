# Features

[Product requirements](README.md) · [Actors](actors.md) · [Use cases](use-cases.md)

## F-01 qBittorrent connection

An administrator can configure one qBittorrent instance. The dashboard uses that connection to read and manage its torrents. [UC-01 Connect to qBittorrent](use-cases.md#uc-01-connect-to-qbittorrent)

## F-02 Torrent dashboard

Users can see each torrent's name, status, category, and progress. They can search by name, combine category and status filters, and open quick views for all torrents, downloads, seeding, and errors. The Status dropdown and quick views show counts for the active instance. A torrent can match several filters. For example, an upload waiting in the queue counts toward Seeding, Completed and Queued. They can browse the matching results in pages of 20, 50, or 100. [UC-02 Browse torrents](use-cases.md#uc-02-browse-torrents)

Users can search by several partial words and sort all matches by name, addition time, progress, total size or category. They can save a default order in Settings and override it for one list without changing the qBittorrent queue.

In torrent details, users can stop a transfer or confirm removal from qBittorrent while keeping the downloaded files.

Users can also [select across pages and filters](../user/torrents.md#work-with-several-torrents), review hidden targets and stop, remove or move and recheck the selected torrents. The manager keeps group progress available after the browser closes.

## F-03 Torrent addition

Users can submit several magnets and HTTP(S) URLs, one per line, and include one local `.torrent` file from the same dialog. They can apply a configured qBittorrent category and see each torrent's outcome. [UC-03 Add a torrent](use-cases.md#uc-03-add-a-torrent)

Users can create and remove categories on the active qBittorrent instance from Settings.

Operators can [trace submitted requests](../user/troubleshooting.md#trace-an-add-request) and distinguish client acceptance from observed presence. Optional files preserve recorded stages across restarts.

## F-04 Assisted renaming

Users can preview the current and proposed name of a torrent file or folder, edit the proposed name, and confirm the change. [UC-04 Rename a file or folder](use-cases.md#uc-04-rename-a-file-or-folder)

## F-05 Assisted reseeding

Users can tell qBittorrent where to find existing torrent data and check whether the data is complete and ready to seed. [UC-05 Reuse existing data for seeding](use-cases.md#uc-05-reuse-existing-data-for-seeding)

For a group, users preview a common destination, per-torrent sources, potential management changes and exclusions before confirming.

## F-06 Forced recheck

Users can ask qBittorrent to recheck an existing torrent at its current location and see the progress and outcome. [UC-06 Force a recheck](use-cases.md#uc-06-force-a-recheck)

## F-07 Media to-do list

Users can create, view, edit, complete, and delete tasks in the `Files`, `Movies`, `TV Series`, and `Music` categories. The app saves each task's title, category, optional description and magnet links, and status, either *To do* or *Completed*. [UC-07 Manage a media task](use-cases.md#uc-07-manage-a-media-task)

## Shared requirements

- The dashboard displays the time of the last successful refresh once data is available and reports any subsequent refresh failure.
- The dashboard, torrent details and media tasks share a language preference. The browser remembers the selection and missing translations use English.
- The approved redesign provides three global destinations in the desktop sidebar and mobile menu. Users open **Torrents**, **Media tasks**, and **Settings** there, and use filters and actions in the view they affect. [Navigation guide](../development/ui-guide.md#layout-and-navigation)
- In the redesigned interface, users choose **System**, **Light**, or **Dark** under **Settings → Appearance**. The browser remembers the choice and applies it throughout the app. [Appearance guide](../development/ui-guide.md#palette-and-appearance)
- For operations that take time, the dashboard shows progress and the outcome when available. For a recheck, it distinguishes an accepted request from a completed check.
- File and folder operations use the official qBittorrent Web API. Reseeding paths refer to locations accessible from the machine or container running qBittorrent.
- A check that finishes between observations has an unconfirmed outcome. Location changes can move existing files and switch the torrent to manual management. The confirmation screen identifies the current and proposed paths before requesting the change.
- FastAPI serves the frontend and backend as one service. Torrent operations go through a common client interface.

## Potential extensions

- Manage several qBittorrent instances from one dashboard, show each torrent's source instance, and let users choose a destination when adding a torrent.
- Link media tasks to torrents and track share ratios and seeding times.
- Add Transmission and Deluge integrations, metadata, automation, and RSS support.
