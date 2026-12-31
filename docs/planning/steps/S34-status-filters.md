# S34 Align dashboard status filters and counts

## Goal

Align [F-02](../../product/features.md#f-02-torrent-dashboard) and [UC-02](../../product/use-cases.md#uc-02-browse-torrents) with the qBittorrent WebUI while keeping the Queued filter and existing row labels. [Issue #41 and acceptance criteria](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/41) · [0.3.0](https://github.com/damiano-cacchiarelli/torrent-web-manager/milestone/3) · P1.

## Context at the start of this step

[S03](S03-api-contracts.md) exposes the raw state and one presentation group. [S05](S05-dashboard.md) uses that group for quick views and counts. [S19](S19-ui-redesign-integration.md) supplies the workbench. Keep the active instance from [D-01](../../development/decisions/D-01.md), client compatibility from [D-02](../../development/decisions/D-02.md) and navigation from [D-07](../../development/decisions/D-07.md). Search changes and sorting remain in [#40](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/40).

## Implementation tasks

- [x] Reproduce the discrepancy and prepare an [interactive mockup](../../development/previews/status-filters.html).
- [x] Record the [maintainer's design approval](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/41#issuecomment-8234293289) before implementation.
- [x] Include both transfer rates in the existing list read and define missing rate behavior.
- [x] Share independent matches between quick views, counts and results. Group the 15 options in both languages.
- [x] Verify the issue checklist with fixtures and a disposable qBittorrent profile.
- [x] Update affected guides and check the [definition of done](../../development/documentation.md#definition-of-done).
- [x] Record functional acceptance of the PR image.

## Validation and completion criteria

Check every filter against row identities and instance counts. Include the 104-row case, legacy states, rounding, rate changes, failed reads, stop, removal, pagination and return from details. Verify keyboard and touch on both layouts and themes. Compare with the WebUI and explain any differences.

## Implementation record

- **Baseline** — Running the existing JS matcher with three stalled uploads, 32 queued uploads, 68 stopped uploads and one metadata download returned 3 seeding and 103 completed. The [5.3.2 matcher](https://github.com/qbittorrent/qBittorrent/blob/release-5.3.2/src/webui/www/private/scripts/dynamicTable.js#L1637-L1695) includes queued and checking uploads in Seeding. Its [counters](https://github.com/qbittorrent/qBittorrent/blob/release-5.3.2/src/webui/www/private/scripts/client.js#L696-L721) ignore category and search. Use positive speed in either direction even with [5.1.2](https://github.com/qbittorrent/qBittorrent/blob/release-5.1.2/src/webui/www/private/scripts/dynamicTable.js#L1460-L1522), whose activity rule also depends on state.
- **Design** — Open the mockup locally. It starts on Seeding with 35 results. Select Queued, go to page two, search for Ubuntu and choose Linux. Expect eight matches, 32 queued and 35 seeding. The simulated metadata download is the only active transfer. The top bar switches language and theme for review.
- **Validation** — Chrome via Playwright at 320, 390, 640, 641, 864, 865, 1024, 1025 and 1440 px passed in Italian/light and English/dark. Checked the 15 totals, quick views, keyboard selection, Escape and focus, touch targets, paging, combined filters and horizontal fit.
- **Documentation impact** — Added the mockup and S34 to planning and coverage. Updated product, torrent, UI, API, architecture and testing guides and Unreleased. Structural checks and both impact reviews passed without exceptions.
- **Changed files** — `src/clients/base_client.py` and `src/clients/qbittorrent/qbitttorrent_client.py` supply rates from the same read, defaulting missing or invalid values to zero. `src/web-ui/app/torrent-status.js` defines the 15 predicates. `Dashboard.vue`, `StatusFilter.vue`, `AppIcon.vue`, the dictionaries and shared CSS implement the approved menu and counters.
- **Application validation** — Dependency check, 76 Python tests including `tests/test_workflows.py`, Vite production build and both [browser walkthroughs](../../development/testing.md) passed in Chrome. `tests/browser_preferences.py` verified the state matrix and 104 torrents with 35 seeding, 103 completed, 36 running, 68 stopped and 32 queued. It also checked rates, keyboard and touch, combined filters, retained counts on failure and return from details. `tests/browser_recovery.py` checked stop and removal. The [live comparison](../../development/testing.md#dashboard-status-filters) matched the 5.1.2 WebUI names and counts below. Checked the built UI at 320, 390, 1025 and 1440 px in both languages and themes. The 5.3.2 rules were verified against source and synthetic data.
- **Functional acceptance** — On 2026-12-31 the maintainer [confirmed the filters work](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/45#issuecomment-8253040491) on [PR #45](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/45) version `pr-45-40bb2e769ed9` at `40bb2e769ed99e2a14b4315dc6bc433ccbf96d78`. The [preview record](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/45#issuecomment-8238623784) includes the verified AMD64 and ARM64 index and CI evidence. The maintainer did not specify a device or client version.
- **Next action** — The maintainer authorized merging PR #45 into `develop` after final review and successful checks. Verify the integrated image before closing #41 and retiring the preview. No release is scheduled by this decision.

### Work history

- 2026-12-30 — The maintainer selected #41. Started the design on `fix/41-status-filters` from `develop` at `e9f228e`.
- 2026-12-30 — Submitted mockup `5006682` for design review. The documentation checks passed with no outstanding warnings. Using the disposable profile from `tests/live_profile.py` with queueing enabled, one active slot and three complete private fixtures, qBittorrent 5.1.2 (Web API 2.11.4) reported one stalled and two queued uploads, all at zero speed. The WebUI showed all three rows under Seeding, with Completed 3, Running 3, Inactive 3 and Stalled 1. The updated dashboard matched these results and counted two queued uploads.
- 2026-12-30 — The maintainer approved the mockup. Implemented the filters and verified the issue scenarios locally. Functional review remains open.
- 2026-12-31 — Recorded functional acceptance of `40bb2e7` and completed S34 for milestone 0.3.0. Only this record and the tracker changed after acceptance.
