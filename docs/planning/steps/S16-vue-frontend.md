# S16 Vue frontend and Vite build

## Goal

Migrate the dashboard, torrent details and media tasks to Vue 3 while preserving the existing URLs, workflows and Slate Blue design. [Issue #8](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/8)

## Checklist

- [x] Port dashboard filters, selection, refresh and torrent addition.
- [x] Share torrent details between the inspector and standalone page, and preserve operation recovery across selection changes and navigation.
- [x] Port media tasks, retain failed form inputs and retry identical creates with the same request ID.
- [x] Share the header, theme, status messages and API client.
- [x] Build all three entry points with Vite and serve the production output through FastAPI and Docker.
- [x] Verify direct loads, browser workflows, recovery and existing task data.

## Implementation record

- **Changed files** - `src/web-ui/` contains the Vue pages, shared components and lockfile. `src/main.py` mounts the compiled UI. The Dockerfile builds the frontend in a Node stage and copies its output into the Python image. The browser scripts, CI workflow and README cover the built UI.
- **Decisions** - Keep the existing HTML URLs as separate Vite entry points and retain the API and SQLite storage contracts. Associate each tracked operation with its instance and torrent hash in session storage. Cancel obsolete detail reads as the inspector changes or closes.
- **Validation** - All 22 Python tests passed, including upgrade and editing of existing tasks. The Windows browser walkthrough passed against the built assets and a disposable qBittorrent profile. It covered all seven use cases, direct page loads, reloads, mobile navigation, keyboard focus, appearance, failed saves, stale responses and recovery of active checks. The [pull request checks](https://github.com/damiano-cacchiarelli/torrent-web-manager/actions/runs/48646640946) passed the clean npm build, Chromium offline suite and Docker smoke test for all three pages, compiled assets and API routes.
- **Next action at completion** - Merge through [PR #15](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/15) and verify the `v0.2.0-beta.1` image and beta channel.

### Work history

- 2026-12-10 - Read the issue and reviewed the shared UI, integration and release steps.
- 2026-12-10 - Migrated the frontend and verified the Windows browser workflows and Linux container checks. Pinned CI to Ubuntu 24.04 for the repository's Playwright version.
