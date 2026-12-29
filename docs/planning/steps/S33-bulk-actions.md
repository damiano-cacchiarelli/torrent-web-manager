# S33 Multiple torrent selection and bulk actions

## Goal

Review a fixed set of torrents across pages, stop them, remove them while keeping their data or move and recheck them. Track each result independently of the browser. [Issue #38 and acceptance criteria](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/38) · [0.3.0](https://github.com/damiano-cacchiarelli/torrent-web-manager/milestone/3) · P2.

## Context at the start of this step

Extend [S05](S05-dashboard.md), [S09](S09-reseeding.md), [S22](S22-save-location-browser.md) and [S23](S23-torrent-management.md) for [UC-02](../../product/use-cases.md#uc-02-browse-torrents), [UC-05](../../product/use-cases.md#uc-05-reuse-existing-data-for-seeding) and [UC-06](../../product/use-cases.md#uc-06-force-a-recheck). Preserve [D-04](../../development/decisions/D-04.md) path preconditions and [D-05](../../development/decisions/D-05.md) evidence requirements.

## Implementation tasks

- [x] Review the [interactive preview](../../development/previews/bulk-actions.html) and record [design approval](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/38#issuecomment-8094521814).
- [x] Persist groups and items. Verify dispatch, readback, duplicate prevention, cancellation, connection loss, restart and retry.
- [x] Integrate selection, review, confirmations, folder browsing and operation progress in both languages.
- [x] Exercise the issue scenarios with synthetic data and a disposable qBittorrent profile.
- [x] Check the [definition of done](../../development/documentation.md#definition-of-done) and record documentation impact.
- [x] Record functional acceptance of the integrated feature.

## Validation and completion criteria

Repeat the issue checklist against the running application. Include single-torrent regressions, file preservation and evidence for each observed check. Obtain functional acceptance separately from the design decision.

## Implementation record

- **Design** — Open the preview locally. Select the first five rows and preview /data/library for two eligible torrents and three exclusions. Refresh adds an unselected arrival. The preview simulates one group in memory.
- **Validation** — Local Playwright checks in Chrome passed at 320, 390, 640, 641, 864, 865, 1024, 1025 and 1440 px. Reviewed both languages and themes. Checked touch scrolling, cancellation, long press, tap, Shift-click, Space, Escape, hidden targets, removal focus and simulated queue recovery. Capturing the release click prevented a long press from selecting the entire page.

- **Changed files** — `src/api/bulk.py` and `router.py` expose previews, commands and history. `src/main.py`, `src/services/bulk.py` and `bulk_storage.py` run and recover a serial queue. The client manager, qBittorrent adapter and log events isolate transport behavior and operation IDs. `Dashboard.vue`, `bulk-selection.js`, `components/BulkActions.vue`, `components/BulkToolbar.vue`, both dictionaries and `index.css` integrate the controls.
- **Decisions** — [D-04](../../development/decisions/D-04.md) and [D-05](../../development/decisions/D-05.md) cover movement and durable observation. Use one worker and one active item per instance. Appending `.bulk.sqlite3` to the task path keeps task restores independent of queue recovery. A stopped service resumes from committed phase claims.
- **Verification** — Python dependency check and 75 unit tests passed, including 12 in `tests/test_bulk.py`. Vite production build and [offline and live browser checks](../../development/testing.md#bulk-operations) passed in Chrome. The offline selection fixture had 125 rows. The live qBittorrent 5.1.2 profile stopped two active torrents, reported one already stopped, moved two and rechecked the group including one at the target. Closing the page preserved progress. Cancelling removal preserved the group. Confirming with two hidden rows kept all three files byte-for-byte identical. The second group recovered its original item IDs and both destinations across a manager process restart. Brief checks that escaped observation remained unconfirmed.
- **Isolation correction** — An early worker shared the task engine during archive tests. Verified and removed three sets of ten generated tasks and the two empty queue tables from the local database. SQLite integrity passed. Queue storage now has its own file and engine. Archive tests point at a temporary task path.
- **Documentation impact** — Updated requirements, coverage, use cases, dashboard instructions, UI, API, architecture, decisions, configuration, backup, security, testing and Unreleased. Structural checks and both impact reviews passed without outstanding exceptions.
- **Functional acceptance** — On 2026-12-29 the maintainer accepted `pr-43-4d056dea8179` at `4d056dea81794d1ddbbbfa822aa232b423882954`. [PR #43](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/43) records the decision and the [preview and CI evidence](https://github.com/damiano-cacchiarelli/torrent-web-manager/actions/runs/52605464007). The maintainer gave overall acceptance. No device or storage test details were supplied.
- **Next action** — The maintainer authorized merging PR #43 into `develop` once the final review and checks pass. Verify the published integration image before closing #38 and retiring the preview.

### Work history

- 2026-12-26 — Started from develop at `24ad325`. The maintainer selected #38 and approved the design before application implementation.
- 2026-12-26 — Recorded the approved preview and requirement coverage in `9802bcb`. Integrated the feature on `feature/38-bulk-actions` and verified the workflows locally.
- 2026-12-26 — Built and tested the local Docker preview from `07dfc64e73f14e1fc157d220b4829d6477e4c49b`. Retired its container, network, disposable volumes, local image and temporary files. Opened [Draft PR #43](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/43) into `develop` for milestone 0.3.0. Follow the [isolated preview guide](../../development/preview-environments.md#pull-a-pr-image) with `ghcr.io/damiano-cacchiarelli/torrent-web-manager:pr-43`. Verify the image revision against the latest PR head before functional testing.
- 2026-12-26 — Applied maintainer feedback in Dashboard.vue and index.css. Through 40rem, Refresh and Operations align with the title, Add torrent has its own row and the selection toggle stays beside the list heading. Updated both guides and browser_bulk.py. Built the UI and checked Chrome layouts in English and Italian, including accessible names and 44px controls. Physical phone acceptance remains pending.
- 2026-12-27 — The maintainer approved the responsive C3 design for #38 after reviewing local mockups. This replaces the original bottom bar requirement. Keep both selection scopes, review counts and Actions in one sticky toolbar above the list. Through 40rem, expand described buttons below the counts. Use an anchored menu on larger screens. The mockups remain local.
- 2026-12-27 — Verified the Vite build, unit suite, offline Chrome walkthrough and live disposable client walkthrough. Extended `tests/browser_bulk.py` to cover focus return, keyboard navigation, outside clicks, sticky positioning and switching layouts while open. Inspected the built UI at 320, 390, 641 and 1366px. Test the refreshed PR image on a physical phone and the intended storage before functional acceptance.
- 2026-12-27 — Applied maintainer feedback to Dashboard.vue, BulkActions.vue, BulkToolbar.vue and index.css. A single exit cross now replaces Select in the list heading on all screens. Updated the user, UI and testing guides and browser_bulk.py. The Vite build, all 75 unit tests, offline Chrome and the live disposable client walkthrough passed. Checked exit after a long press at 320px and inspected the 1366px layout. Verify the refreshed PR image on a physical phone before acceptance.
- 2026-12-27 — Applied maintainer feedback in Dashboard.vue. Use the same icon and label layout for Select and Exit selection, hiding the labels visually through 40rem. Updated browser_bulk.py and the user, UI and testing guides. Verified the Italian heading at 320, 640, 641 and 1366px. The Vite build, all 75 unit tests and both Chrome walkthroughs passed. Physical phone acceptance remains pending.
- 2026-12-29 — The maintainer requested reversible scope selection. Select page and All items now deselect a fully selected group and select the whole group from a partial selection. Selections outside the group are preserved. Removing the last selected torrent closes selection mode. Updated browser_bulk.py, both languages, the affected guides, UC-02 and Unreleased. The Vite build, all 75 unit tests and the focused Chrome walkthrough passed, including filtered results, retained off-page selections and focus return on touch. Verify the refreshed PR image before functional acceptance.
- 2026-12-29 — The maintainer removed the automatic exit at zero selected. Keep selection mode active when a scope or row is deselected, Clear selection is used or refresh drops the last selected torrent. Keep the scope buttons available and disable group actions at zero. Updated the guides, UC-02, Unreleased and browser_bulk.py. The Vite build, all 75 unit tests and the focused Chrome walkthrough passed. Verify the refreshed PR image before functional acceptance.
- 2026-12-29 — Recorded the maintainer's functional acceptance of PR #43 and completed S33 for milestone 0.3.0.
