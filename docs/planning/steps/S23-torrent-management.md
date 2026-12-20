# S23 Stop and remove torrents from details

[F-02](../../product/features.md#f-02-torrent-dashboard) · [UC-02](../../product/use-cases.md#uc-02-browse-torrents) · [UC-03](../../product/use-cases.md#uc-03-add-a-torrent) · [Issue #2](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/2)

## Implementation tasks

- [x] Stop an existing torrent and show the stopped or paused state reported by qBittorrent.
- [x] Confirm removal by name and preserve downloaded data on the qBittorrent host.
- [x] Update the list and details after a confirmed change. Report rejections, connection failures, and operations that remain unconfirmed.
- [x] Verify keyboard, touch-sized controls, and cancellation in the browser. Confirm file preservation on a disposable qBittorrent instance.

## Implementation record

- **Changed files** — `src/api/torrents.py` and the client adapter implement `POST /api/torrents/{torrent_hash}/stop` and `POST /api/torrents/{torrent_hash}/remove` for one configured instance and hash. `TorrentDetails.vue`, `Dashboard.vue`, `DetailsPage.vue`, the shared stylesheet, and the English and Italian dictionaries implement and localize the controls, confirmation, and feedback.
- **Validation** — The Vite production build, all 29 Python unit tests, and the offline Chrome suite passed. Browser checks exercised client rejection, loss of connection, saved filters, keyboard cancellation and focus, and phone widths of 320px, 375px, and 390px plus landscape at 125% text size. The disposable qBittorrent 5.1.2 walkthrough stopped two synthetic torrents, cancelled and then confirmed both removals, and verified the downloaded files byte for byte. Captured light desktop and dark phone screenshots. The dialog's title, description, and destructive action each passed 4.5:1 contrast in both appearances.
- **Decisions** — Removal always keeps the data by passing `delete_files=False`. The pinned wrapper uses the appropriate stop or pause command. The API reads back the torrent state or absence after submission and distinguishes a confirmed result from a pending one. The browser refreshes client data and shows the reported error if a write fails. The removal dialog uses the native modal, starts focus on Cancel, and uses the existing Slate Blue error colors for confirmation. [Pinned adapter API documentation](https://qbittorrent-api.readthedocs.io/en/v2025.11.1/apidoc/torrents.html)
- **Next action at completion** — Keep the desktop and phone stop and removal checks in the live qBittorrent walkthrough when updating supported client versions.

## Work history

- 2026-12-17 — Implemented and verified the shared controls in commit `8c8ab75` on `feature/25-27-simplify-controls`.
- 2026-12-17 — The requester approved the screenshots. Opened [PR #30](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/30) with issues #25 and #27 for `v0.2.0-beta.10`. [Release guide](../../development/releases.md)
