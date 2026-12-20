# S21 Language preference in Settings

Move the language selector beside Appearance on desktop and mobile. [Issue #21](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/21) · [S04 shared UI behavior](S04-ui-foundation.md) · [S19 integration](S19-ui-redesign-integration.md)

## Checklist

- [x] Move the existing English and Italian selector from the shared header to Settings.
- [x] Preserve the saved selection and apply changes immediately and across navigation and reloads.
- [x] Verify both languages on desktop and mobile.

## Implementation record

- **Changed files** — `SettingsPage.vue` and `AppHeader.vue` move the native selector into a Language panel beneath Appearance. The stylesheet and locale dictionaries supply the layout and labels. `tests/browser_preferences.py` and `tests/browser_workflows.py` cover the new location and the shared header. The README and interface guide document where to find the selector.
- **Decisions** — Reuse `i18n.js` and its `torrent-web-manager.language` storage key so selections saved by earlier betas are read on upgrade.
- **Validation** — The Vite production build, all 22 Python tests, and the offline and disposable qBittorrent 5.1.2 browser suites passed. Chrome checked a saved Italian preference, switching in both directions at 1200 and 320 CSS pixels, persistence through navigation and reloads, cross-tab translation of task feedback, and the shared header on all four entry points.
- **Next action at completion** — Publish `v0.2.0-beta.6` from the tested integration commit and verify the GHCR index for Linux AMD64 and ARM64. [Release guide](../../development/releases.md) · [Prerelease](https://github.com/damiano-cacchiarelli/torrent-web-manager/releases/tag/v0.2.0-beta.6)
