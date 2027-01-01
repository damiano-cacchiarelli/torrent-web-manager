# Use cases

[Product requirements](README.md) · [Features](features.md) · [Actors](actors.md)

UC-02 through UC-06 assume a configured connection to qBittorrent. UC-07 requires only a running Torrent Web Manager service.

## UC-01 Connect to qBittorrent

- **Primary actor** [Administrator](actors.md#a-02-administrator)
- **Supporting system** [qBittorrent](actors.md#a-03-qbittorrent)
- **Feature** [F-01 qBittorrent connection](features.md#f-01-qbittorrent-connection)

**Main flow**

1. The administrator configures the instance address, port, and credentials. [Example configuration](../../config.yaml.example)
2. The administrator starts Torrent Web Manager and opens the dashboard.
3. The app authenticates with qBittorrent and loads its torrents.

**Exception**

If the instance is unreachable or rejects authentication, the dashboard reports a connection failure.

**Acceptance criteria**

- A valid configuration loads the specified instance's torrent list.
- A connection failure and a successfully loaded empty list produce distinct dashboard states.

## UC-02 Browse torrents

- **Primary actor** [User](actors.md#a-01-user)
- **Supporting system** [qBittorrent](actors.md#a-03-qbittorrent)
- **Feature** [F-02 Torrent dashboard](features.md#f-02-torrent-dashboard)

**Main flow**

1. The user opens the dashboard and reviews each torrent's name, status, category, and progress.
2. The user searches by name, applies category or status filters, or opens a status view.
3. The user keeps the default order or chooses a field and direction, chooses how many results to show per page, moves between pages and opens torrent details.
4. The user refreshes the dashboard to retrieve current data.

**Exception**

If a refresh fails, the dashboard reports the failure and retains the time of the last successful refresh, when available.

**Optional actions**

- The user stops the selected torrent. It stays in the list and shows the state reported by qBittorrent.
- The user opens the removal confirmation for the selected torrent. Cancel returns to the details. Confirm removes the torrent from the list and keeps downloaded files on disk.
- The user selects a fixed group, reviews all names across pages and filters, then stops, removes or moves and rechecks the group. The user can reopen **Operations** to inspect results.

**Acceptance criteria**

- Combined search and filters display only matching torrents. Status views show torrents in the selected state.
- Each quick view and its matching Status option return the same rows. Counts cover the whole instance even when search, category or pagination reduce the visible list. A failed refresh retains the last successful rows and counts.
- Seeding includes uploads in the queue or under verification. Downloading includes stopped and queued downloads. Active requires a positive rate in either direction. A stalled download can be active while uploading.
- The Completed status filter includes completed torrents that are seeding, stopped, queued, or checking. The Stopped filter includes both complete and incomplete stopped torrents. The list identifies complete stopped torrents, and the details show the specific client-reported activity.
- Search matches every partial term in any order across separators, ignoring case and accents. Clearing the text preserves filters and order.
- Sort the complete filtered set before pagination, keeping missing values last in both directions. Use natural numeric name order. Cancel preserves the previous order. A new list uses the browser preference or client order. Explicit list changes preserve selected hashes and the saved preference.
- Changing search, filters, order or page size returns to page one. Refresh and return from details preserve these choices and the current page when valid.
- A successful refresh updates the data and the timestamp.
- Stop and removal failures display the reported error. The dashboard updates from qBittorrent and the removed torrent's details close after confirmed removal.
- Page selection and all matching results have separate controls. Each selects its whole group or deselects it if every torrent in the group is already selected. Selections outside the group are preserved. A refresh drops missing hashes and never adds new arrivals. Selection mode stays active when the set becomes empty. Changing instance or leaving the page clears selection.
- Stopping reports already stopped items. Removal starts with focus on Cancel and keeps every downloaded file. Cancellation stops unsent items. Confirmed and uncertain requests are excluded from retries.

## UC-03 Add a torrent

- **Primary actor** [User](actors.md#a-01-user)
- **Supporting system** [qBittorrent](actors.md#a-03-qbittorrent)
- **Feature** [F-03 Torrent addition](features.md#f-03-torrent-addition)

**Main flow**

1. The user enters magnet links or HTTP(S) URLs one per line, selects one local `.torrent` file, or combines both inputs in **Add torrent**.
2. The user can choose a category configured on the active qBittorrent instance. **Uncategorized** is the default.
3. The app sends the entries to qBittorrent and displays each outcome. The dashboard shows torrents that have become visible on the instance.

**Exception**

If an outcome is uncertain, the user can check the list again without resending the request. The app retains invalid and rejected inputs for correction. If categories cannot be loaded, the user can still add torrents without a category.

**Acceptance criteria**

- Valid magnets, HTTP(S) URLs and one valid local torrent file each add the corresponding torrent to qBittorrent.
- The category menu includes empty categories. The first addition to a category can be found with the dashboard's Category filter.
- Categories created from Settings appear in qBittorrent and in the add dialog. Removing one requires confirmation and leaves its torrents uncategorized. Parents with subcategories cannot be removed from Settings until their children are cleared.
- Mixed submissions report each outcome, identify invalid lines and skip repeated entries. Correcting a rejected entry preserves additions from the first submission.
- The server rejects malformed, empty and oversized files. Cancelling leaves qBittorrent unchanged.
- With diagnostics enabled at INFO, an operator can trace each received add by ID. The events omit submitted links, filenames and file contents. A matching list observation confirms presence.

## UC-04 Rename a file or folder

- **Primary actor** [User](actors.md#a-01-user)
- **Supporting system** [qBittorrent](actors.md#a-03-qbittorrent)
- **Feature** [F-04 Assisted renaming](features.md#f-04-assisted-renaming)

**Main flow**

1. The user opens a torrent's details and selects a file or folder.
2. The user compares the current and proposed names, edits the proposal if needed, and confirms the change.
3. The app requests the rename through qBittorrent and refreshes the torrent details to display the name reported by the client.

**Alternate flows**

- The user cancels the preview. The name stays unchanged.
- qBittorrent rejects the rename. The app shows the error and displays the name still reported by the client.

**Acceptance criteria**

- qBittorrent receives the rename request only after confirmation.
- After a successful rename on a torrent with complete data, the dashboard shows the new name and qBittorrent can locate the data for seeding at the updated path.

## UC-05 Reuse existing data for seeding

- **Primary actor** [User](actors.md#a-01-user)
- **Supporting system** [qBittorrent](actors.md#a-03-qbittorrent)
- **Feature** [F-05 Assisted reseeding](features.md#f-05-assisted-reseeding)

**Main flow**

1. The user enters an absolute path on the qBittorrent host or browses from it to select a directory or propose a new folder. Browsing leaves the filesystem unchanged.
2. The user compares the current and proposed paths and confirms. The app waits for qBittorrent to report the new location and finish moving before requesting a check.
3. The user reviews the check result. qBittorrent can seed verified, complete data according to the client's settings.

**Exception**

If the location changes but the check is unconfirmed, the user refreshes the reported path and state before retrying the check. A missed check transition leaves the result unconfirmed.

If qBittorrent rejects the path or finds missing or incomplete data, the app shows the outcome and lets the user correct the path and retry.

**Acceptance criteria**

- After qBittorrent accepts the request, the check remains pending until qBittorrent reports its progress or outcome.
- The interface distinguishes a check in progress from a completed check with complete or incomplete data.
- For a group, show exclusions before confirmation and validate again before dispatch. Wait for the target and the end of movement. Recheck an unchanged destination directly and observe an existing client check without duplicating it.

## UC-06 Force a recheck

- **Primary actor** [User](actors.md#a-01-user)
- **Supporting system** [qBittorrent](actors.md#a-03-qbittorrent)
- **Feature** [F-06 Forced recheck](features.md#f-06-forced-recheck)

**Main flow**

1. The user selects an existing torrent and requests a recheck at its current location.
2. qBittorrent starts the integrity check.
3. The app displays the status reported by qBittorrent during and after the check.

**Exception**

If qBittorrent rejects the request, the app displays the error for the selected torrent. If the check ends between observations or the connection drops, the user can refresh to inspect the current state.

**Acceptance criteria**

- A check with no observed active phase remains unconfirmed. Acceptance alone cannot establish completion.
- The recheck applies only to the selected torrent.
- The dashboard distinguishes a check in progress from the completed result reported by the client.
- After a group move, report confirmed location separately from an unconfirmed recheck. Preserve progress across browser closure and manager restart.

## UC-07 Manage a media task

- **Primary actor** [User](actors.md#a-01-user)
- **Feature** [F-07 Media to-do list](features.md#f-07-media-to-do-list)

**Main flow**

1. The user enters a title, selects one of the four media categories, and can add a description and a list of magnet links before saving.
2. The task appears in the list with the saved details and the status *To do*.
3. The user can edit the details and links or mark the task as *Completed* after finishing the work.
4. The user can delete the task and its saved links after confirming the deletion.

**Exception**

If saving fails or a magnet link is invalid, the app reports the error, preserves the form input, and displays the last saved state in the list.

**Acceptance criteria**

- A task can be created in any of the four media categories and marked as *Completed*.
- Task details, links, and completion status survive a page reload and service restart.
- Confirmed deletions remove the saved task and its links from the list.
- Tasks created before the description and magnet fields were added open with empty fields ready to edit.
