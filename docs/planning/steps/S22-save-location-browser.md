# S22 Browse qBittorrent save locations

[F-05](../../product/features.md#f-05-assisted-reseeding) · [UC-05](../../product/use-cases.md#uc-05-reuse-existing-data-for-seeding) · [S09](S09-reseeding.md) · [Issue #5](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/5)

## Implementation tasks

- [x] Clarify the location action and confirmation in the shared torrent details editor in English and Italian.
- [x] Query the configured qBittorrent instance for immediate children when browsing a directory.
- [x] Add a keyboard and touch accessible browser with parent navigation, visible files, folder selection, and a new folder proposal.
- [x] Keep navigation read-only and use the existing location and recheck workflow when the user confirms.
- [x] Follow-up [#27](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/27). Remove the inline subfolder selector from the shared editor. Verify that Browse opens the entered path and that selection edits the proposal before confirmation in both details views.

## Validation and completion

Verify the API against the documented qBittorrent version, including path semantics, empty directories, and upstream errors. Verify both details views on desktop and phone layouts, including typing, folder selection, cancellation, and submitting the proposed location.

## Implementation record

- **Changed files** — `src/api/torrents.py` and the torrent clients expose a read-only directory listing for the configured instance. `SaveLocationFields.vue`, `SaveLocationBrowser.vue`, and `TorrentDetails.vue` provide the shared controls. The Vue API client, translations, icons, and styles support directory navigation in both views.
- **Validation** — The production build and 25 Python tests passed. Chromium browser tests covered the dashboard inspector and dedicated page, suggestions, files, cancellation, and explicit confirmation. Phone checks covered 320px and 375px widths, landscape, larger text, reduced motion, and keyboard focus. Rendered light and dark views were inspected. The disposable qBittorrent 5.1.2 walkthrough read the target files, selected the destination, verified that browsing kept the old location, and completed the move and recheck.
- **Decisions** — qBittorrent creates proposed folders during the confirmed location operation. The browser uses file metadata when available and lists names on the tested qBittorrent 5.1.2 version. Older Web APIs can return an empty list for an unreadable directory, so an empty result says no entries are visible. Explicit upstream failures show an error and preserve manual entry. [Web API changelog](https://github.com/qbittorrent/qBittorrent/blob/master/WebAPI_Changelog.md#2170)
- **Next action at completion** — Repeat the live browse and recheck walkthrough when updating the supported qBittorrent version.

### Work history

- 2026-12-17 — The requester approved the screenshots for issue #27. The change is in commit `d503181` and is included in [PR #30](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/30) for `v0.2.0-beta.10`.
- 2026-12-17 — Removed the inline selector and its background directory requests from `src/web-ui/app/components/SaveLocationFields.vue`. Browse opens the proposed path and falls back to the current save path when the field is empty. Updated the related translations, styles, and user documentation. `tests/browser_recovery.py` verified read-only navigation, selection, and explicit confirmation in the desktop inspector and the phone details page. The offline Chrome suite and the live walkthrough with a disposable qBittorrent 5.1.2 profile passed. Captured desktop and phone screenshots with sample data.
- 2026-12-17 — Implemented and verified the save location browser and suggestions for issue #5.
