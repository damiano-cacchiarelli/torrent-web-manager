# S32 Persistent application logs and viewer

## Goal

Reconstruct [F-03](../../product/features.md#f-03-torrent-addition) / [UC-03](../../product/use-cases.md#uc-03-add-a-torrent) across restarts. [Issue #37 and acceptance criteria](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/37) · [0.3.0](https://github.com/damiano-cacchiarelli/torrent-web-manager/milestone/3) · P2.

## Context at the start of this step

[S15](S15-diagnostic-logging.md) sanitizes console diagnostics. [S06](S06-add-torrent.md) reconciles adds against the list. Preserve configured instance selection, observed outcomes and navigation under [D-01, D-02, D-05 and D-07](../../development/decisions/README.md).

## Implementation tasks

- [x] Define safe events, optional persistence, rotation, retention and recovery.
- [x] Instrument operations and verify eight synthetic submissions across three days.
- [x] Add read-only queries and check filtering, paging, redaction and disabled access.
- [x] Verify container recreation with an isolated volume and build an interactive prototype.
- [x] Review a bilingual interactive prototype and record [maintainer approval on #37](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/37#issuecomment-8073428653).
- [x] Integrate the approved viewer and test navigation and accessibility.
- [x] Expand DEBUG diagnostics and verify INFO behavior, redaction and read-only searches.
- [x] Show the current page in Raw mode and support copying a page or one event.
- [x] Increase both views to 50 events per page and verify copying a partial final page.
- [x] Verify a real Samba share including disconnect and performance.
- [x] Check the [definition of done](../../development/documentation.md#definition-of-done).

## Validation and completion criteria

Follow the [logging tests](../../development/testing.md#persistent-logging) and the [screen checklist](../../development/ui-guide.md#review-checklist-for-new-screens). The maintainer accepted the integrated viewer and confirmed the real Samba checks on the [tested revision](https://github.com/damiano-cacchiarelli/torrent-web-manager/commit/cbdb574a65a122ab327e6ece9fb08064f5962ee4).

## Implementation record

- **Changed files** — `src/services/log_events.py` and `log_archive.py` define events, in-memory observation and the background writer. `src/main.py`, `src/console_logging.py`, `src/services/client_manager.py` and `src/api/torrents.py` instrument the existing service. `src/api/logs.py` and `router.py` expose optional reads. Dockerfile, both Compose files and `.env.example` isolate the archive. The [interactive prototype](../../development/previews/logs.html) is separate from application navigation.
- **Integrated viewer** — `src/web-ui/logs.html`, `app/logs.js`, `app/LogsPage.vue` and `vite.config.js` add the fifth entry point. AppHeader and AppIcon expose the destination using the flag from `src/api/public.py`. FastAPI gates the HTML and data on both switches. The English and Italian dictionaries provide labels and searchable event messages. Server queries supply bounded filter choices and stop scanning after a disconnect.
- **Documentation impact** — Updated product coverage, deployment settings, security, backup scope, troubleshooting, architecture, D-05, D-07, API, preview, interface, translations, tests and changelog.
- **Decisions** — Both switches default off. Use one writer, a 1,024-event queue and bounded independent readers. Preserve response bodies. [D-05](../../development/decisions/D-05.md) covers the correlation header and later list observations. Hashes stay in process memory for matching. A restart ends outstanding correlations. A full queue or hard stop can leave gaps.
- **Validation** — Python 3.14.2 dependency check and 60 unit tests passed, including `tests/test_console_logging.py` and `tests/test_log_archive.py`. Vite build, both Compose configuration checks and the full Docker build passed. The offline browser walkthrough passed using installed Chrome because the Playwright Chromium binary was absent. Documentation link and impact checks against origin/develop passed without outstanding exceptions.
- **Investigation** — Ran `tests/container_logging.py` in two disposable containers as 10001:10001 with one shared log volume, a controlled client and simulated UTC dates. Eight received IDs, six add calls and two list reads yielded one observed presence, two pending, one rejection, one timeout, one unknown, one duplicate and one invalid link after three days. No synthetic secret appeared in console or archive. Both test volumes were removed after the API-only and full-image runs. This does not establish the cause of the original report.
- **Failure and performance evidence** — A full 64 KiB Docker tmpfs produced degraded status while ping and task creation succeeded. Freeing space restored healthy status, with one lost event and a gap marker. Write denial, stalls and saturation used test doubles. A single local scan of ten files with 300,000 repeated synthetic events (82.4 MiB) took 1.76 s for instance and operation filters, counts and 50 results at offset 200,000. These local measurements exclude SMB latency.
- **Prototype review** — Automated Chrome checks passed for English and Italian, light and dark modes, widths 320, 390, 864, 865, 1024, 1025 and 1366 px, menu Escape and focus, expansion, combined filters, reset, related IDs, paging and simulated outage. Open the HTML from a checkout to load the shared CSS. Expand the first event and choose **Related events** to trace the timeout.
- **Integration checks** — Repeated all 60 Python tests, dependency check, Vite build, offline Chrome walkthrough, documentation checks and the Docker investigation. Both containers served the viewer with caching disabled. [Browser coverage](../../../tests/browser_logs.py) used real synthetic records, verified UTC filters, counts, pagination, related IDs, keyboard focus, 503 recovery and localized searches, and checked widths from 320 to 1366 px in English/light and Italian/dark. The disabled deployment returned 404. The same 82.4 MiB local scan took 2.03 s including filter options.
- **Layout follow-up** — The maintainer reported misaligned search controls and a wrapped ERROR count on `73710d0`. In `src/web-ui/app/LogsPage.vue`, align the buttons with the input and reserve a three-column row below the total on phones. The [layout checks](../../../tests/browser_logs.py) now verify positions as well as overflow in both languages and themes. Updated the interface and testing guides. In Chrome at 1200 px, all three controls now start at the same height and measure 44 px tall. At 320 and 390 px, the three standard counts share a row, with optional DEBUG and CRITICAL below. The Vite build and focused browser checks passed.
- **DEBUG follow-up** — Timed wrapper calls in `src/clients/qbittorrent/qbitttorrent_client.py`. Extended the event model, torrent routes, archive and read API with allowlisted metrics, duplicate checks, numbered observations and console-only maintenance and search diagnostics. The viewer shows method names and localized metrics. Updated the user and developer guides and changelog.
- **DEBUG evidence** — All 63 Python tests, dependency check, Vite build and offline Chrome walkthrough passed, including the 320 px Italian zero-count check. The mock adapter checks cover failed calls, duplicate handling, confirmation and expiry. A local Docker build and both `tests/container_logging.py` phases at DEBUG returned 56 matching add events for the eight synthetic submissions after recreation, preserving the original outcomes. The console and archive checks found no secret marker. Removed the disposable volume.
- **Raw view** — `src/web-ui/app/LogsPage.vue`, `components/LogCopy.vue`, `components/AppIcon.vue` and both dictionaries add a Raw toggle, read-only JSONL and clipboard feedback. The page and individual event actions serialize existing API records locally. No archive download, new endpoint or configuration change. Updated the user walkthrough, UI, translation and test guides, and changelog.
- **Raw checks** — Vite build, dependency check, 63 Python tests, offline Chrome walkthrough and documentation checks passed. `tests/browser_logs.py` compares the current page to the API, verifies single-event and related records, checks pagination and empty results, and simulates clipboard success, HTTP fallback and denied access. Tested English/light and Italian/dark including 320 px. The automated tests used a simulated clipboard.
- **Page size** — Changed the shared limit in `src/web-ui/app/LogsPage.vue` from 8 to 50. The existing API supports this limit. Updated the user, UI and testing guides and changelog. Vite build, 63 Python tests and the Logs browser check passed. `tests/browser_logs.py` verified 50 rows on desktop and phone, compared both pages against all 54 API records in order, and checked simulated clipboard writes for 50 and 4 events.
- **Functional acceptance** — On 2026-12-26 the maintainer completed testing and accepted `pr-42-cbdb574a65a1` at `cbdb574a65a122ab327e6ece9fb08064f5962ee4`. The maintainer confirmed successful disconnection, recovery and search timing checks on a real host-mounted Samba share. No numerical SMB timings were supplied. The [automated checks](https://github.com/damiano-cacchiarelli/torrent-web-manager/actions/runs/51947633036) passed for this revision.
- **Integration decision** — The maintainer authorized merging [PR #42](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/42) into `develop` after review and checks. The acceptance update changes planning records only. Verify the integrated development image and retire the PR preview under the [milestone workflow](../../development/development-workflow.md#5-integrate-and-clean-up). No beta or stable release is authorized.

### Work history

- 2026-12-25 — Maintainer selected #37. Started from develop at `d018699`. Viewer design approval pending.
- 2026-12-25 — Local implementation and prototype at `6b63c3b7caa27081769228a6f59252f85494589e`. Maintainer requested prototype review before integration and local work only.
- 2026-12-25 — The maintainer subsequently authorized push and PR creation. Pushed `feature/37-persistent-logging` and opened [Draft PR #42](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/42) into `develop` at `21804e6`, assigned to milestone 0.3.0. Use the [isolated preview](../../development/preview-environments.md) with `pr-42` after verifying its revision against the latest PR head.
- 2026-12-25 — The maintainer clarified that the [design at e89dea9 was approved](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/37#issuecomment-8073428653). Integrated and tested the Vue viewer on the same PR branch.
- 2026-12-25 — Reproduced both layout reports on the integrated viewer and corrected them on the PR branch. Awaiting a new functional review.
- 2026-12-25 — The maintainer requested more detailed DEBUG events. Expanded diagnostics on the same draft PR and repeated the affected checks.
- 2026-12-26 — The maintainer requested Raw display and copying. Extended the approved Logs page on the same draft PR. Functional review remains open.
- 2026-12-26 — The maintainer requested 50 events per page. Verified both views and copying with more than 50 events.
- 2026-12-26 — Recorded functional acceptance, real Samba results and the separate merge decision. Completed S32 for milestone 0.3.0.
