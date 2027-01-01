# Work with torrents

[User guide](README.md) · [Connection problems](troubleshooting.md)

## Find a torrent

Type part of each word in **Search by name**. For example, `desktop ubuntu` finds `Ubuntu.24.04.Desktop`. All terms must occur in the name, in any order. Search ignores case and accents and treats spaces, dots, underscores and hyphens as separators. Numbers count. Use the cross in the search box to clear only the text.

Choose **All torrents**, **Downloading**, **Seeding** or **Errors** for a quick view. Open **Filters** (the funnel on phones) to choose a category and one status. Each quick view selects the corresponding status. The numbers beside the options cover the whole instance. Check the count beside the list heading for results matching your search and filters.

A torrent can match several filters. A completed torrent queued for upload appears under **Seeding**, **Completed** and **Queued**. Its row still says **Queued**. Once stopped it appears under **Completed** and **Stopped** and leaves **Seeding**.

| Group | What the filters show |
| --- | --- |
| General | **All statuses** clears the status selection. **Downloading** includes metadata, queued, stopped and checking downloads. **Seeding** includes queued and checking uploads. **Completed** uses the client state even if an incomplete download rounds to 100%. |
| Execution | **Running** includes everything outside **Stopped**, even without traffic. **Queued** covers both directions. |
| Traffic | **Active** means a positive download or upload speed at the last refresh. **Inactive** means neither speed was positive. Missing speeds count as zero. |
| Waiting | **Stalled** combines **Stalled uploading** and **Stalled downloading**. A stalled download can still upload and appear under Active. |
| Operations | **Checking** includes resume data checks. **Moving** shows transfers changing location. **Errors** covers errors, missing files and the client's unknown state. |

The manager follows the speed rule from qBittorrent 5.3.2 even on earlier clients. The 5.1.2 WebUI can show a zero-speed download as active.

