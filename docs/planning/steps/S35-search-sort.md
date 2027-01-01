# S35 Search and sort the torrent list

## Goal

Find torrents from partial words in any order and sort the complete result before paging. [Issue #40 and acceptance criteria](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/40) · [Milestone 0.3.0](https://github.com/damiano-cacchiarelli/torrent-web-manager/milestone/3) · proposed P2 · [F-02](../../product/features.md#f-02-torrent-dashboard) · [UC-02](../../product/use-cases.md#uc-02-browse-torrents).

## Context at the start of this step

[S05](S05-dashboard.md) and [S19](S19-ui-redesign-integration.md) supply the dashboard. [Dashboard.vue](../../../src/web-ui/app/Dashboard.vue) searches for a contiguous substring and slices matches in client order. [dashboard-query.js](../../../src/web-ui/app/dashboard-query.js) carries the query, filters and pagination through details. The [S03](S03-api-contracts.md) list lacks addition time and total size. Preserve [S33](S33-bulk-actions.md) selection by hash and [S34](S34-status-filters.md) instance counts. Keep [D-01](../../development/decisions/D-01.md), [D-02](../../development/decisions/D-02.md) and [D-07](../../development/decisions/D-07.md).

## Implementation tasks

- [x] Review an interactive desktop and phone mockup in both languages and themes.
- [x] Record the [maintainer's design decision](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/40#issuecomment-8258107771) before application changes.
- [x] Save a default order in Settings following the [S21](S21-settings-language.md) browser preference pattern. Keep explicit list orders independent.
- [x] Expose optional addition time and total size from the existing client read. Check incomplete responses.
- [x] Combine local search, filters and stable sorting before pagination. Preserve selection and round trips through details.
- [x] Integrate the approved controls, keyboard behavior and translations.
- [x] Automate the issue scenarios, update the affected guides and check the [definition of done](../../development/documentation.md#definition-of-done).
- [x] Record functional acceptance of the tested PR revision.

## Validation and completion criteria

Verify every issue criterion with more than 20 rows, tied and missing values, both directions, refresh, reset, cancellation and details. Confirm no request per keystroke or torrent and no change to the client queue. Check desktop, 320, 375 and 390 CSS pixels with active filters and sort, keyboard and touch, English and Italian, light and dark.

## Implementation record

- **Design proposal** — Open the [standalone preview](../../development/previews/search-sort.html) in a browser. The HTML file includes the dashboard styles and sample data. Without JavaScript it shows a static example. The top bar switches language and theme. Sort opens a dialog with five fields and a qBittorrent order option. Apply commits the choice. Cancel and Escape discard edits. The button and summary identify a custom order. Date and size appear under each name when used for sorting.
- **Walkthrough** — Search for `DESKTOP ubuntu` to find only the desktop image. Try `caffe mondo` for two accented names. Clear the query, choose Downloading and Media, then type `studio session` for 30 results. On page two choose Name, Z–A and Apply. Episode 30 moves to the top of page one. Reopen Sort, change the field and press Escape. Check focus and order. Choose qBittorrent order and Apply to restore Episode 1. Clearing just the query keeps both filters.
- **Preview validation** — Chrome with Playwright passed at 320, 375, 390, 640, 641, 864, 865, 1024, 1025 and 1440 CSS pixels in English and Italian, light and dark. Checked single-row fit with both badges, 44px targets, accessible labels, touch, arrow keys, Escape and focus return. With 66 synthetic rows, checked reversed and partial terms, accents, mixed separators, whitespace, no results, both directions for every field before pagination, numeric names, tied dates, missing values last, reset, selection identity and simulated refresh and detail return.
- **Mockup scope** — Four representative statuses, a selection count and simplified details. Refresh redraws the same fixtures. Use the built application to test Settings and real client reads.
- **Changed files** — `src/clients/base_client.py` and `src/clients/qbittorrent/qbitttorrent_client.py` add optional Unix seconds and byte counts to the existing torrent info read. In `src/web-ui/app/`, `torrent-list.js` defines the choices, matching and comparison rules. `Dashboard.vue`, `dashboard-query.js`, `SettingsPage.vue`, `components/TorrentSort.vue`, `components/AppIcon.vue`, both dictionaries and the shared stylesheet implement the controls. `components/TorrentDetails.vue` delays automatic inspector reads for intermediate search matches.
- **Decisions** — Settings uses a single native selector below Language. Keep the default local to the browser. A valid URL order wins, including explicit client order when the saved preference differs. Missing or invalid settings fall back to client order. A failed save shows an error. The dashboard sorts a filtered copy without changing the qBittorrent queue.
- **Documentation impact** — Updated the README, [coverage](../plan.md#requirement-coverage), tracker, product requirements, use cases, user settings and torrents, UI, API, architecture, testing and Unreleased. No migration or operator configuration is needed.
- **Local verification** — The [documented checks](../../development/testing.md) passed with Python 3.14 and Chrome. Dependency check, 76 unit tests including `tests/test_workflows.py`, Vite production build, 423 matching translation keys and parameters, both browser suites, structural checks and documentation impact reviews passed without outstanding exceptions. The live test compared both fields with the disposable client. The offline [sort scenarios](../../../tests/browser_sort.py) checked 125 fixtures, 60 matching rows, all ten directions, cancellation, focus, invalid defaults, blocked storage, selection across pages, explicit client order on reload and return, and layouts at 320, 375, 390, 640, 641, 1025 and 1440 px. Reviewed the Italian screens at 320 px. The [status check](../../../tests/browser_preferences.py) now includes Sample 001 among matches for the partial term 01.
- **Functional acceptance** — On 2027-01-01 the maintainer reported that everything worked in the [PR #46 preview](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/46) and authorized merging into `develop`. The [publication run](https://github.com/damiano-cacchiarelli/torrent-web-manager/actions/runs/52992537308) identifies the tested tag `pr-46` as `pr-46-3dc1da0bc831` from `3dc1da0bc8310de2fa058841e5494cb44459050f`. The maintainer gave overall acceptance without specifying a device or client version.
- **Next action** — After final review and successful checks, merge PR #46 into `develop`. Verify the integrated image before closing #40 and retiring its preview. No release is scheduled by this decision.

### Work history

- 2026-12-31 — The maintainer selected #40. Started the design on `feature/40-search-sort` from `develop` at `b6614d5`.
- 2026-12-31 — Reproduced the missing stylesheet in a standalone copy of `6e134ac`. Embedded the dashboard styles in `docs/development/previews/search-sort.html`. Offline Chrome made no subrequests. Screenshots matched the original with its stylesheet at all ten widths above. Checked search, sorting, language and theme at 320, 375, 390 and 1440 px, and the static example without JavaScript at 320, 390 and 1440 px.
- 2026-12-31 — Verified that a sandboxed preview could block form submission. Apply now closes the dialog directly. Confirmed sorting by date in a frame with form submission disabled.
- 2026-12-31 — The maintainer approved `87cac24` and requested a default order in Settings. Opened Draft PR #46 into `develop` for milestone 0.3.0.
- 2026-12-31 — Implemented the approved design and browser preference. Verified local workflows and submitted the application revision for CI. Functional acceptance remains open.
- 2027-01-01 — Recorded acceptance of `3dc1da0` on PR #46 and completed S35. Only this record and the tracker changed after acceptance.
