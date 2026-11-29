# S05 Dashboard search and filtering

## Goal

Complete torrent consultation with search, combined filters, status views, and clear data freshness. [F-02](../../wiki/features.md#f-02-torrent-dashboard) · [UC-02](../../wiki/use-cases.md#uc-02-browse-torrents)

## Context and entry points

The dashboard already renders the main torrent fields. Extend that screen and retain navigation to torrent details. [Dashboard](../../../src/web-ui/index.html), [dashboard script](../../../src/web-ui/resources/js/index.js), [browser API](../../../src/web-ui/resources/js/api.js), [torrent routes](../../../src/api/torrents.py)

## Design reference

- [x] Adopt the [Slate Blue workbench](../previews/torrent-workbench.html) as the dashboard design reference. On wider screens, keep the list and details side by side. On phones, show details in a dedicated view and restore search and filters when returning to the list.

Use the [interface guide](../ui-guide.md#layout-and-navigation) when extending the workbench layout and when adding list controls and feedback.

## Implementation tasks

- [x] Present the torrent list and selected details side by side on wider screens. Keep the detail URL usable directly and as the primary route on phones.
- [x] Add a name search field, category and status filters, and quick views for errors, checking, and seeding.
- [x] Define predictable combined filtering using S03 state groups. Cover uncategorized torrents and unknown states.
- [x] Add explicit refresh behavior and the last-success timestamp, preserving the current search and filter selection after refresh.
- [x] Show distinct states for a genuinely empty instance, zero filter matches, initial load failure, and a failed refresh of previously loaded data.
- [x] Keep torrent details accessible from a labeled link and preserve the active instance when navigating.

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
- **Next action** — Retain these checks in the integrated S12 walkthrough.

### Work history

- 2026-11-21 — Adopted the Slate Blue workbench as the dashboard design reference.
- 2026-11-21 — Applied the workbench layout to the dashboard and shared the detail view with the standalone page.
- 2026-11-21 — Implemented and verified the scope above in the working tree.
