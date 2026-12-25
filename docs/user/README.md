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
2. Search messages or identifiers. Under **Filters**, combine a UTC range with level, instance, component, operation and outcome. The start is inclusive and the end exclusive. Counts include every matching page.
3. Expand an event for its operation ID, duration and HTTP status when available. Choose **Related events** to replace the current filters with that exact ID across the archive. **Reset** clears all filters. [Trace an add request](troubleshooting.md#trace-an-add-request).

## Settings

Use the desktop sidebar or the **Menu** on a phone to open **Torrents**, **Media tasks** or **Settings**. In **Settings**, choose **System**, **Light** or **Dark** under **Appearance**. Under **Language**, choose English or Italian. The browser applies these preferences immediately and saves them for future visits.
