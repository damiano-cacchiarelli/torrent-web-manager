# User guide

[All documentation](../README.md)

1. [Install and verify](getting-started.md) with Docker Compose or Python.
2. [Configure the connection](configuration.md) and choose where to store tasks.
3. [Work with torrents](torrents.md) or [manage media tasks](media-tasks.md).
4. [Diagnose problems](troubleshooting.md), [retain logs](configuration.md#persistent-logs) and [back up or restore tasks](backup-restore.md).

The dashboard uses the first configured qBittorrent instance. The manager stores tasks separately. Anyone who can reach the manager shares access to both. Review [security guidance](../../SECURITY.md) before allowing remote access.

## Logs

Enable both [persistent logging and the viewer](configuration.md#persistent-logs) and restart the manager. **Logs** appears before **Settings** in the sidebar and phone menu. Anyone with access to the manager can then read the archive.

1. Check archive health, space used, retention and any lost events. Choose **Refresh** to request current data. A failed refresh keeps previous results visible with a warning.
2. Search messages or identifiers. Under **Filters**, combine a UTC range with level, instance, component, operation and outcome. The start is inclusive and the end exclusive. The list shows up to 50 events per page, newest first. Counts include every matching page.
3. Expand an event for its operation ID, duration and HTTP status when available. Choose **Related events** to replace the current filters with that exact ID across the archive. **Reset** clears all filters. [Trace an add request](troubleshooting.md#trace-an-add-request).

### Copy log events

Expand an event and choose **Copy JSON** for one record. To copy several records, apply filters or choose **Related events**, then select **Raw** beside **Refresh**. Each line contains one JSON object with the original English message and the fields returned by the viewer API. Long lines wrap on screen.

**Copy page** copies only the events on the current page, up to 50. Use **Next** for additional pages. Select **Raw** again to return to the list with the same filters and page. If automatic copying is unavailable, use your device's Copy action on the selected text. Check instance names and operation IDs before sharing.

## Settings

Use the desktop sidebar or the **Menu** on a phone to open **Torrents**, **Media tasks** or **Settings**. In **Settings**, choose **System**, **Light** or **Dark** under **Appearance**. Under **Language**, choose English or Italian. The browser applies these preferences immediately and saves them for future visits.

Under **Default torrent order**, select a field and direction, such as **Date added · Newest first**. The browser saves the choice for future visits to **Torrents**. Choose **qBittorrent order** to restore the original default. If saving fails, check whether the browser permits site storage. A [list with its own order](torrents.md#find-a-torrent) keeps that order when you refresh or return from details.

Under **Torrent categories**, enter a name and choose **Add category**. qBittorrent saves the category and it appears the next time you open **Add torrent**. To remove a category, use its remove button and review the torrent count before confirming. Associated torrents become uncategorized. Depending on the Automatic Torrent Management settings, qBittorrent can move their files. Remove subcategories before removing their parent.
