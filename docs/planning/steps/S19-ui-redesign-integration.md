# S19 Integrate the approved UI redesign in Vue

## Goal

Bring the approved Slate Blue layout into the Vue frontend. Use the approved preview for design and the product wiki for functional acceptance. [Interface guide](../../development/ui-guide.md) · [Approved mockup](../../development/previews/ui-redesign.html) · [Use cases](../../product/use-cases.md)

## Context at the start of this step

The Vue frontend uses separate HTML entry points and shares the navigation and version controls through `AppHeader`. This step placed Appearance in Settings. S21 moved the shared language selector there as well. The dashboard inspector and the dedicated page share `TorrentDetails`. [Shared header](../../../src/web-ui/app/components/AppHeader.vue) · [Dashboard](../../../src/web-ui/app/Dashboard.vue) · [Torrent details](../../../src/web-ui/app/components/TorrentDetails.vue) · [Media tasks](../../../src/web-ui/app/TasksPage.vue) · [Settings](../../../src/web-ui/app/SettingsPage.vue) · [Vite build](../../../src/web-ui/vite.config.js) · [S21](S21-settings-language.md)

## Checklist

- [x] Integrate the sidebar and the mobile hamburger menu with **Torrents**, **Media tasks**, and **Settings** as the three destinations. Preserve keyboard focus behavior, English and Italian labels, the language selector, and access to the build version link.
- [x] Add Settings to the built frontend. Move **Appearance** there, preserve the saved browser preference, and apply **System**, **Light**, or **Dark** consistently in every view.
- [x] Put search, quick views, category and status filters, refresh, addition, and pagination on the torrent dashboard. Keep file operations with the torrent details and task actions on the media task page.
- [x] Use the inspector on wide screens and keep dedicated torrent links available on every layout. Preserve filters, page size, page number, and the active instance on return from details.
- [x] Build the frontend and verify all browser workflows against the existing API and data contracts. Record the results before considering a beta.

## Validation

- Run `npm --prefix src/web-ui run build` and the existing [offline browser checks](../../development/testing.md#offline-checks). Verify that the built Settings entry point loads directly and from every other page.
- Check the menu and inspector transitions at `864px`/`865px` and `1024px`/`1025px`. Walk through the layout at `320px`, `390px`, and desktop in light and dark appearances. Use keyboard navigation, Escape, and touch.
- Start with a saved theme from the current frontend, change it in Settings, and verify navigation, reload, and the system preference. Repeat the main walkthroughs in English and Italian.
- Verify successful and failed client reads, combined filters with pagination, returning from details, adding a torrent, rename, recheck, reseeding, and all media task actions. Use the existing offline fixtures and a disposable qBittorrent profile for workflows that require a live client.

## Implementation record

- **Decisions** — Follow the approved navigation and appearance placement. Retain the existing routes, query parameters, and API and storage contracts. [D-07](../../development/decisions/D-07.md)
- **Changed files** — `src/web-ui/` contains the shared navigation and palette, the revised dashboard and detail layouts, and the Settings entry point. The browser checks and container smoke test exercise the new entry point.
- **Validation** — The Vite production build, all 22 Python tests, and both Chrome browser suites passed. The Windows walkthrough used a disposable qBittorrent profile for connection, filtering, local torrent URL and magnet addition, renaming, rechecking, and reseeding. The runs also exercised media task persistence during a client outage, saved theme migration, English and Italian, menu keyboard behavior, and layout transitions at the documented breakpoints. Reviewed the built dashboard and menu at desktop and mobile widths and inspected Settings in dark mode.
- **Publication** — The integrated redesign shipped in `v0.2.0-beta.4`. [PR #19](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/19) · [Prerelease](https://github.com/damiano-cacchiarelli/torrent-web-manager/releases/tag/v0.2.0-beta.4)
- **Next action at completion** — Apply the dashboard and detail refinements recorded in S20. [S20](S20-ui-mockup-polish.md)
