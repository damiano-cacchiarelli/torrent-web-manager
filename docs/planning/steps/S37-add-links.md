# S37 Select a category and add multiple links

## Goal

Deliver [#33 and its acceptance criteria](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/33) with one magnet or HTTP(S) URL per line. [Milestone 0.3.0](https://github.com/damiano-cacchiarelli/torrent-web-manager/milestone/3) · [F-03](../../product/features.md#f-03-torrent-addition) · [UC-03](../../product/use-cases.md#uc-03-add-a-torrent) · [Approved layout](S36-add-dialog-design.md)

## Implementation

- [x] Read configured categories from qBittorrent, including empty ones, and use the existing optional category on each add request.
- [x] Send up to 50 non-empty lines in sequence. Report duplicates, invalid lines, pending confirmation and rejection independently.
- [x] Preserve rejected input and category in the dialog. Reconcile uncertain outcomes using a read-only refresh. Reuse the session that disables automatic replay of ambiguous writes.
- [x] Add and remove qBittorrent categories from Settings. Confirm removal with the torrent count and protect parent categories.
- [ ] Record functional acceptance of the tested revision.

## Validation and decisions

The browser uses the existing link endpoint and keeps the submission in the current page. Categories come from the active instance. The existing dashboard filter discovers the newly populated category after a refresh. The dialogs use the shared English and Italian messages and theme controls.

- 2027-01-01 — Based the work on `develop` at `6970d1a9681b428c35df26d0d3b1c1f19cbacdb4`. Implemented the shared dialog on `feature/33-39-torrent-addition`. The add path is in `src/api/torrents.py`, the qBittorrent adapter and `src/web-ui/app/components/AddTorrent.vue`.
- The Vite build, Python unit suite, and offline and live Chrome walkthroughs passed. qBittorrent 5.1.2 assigned a magnet to a previously empty category while the browser recovered an unexpected response with one add request. The offline checks verified the category filter, partial outcomes, failure fallback, keyboard dismissal and the 320px layout.
- The [user guide](../../user/torrents.md#add-a-torrent), [API reference](../../development/api.md) and [coverage table](../plan.md#requirement-coverage) describe the behavior. See the [testing guide](../../development/testing.md#torrent-addition) for the disposable walkthrough.
- 2027-01-01 — The maintainer tried the initial [PR #48](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/48) preview and requested category management. Approved the Settings design using qBittorrent as the source of categories. Implemented the panel with direct counts, a removal confirmation, a stale-count check and a guard for parent categories. The new revision requires functional acceptance.
- The Vite build, documentation checks and 83 Python tests passed. The live browser test created a category on qBittorrent 5.1.2, assigned a downloaded torrent to it, cancelled removal with Escape at 320 CSS pixels and then confirmed removal. The torrent appeared as uncategorized and its data matched the seed bytes.
- The maintainer reported that confirming removal on a phone opened the keyboard. The confirmation now focuses the remove button before opening and returns focus to the panel heading if the row is gone. The touch regression also covers a category name draft that already has focus.

## Next action

Record maintainer acceptance of the tested revision. The local walkthrough used emulated phone viewports. Repeat the workflow with the maintainer's device and configured categories during acceptance.
