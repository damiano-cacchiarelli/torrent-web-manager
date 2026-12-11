# S19 Integrate the approved UI redesign in Vue

## Goal

Bring the approved Slate Blue layout into the Vue frontend. Use the approved preview for design and the product wiki for functional acceptance. [Interface guide](../ui-guide.md) · [Approved mockup](../previews/ui-redesign.html) · [Use cases](../../wiki/use-cases.md)

## Context and entry points

The current Vue frontend shares its theme, language, and version controls through `AppHeader` and uses separate HTML entry points. The dashboard inspector and the dedicated page share `TorrentDetails`. [Shared header](../../../src/web-ui/app/components/AppHeader.vue) · [Dashboard](../../../src/web-ui/app/Dashboard.vue) · [Torrent details](../../../src/web-ui/app/components/TorrentDetails.vue) · [Media tasks](../../../src/web-ui/app/TasksPage.vue) · [Vite build](../../../src/web-ui/vite.config.js)

## Checklist

- [ ] Integrate the sidebar and the mobile hamburger menu with **Torrents**, **Media tasks**, and **Settings** as the three destinations. Preserve keyboard focus behavior, English and Italian labels, the language selector, and access to the build version link.
- [ ] Add Settings to the built frontend. Move **Appearance** there, preserve the saved browser preference, and apply **System**, **Light**, or **Dark** consistently in every view.
- [ ] Put search, quick views, category and status filters, refresh, addition, and pagination on the torrent dashboard. Keep file operations with the torrent details and task actions on the media task page.
- [ ] Use the inspector on wide screens and keep dedicated torrent links available on every layout. Preserve filters, page size, page number, and the active instance on return from details.
- [ ] Build the frontend and verify all browser workflows against the existing API and data contracts. Record the results before considering a beta.

## Validation

- Run `npm --prefix src/web-ui run build` and the existing [offline browser checks](../../../README.md#running-the-checks). Verify that the built Settings entry point loads directly and from every other page.
- Check the menu and inspector transitions at `864px`/`865px` and `1024px`/`1025px`. Walk through the layout at `320px`, `390px`, and desktop in light and dark appearances. Use keyboard navigation, Escape, and touch.
- Start with a saved theme from the current frontend, change it in Settings, and verify navigation, reload, and the system preference. Repeat the main walkthroughs in English and Italian.
- Verify successful and failed client reads, combined filters with pagination, returning from details, adding a torrent, rename, recheck, reseeding, and all media task actions. Use the existing offline fixtures and a disposable qBittorrent profile for workflows that require a live client.

## Implementation record

- **Decisions** — Follow the approved navigation and appearance placement. Retain the existing routes, query parameters, and API and storage contracts. [D-07](../decisions.md#d-07-navigation-and-appearance)
- **Validation** — Prototype checks and design approval are recorded in S18. Integration checks are pending. [S18](S18-ui-redesign-preview.md)
- **Next action** — Start with the shared Vue navigation and extract the existing appearance handling for the Settings page.
