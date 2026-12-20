# S20 Align the rendered UI with the approved mockup

## Goal

Resolve the visual differences identified in the review of `v0.2.0-beta.4`, using the approved Slate Blue preview. [Approved mockup](../../development/previews/ui-redesign.html) · [Interface guide](../../development/ui-guide.md) · [S19 integration](S19-ui-redesign-integration.md)

## Checklist

- [x] Apply consistent status and progress colors and add the dashboard action and shortcut icons.
- [x] Match the inspector and dedicated detail view to the approved visual hierarchy while keeping the existing torrent actions available.
- [x] Refine mobile spacing, table readability, and the menu. Align the Settings and Media tasks panels with the desktop dashboard.
- [x] Validate the rendered UI, run the browser workflows, and prepare the next prerelease.

## Implementation record

- **Changed files** — `Dashboard.vue`, `TorrentDetails.vue`, the shared stylesheet, and `AppIcon.vue` implement the matching icons, state colors, and detail hierarchy. The header, Settings, and Media tasks use the adjusted responsive layout. Translations and browser checks cover the revised controls.
- **Decisions** — Use the normalized torrent state group for colors and keep the client-reported state label next to the colored badge. Preserve theme preferences, version, pagination, and the existing torrent and task actions. The task form groups optional metadata behind a disclosure.
- **Validation** — The Vite production build, all 22 Python tests, and Chrome walkthroughs with offline fixtures and a disposable qBittorrent profile passed. Browser checks verified the four desktop filter icons, matching progress and status colors in both appearances, a tinted detail header, and the one-line Italian progress heading at 320 and 390 CSS pixels. Reviewed the dashboard and detail layouts at 1440 and 390 pixels and the alignment of Settings and Media tasks.
- **Next action at completion** — Publish `v0.2.0-beta.5` from the tested integration commit. [Release guide](../../development/releases.md)
