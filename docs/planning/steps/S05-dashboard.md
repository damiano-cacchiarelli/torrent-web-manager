# S05 Dashboard search and filtering

## Goal

Complete torrent consultation with search, combined filters, status views, and clear data freshness. [F-02](../../product/features.md#f-02-torrent-dashboard) · [UC-02](../../product/use-cases.md#uc-02-browse-torrents)

## Context at the start of this step

The dashboard already renders the main torrent fields. Extend that screen and retain navigation to torrent details. [Dashboard](../../../src/web-ui/index.html), [dashboard component](../../../src/web-ui/app/Dashboard.vue), [browser API](../../../src/web-ui/app/api.js), [torrent routes](../../../src/api/torrents.py)

## Design reference

- [x] Adopt the [original Slate Blue workbench](../../development/previews/torrent-workbench.html) for the initial dashboard. On wider screens, keep the list and details side by side. On phones, show details in a dedicated view and restore search and filters when returning to the list.

The approved redesign and its responsive layout are recorded in the interface guide and S19. Preserve the filtering, pagination, and refresh behavior defined in this step. [Interface guide](../../development/ui-guide.md#layout-and-navigation) · [S19 integration](S19-ui-redesign-integration.md)

## Implementation tasks

- [x] Present the torrent list and selected details side by side on wider screens. Keep the detail URL usable directly and as the primary route on phones.
- [x] Add a name search field, category and status filters, and quick views for downloading, seeding, and errors.
- [x] Define predictable combined filtering using S03 state groups. Cover uncategorized torrents and unknown states.
- [x] Add explicit refresh behavior and the last-success timestamp, preserving the current search and filter selection after refresh.
- [x] Show distinct states for a genuinely empty instance, zero filter matches, initial load failure, and a failed refresh of previously loaded data.
- [x] Keep torrent details accessible from a labeled link and preserve the active instance when navigating.
- [x] Follow-up [#12](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/12): paginate filtered results, restore navigation state, and verify refresh and narrow layouts.
- [x] Follow-up [#26](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/26). Give names the full row width on phones and group status with progress beneath them. Verify mixed results and touch navigation at 320px and 390px, plus the desktop table and inspector.
- [x] Follow-up [#25](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/25). Remove the Checking shortcut from the Filters panel. Verify the Checking option in the status dropdown with mixed results on desktop and phones.
- [x] Follow-up [#31](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/31). Verify the four quick views, add the approved Status options and icons, and distinguish torrent activity in the list and details.
- [x] Verify desktop and mobile filtering, navigation, and status presentation in English and Italian, including legacy states and qBittorrent's completion semantics.

## Validation

Use a mixed list with repeated categories, uncategorized torrents, checking, queued, seeding, error, and unknown states. Check combined filters, case-insensitive name matching, zero matches, refresh after state changes, and recovery after an upstream error.

## Completion criteria

- Search and filters together show the matching torrent subset.
- Quick views use the agreed normalized states and can be cleared.
- Successful refreshes update data and freshness information. Failed refreshes retain the last-success timestamp.

## Implementation record

- **Changed files** — `src/web-ui/index.html` and `resources/js/index.js` implement combined name/category/state filtering, quick views and refresh timestamps.
- **Validation** — Chrome retained mixed-case search and category settings when returning from mobile details. The Errors quick view produced a distinct no-match state. A failed refresh kept the prior row and the successful timestamp.
- **Decisions and deviations** — State groups come from S03. Filters persist in URL parameters, including the standalone detail back link. A missing category has its own option.
- **Follow-up** — Include known and unknown states when adding filters.
- **Next action at completion** — Retain these checks in the integrated S12 walkthrough.

### Issue #26 implementation record

- **Changed files** — `src/web-ui/app/Dashboard.vue` retains the table roles and provides break opportunities after dots and underscores. `src/web-ui/resources/css/index.css` places the full-width name and category above the status badge and progress at widths up to `40rem`. `tests/browser_preferences.py` checks the table semantics, long names and metadata placement on phones. The interface guide documents the responsive layout.
- **Validation** — The Vite production build, all 25 Python unit tests, and the offline Chrome workflows passed. Browser checks at 320px and 390px covered short and long names, five states, horizontal overflow, keyboard focus, touch navigation, search, filters, pagination, and state restored after returning from details. Checked the switch at 640px and 641px and selected a torrent in the desktop inspector at 1440px. Captured light and dark screenshots with sample data for visual review.
- **Next action at completion** — Integrate the reviewed change into `develop` and publish the tested merge through the beta workflow. [PR #28](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/28) · [Release guide](../../development/releases.md)

### Issue #31 implementation record

- **Changed files** — `src/web-ui/app/Dashboard.vue`, `components/StatusFilter.vue`, and `torrent-status.js` define the eight status filters and synchronize quick views, query parameters, and pagination. The shared detail component, dictionaries, and stylesheet provide the localized activity labels and matching icons on both layouts.
- **Decisions** — Completed uses the qBittorrent state, including legacy `pausedUP`. The app uses the raw state and normalized group already returned by the API. Status uses a select-only combobox to show icons, with a visible label, keyboard navigation, and touch selection. Legacy URL values for Moving and Other open the general list.
- **Validation** — The Vite production build, all 29 Python tests, the offline Chrome suite, and the live workflow with a disposable qBittorrent 5.1.2 profile passed. The browser checks covered completion during checks, rounded percentages, legacy paused states, status transitions, keyboard and touch, and restoration from details. Reviewed the dashboard and details at 320px, 390px, and 1440px with synthetic torrents. Sampled status text and menu contrast was at least 5.86:1 across the two appearances.
- **Next action at completion** — After successful CI, integrate [PR #32](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/32) into `develop` and cut the beta from its verified merge. [Beta 11 milestone](https://github.com/damiano-cacchiarelli/torrent-web-manager/milestone/1) · [Release guide](../../development/releases.md)

### Work history

- 2026-12-18 — Assigned the beta 11 milestone to issue #31 and PR #32. The pull request container checks passed on revision `3d0f06e`.
- 2026-12-18 — Opened [PR #32](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/32) from implementation commit `a44ef5f` for `v0.2.0-beta.11`.
- 2026-12-18 — Implemented and locally verified the dashboard status review. The issue's completion and stopped filters matched the expected results across mixed API states.
- 2026-12-18 — Started issue #31 on `feature/31-torrent-statuses`. The issue records the approved quick views, Status options, icons, and row and detail labels.
- 2026-12-17 — The requester approved the screenshots for issue #25. The change is in commit `d503181` and is included in [PR #30](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/30) for `v0.2.0-beta.10`.
- 2026-12-17 — Removed the Checking shortcut from `src/web-ui/app/Dashboard.vue`. `tests/browser_preferences.py` verified that Status → Checking shows only matching torrents among mixed states and that clearing the filter restores the list at 1440px, 390px, and 320px. The Vite production build, all 25 Python unit tests, and the offline Chrome suite passed. Captured desktop and phone screenshots with sample data.
- 2026-12-17 — The requester approved the smartphone layout. Opened [PR #28](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/28) to integrate the change into `develop` for the next beta.
- 2026-12-17 — Implemented and verified the responsive rows for issue #26. Captured the smartphone list and details and the desktop inspector for review.
- 2026-12-17 — Started the smartphone layout follow-up on `feature/26-mobile-torrent-list`.
- 2026-12-10 — Started pagination on the Vue dashboard from S16.
- 2026-12-10 — Opened [PR #17](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/17) to integrate both follow-ups into `develop` for `v0.2.0-beta.3`.
- 2026-12-10 — Added client-side pagination after filtering in `Dashboard.vue`. Dashboard links carry the filters and pagination through `dashboard-query.js` and `DetailsPage.vue`. The dashboard defaults to 20 results and accepts 50 or 100. The production build and the offline browser test with 125 torrents verified page boundaries, filter resets, refresh clamping, empty and no-match states, and a return from details at 320 pixels. Next action is to publish the combined beta with S04 after the container checks.
- 2026-11-21 — Adopted the Slate Blue workbench as the dashboard design reference.
- 2026-11-21 — Applied the workbench layout to the dashboard and shared the detail view with the standalone page.
- 2026-11-21 — Implemented and verified the scope above in the working tree.
