# Back up and restore media tasks

[User guide](README.md) · [Storage configuration](configuration.md)

The SQLite file includes task descriptions and saved magnet links. Store backups privately outside the checkout. Back up the manager settings separately. qBittorrent configuration and torrent files have their own storage.

Stop every writer before copying the database. The steps below assume a clean shutdown of the default SQLite database. If you see journal or WAL files from an interrupted write, keep the files together and recover the database before copying it.

## Bulk operation history

The [queue database](configuration.md) is separate from the task database. It contains torrent names, hashes, client endpoints and paths, including records from previews. Protect the file and any copies. Keep it in place across normal restarts. Restoring the task file alone leaves the queue unchanged.

Wait for all groups to finish before taking a queue snapshot. Stop the manager before copying or replacing the file. **An older snapshot with unfinished operations can dispatch old work when the service starts.** Preserve the current queue and reconcile with qBittorrent before any queue recovery. Never attach a production queue to a test instance. Removing the Compose task volume also deletes this history.

## Local Python

The [optional log archive](configuration.md#persistent-logs) has independent retention. If you need a snapshot, stop the writer and copy the log directory separately. Restoring tasks leaves operation history unchanged.

Stop Uvicorn. Copy the file selected by `TWM_TASK_DB` (default `media-tasks.sqlite3` in the working directory) to a new backup name. To restore, preserve the current file first, then copy the chosen backup to the configured path. Confirm the service can write both the file and its parent. Restart and check **Media tasks**.

## Docker Compose

Run these commands from the original Compose project with the existing manager container. Choose a fresh backup filename each time. The example uses the current directory for the transfer. Move the copy to private storage afterward.

```sh
docker compose stop manager
docker compose cp manager:/data/media-tasks.sqlite3 ./media-tasks.sqlite3.backup
docker compose start manager
```

The database is created on first task access. Keep the `tasks` volume across upgrades. Removing the volume deletes the stored tasks.

### Restore or import

**Restoring replaces the current task list.** First back it up under a different name. To import a previous local installation, use a copy of its stopped database. Place the selected backup at the example input path below. The ownership command grants the container's service user access to the copied file.

```sh
docker compose stop manager
docker compose cp ./media-tasks.sqlite3.backup manager:/data/media-tasks.sqlite3
docker compose run --rm --no-deps --user 0 manager chown 10001:10001 /data/media-tasks.sqlite3
docker compose start manager
```

Refresh **Media tasks**. Check a known title, description, links and completion status. Verify that a temporary task can be created and removed. On first access the service adds empty descriptions and magnet lists to older beta.1 rows. Keep the original backup until validation succeeds.
