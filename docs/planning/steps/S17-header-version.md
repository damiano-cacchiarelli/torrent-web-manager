# S17 Running version in the shared header

## Goal

Show the running build on the dashboard, standalone torrent details page and media tasks page. Link to the repository for documentation and issue reporting. [Issue #11](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/11)

## Checklist

- [x] Read the running version from `GET /api/version` and display it in the shared header.
- [x] Keep the repository link at the top right on narrow screens and available during version request failures.
- [x] Verify all three entry points, the development and beta version labels, and the repository link in the browser.

## Implementation record

- **Changed files** - `src/web-ui/app/components/AppHeader.vue` loads the version and renders the repository link. `src/web-ui/resources/css/index.css` keeps the link at the top right. `tests/browser_workflows.py` exercises the link and its fallback against the built UI.
- **Decisions** - Use the FastAPI version endpoint so the header reflects the deployed image. Display the repository label while the request is pending or unavailable.
- **Validation** - All 22 Python tests passed. Chromium verified the running version across all three pages at 320 and 1200 pixels, including tab focus, the beta suffix and the GitHub fallback after a failed response. The existing recovery check now waits for Vue to close the inspector before advancing the poll timer. [PR #16](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/16)
- **Next action at completion** - Publish the validated change as `v0.2.0-beta.2` and verify the version endpoint in the published image.

### Work history

- 2026-12-10 - Reviewed the release version contract and the shared Vue header. Consolidated the two S16 tracker entries under the completed Vue migration record.
