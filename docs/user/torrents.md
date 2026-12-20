# Work with torrents

[User guide](README.md) · [Connection problems](troubleshooting.md)

## Find a torrent

Choose **All torrents**, **Downloading**, **Seeding** or **Errors** for a quick view. Use **Search by name** and open **Filters** to narrow results by **Category** and **Status**. **Completed** includes complete torrents that are seeding, stopped, queued or being checked. **Stopped** includes both complete and incomplete torrents. Choose **Checking** to see checks in progress.

Choose 20, 50 or 100 results per page. **Clear filters** restores the whole list. **Refresh** updates the list and the last successful refresh time. If it fails, the rows still show the last successful result.

Select a name to open the inspector. On a phone, use **Torrents** to return to the same page and filters. On desktop, **Open page** opens the same details in a dedicated view.

## Add a torrent

Choose **Add torrent**, paste a magnet link or HTTP(S) torrent URL and choose **Add**. qBittorrent fetches the URL from its own network. An accepted request can precede metadata retrieval. Use **Open torrent** when the new item is available. If the result is uncertain, choose **Check again** to refresh the list without resending the link. Clear filters and check for the torrent before using **Resubmit**. Correct rejected input in the form.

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
