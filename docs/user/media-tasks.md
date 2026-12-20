# Manage media tasks

[User guide](README.md) · [Back up tasks](backup-restore.md)

Open **Media tasks** in the sidebar or mobile menu or visit `/tasks.html`. The list uses SQLite and works independently of qBittorrent connectivity.

![Media task form and saved examples with Edit, Complete and Delete controls. Sample data.](../assets/screenshots/media-tasks.png)

1. Enter a title of 1–300 characters. Select **Files**, **Movies**, **TV Series** or **Music**.
2. Expand **Description and magnet links** to add an optional description of up to 4,000 characters and one magnet link per line. A regular HTTP URL is only accepted in [Add torrent](torrents.md#add-a-torrent).
3. Choose **Add task**. A new task starts as **To do**. Saving links does not start a download. Opening a magnet link can launch your browser's registered handler.
4. Use **Edit** and **Save changes** to update details. Select the square beside the title to mark the task **Completed**. **Delete** removes the task and its saved links after confirmation. Torrent data stays with qBittorrent.

If saving fails, the form retains your input. Check the last saved list before retrying. An unchanged create request retried in the same form uses the same ID. After a reload, refresh the list before submitting a new form.