Open **Sort** (the two arrows beside the funnel on phones). Choose **Name**, **Date added**, **Progress**, **Total size** or **Category**, select a direction and press **Apply**. **Cancel** or Escape leaves the order unchanged. **qBittorrent order** restores the order of the current list from the client. This affects only the display. Set the order for new visits in [Settings](README.md#settings).

Sorting covers every matching page. Episode 2 precedes Episode 10 in ascending name order. Missing values and uncategorized torrents come last in either direction for their respective fields. When sorting by date or size, look under the name for the local addition time or total size. A dash means the client did not supply a usable value.

Choose 20, 50 or 100 results per page. Changing search, filters, order or page size returns to page one. **Clear filters** clears the search and filters while keeping the order. **Refresh** updates the list and the last successful refresh time. If it fails, the rows and counts retain the last successful result.

Select a name to open the inspector. On a phone, use **Torrents** to return to the same page, filters and order. On desktop, **Open page** opens the same details in a dedicated view.

## Work with several torrents

Beside **Torrent list**, **Select** changes to **× Exit selection** when selection starts. Phones show only the checkmark or the **×**. Beside **Torrents**, the circular arrow refreshes the list and the clock opens **Operations**.

1. Choose **Select** or hold a row for half a second on a touch screen. Tap rows to toggle them. Use Space on a checkbox or Shift-click for a range on this page.
2. Choose **Select page** for the current page or **All items** for all results matching the current filters across pages. The numbers show the size of each group. If the whole group is selected, press the same button to deselect it. If part of the group is selected, the button selects the whole group. Selections outside the group are preserved. Selection mode stays active at zero selected. New arrivals stay unselected. A successful refresh drops missing torrents.
3. Check the hidden count. Press the selected count in the toolbar above the list to review every selected name and path, including torrents outside the current page or filter.
4. Open **Actions** once at least one torrent is selected. On phones the buttons expand below the count. On larger screens a menu opens beside it. Escape closes the actions first. To exit selection, press **×** beside **Torrent list** or press Escape with the menu and dialogs closed. Reloading, leaving the dashboard or changing instances clears the selection.

| Action | What happens |
| --- | --- |
| **Stop** | Starts immediately. The manager reports already stopped torrents separately and checks the resulting states. |
| **Remove** | Review the full list and eligible count. **Cancel** has initial focus. Confirm to remove only eligible torrents from qBittorrent. Downloaded files stay on disk. |
| **Move and recheck** | Enter or browse to one absolute directory on the client host. Choose **Preview**. Compare sources and destination, check exclusions and possible switches to manual management, then confirm. A torrent already there only needs a check. |

The manager skips busy, missing or changed torrents. Separate incomplete-download paths and detectable file conflicts can prevent a move. A listing may omit inaccessible files. Check the target in qBittorrent if in doubt. Each confirmed move requires a recheck. The manager follows any check already started by qBittorrent.

### Follow a group

Open **Operations** on the dashboard to revisit recent groups, including after closing the browser. Choose a group to review its counts, item results and diagnostic IDs. A finished group can include skipped, failed or uncertain items. A brief check may finish between observations, leaving a confirmed location with no confirmed check result.

The manager handles one group per instance at a time. If the connection fails, restore access to the same client. Dispatch pauses until the manager can read it again. **Cancel queue** stops unsent items. qBittorrent may finish submitted work, including the check required after a move. **Retry failed items** revalidates failures and retries only the check for a confirmed move with a rejected check. Inspect uncertain results in qBittorrent before starting any new operation.

## Add a torrent

1. Choose **Add torrent**. Paste up to 50 magnets or HTTP(S) torrent URLs, one per line. Blank lines are ignored.
2. Use **Choose .torrent file** to include one local file up to 10 MiB. On desktop you can drop the file over the file control. The dialog shows the selected file's name and size and lets you replace or remove it.
3. Optionally select a **Category** for all entries. The menu includes empty categories on the active instance. Manage those categories in [Settings](README.md#settings). If the list is unavailable, you can still submit with **Uncategorized**.
4. Choose **Add** and review each result. Correct invalid or rejected inputs in the form. Use **Open torrent** to go to a confirmed or already present torrent.

qBittorrent fetches URLs from its own network and downloads the content on its host using its existing settings. Acceptance can precede visibility and transfer progress. **Check again** reads the instance without resending entries. If a checked torrent with a known identity is still missing, **Resubmit** checks once more before sending that single entry. For a URL with no known identity, inspect the dashboard or qBittorrent before attempting another submission.

## Stop or remove a torrent

Open the torrent details and choose **Stop** to halt the transfer and keep the torrent in the list. To remove it from qBittorrent, choose **Remove torrent**, verify the name and confirm. **Downloaded files stay on disk.** If the operation is still pending, refresh the list to check the status or confirm removal before retrying.

## Rename a file or folder

Under **Files**, select the file or folder. Compare the current path with the proposed name. Edit only the final component and choose **Rename** or **Cancel**. The manager checks for changed paths and collisions. If the operation is uncertain, refresh the inspector to read the current name from qBittorrent.

## Recheck data

Choose **Recheck** for the selected torrent. A queued check is still pending. After observing an active check, the inspector compares available pieces with total pieces when checking ends. A short check can finish between observations, leaving the result unconfirmed. Refresh and review the current client state before retrying.

## Reuse existing data

**Changing the location can move files, create directories and switch automatic management to manual.** Review the client's running state and incomplete-download directory first. qBittorrent controls subsequent downloading and seeding.

1. Find the relative path under **Files**. For example, if it lists `Coast/01 High tide.flac` and the file is in `/data/library/Coast/`, choose `/data/library`.
2. Select **Change save location and recheck**. Enter the absolute parent directory as seen by qBittorrent, including any container mount mappings.
3. Use **Browse…** to inspect the directory on the qBittorrent host and **Select this folder** to choose it. If browsing fails, enter the path manually. Some client versions can show an empty listing for an unreadable folder.
4. To propose a subdirectory, choose **New folder**, enter its name and choose **Use new folder**. qBittorrent can create the directory when you confirm the change.
5. Compare the current and proposed paths. Choose **Confirm and recheck** only when both are correct.
6. Keep the inspector open while the move finishes. The manager waits for the reported location before requesting a check. If the location is confirmed but the check is uncertain, verify the path and use **Recheck** there if needed.

Complete data can still belong to a stopped torrent. Check its state and seeding settings in qBittorrent.
