# S04 Shared UI behavior

## Goal

Give the browser workflows reliable configuration, request handling, feedback, and rendering. [Shared requirements](../../product/features.md#shared-requirements)

## Context at the start of this step

The Vue frontend uses native controls and shared components. The dashboard and shared torrent details show inline loading and failure messages, and detail actions report their outcome near the selected torrent. [Browser API](../../../src/web-ui/app/api.js), [shared status component](../../../src/web-ui/app/components/StatusMessage.vue), [dashboard component](../../../src/web-ui/app/Dashboard.vue), [detail component](../../../src/web-ui/app/components/TorrentDetails.vue), [dashboard](../../../src/web-ui/index.html), [details](../../../src/web-ui/torrent-details.html)

Apply the shared visual and interaction rules when adding browser workflows. [Interface guide](../../development/ui-guide.md)

## Implementation tasks

- [x] Load the active instance from S02 and pass its identity consistently through list, detail, and action requests.
- [x] Reuse the existing request functions and extend their error handling to show the messages defined in S03.
- [x] Add inline loading, empty, success, and error feedback with labeled controls and keyboard-accessible actions.
- [x] Render torrent names, paths, categories, and file names as text, including markup-like characters. Replace the interpolated file-name HTML.
- [x] Preserve the last successful data and timestamp after failed refreshes. Handle missing or invalid torrent identifiers with a useful page state.
- [x] Prevent stale responses from replacing newer results and duplicate clicks from creating overlapping mutations. Stop action polling when the relevant view is left.
- [x] Reuse current Bootstrap and JavaScript assets where practical and document any dependency changes needed for the workflows.
- [x] Apply the shared Slate Blue theme to the dashboard and details. Provide light, dark, and system appearances and keep torrent data readable at mobile widths.
- [x] Follow-up [#6](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/6): add a shared language selector, English and Italian dictionaries, localized feedback, and contributor instructions.

## Validation

Walk through loading, empty, disconnected, failed refresh, and missing torrent states. Check text containing HTML-like characters, long names, keyboard navigation, and a narrow viewport. Simulate out-of-order responses and confirm the most recent requested view is preserved.

## Completion criteria

- Dashboard and detail requests use the configured instance.
- Failed requests provide visible feedback and retain useful previous data.
- Client-supplied text is safely rendered and controls are usable with the keyboard.

## Implementation record

- **Changed files** — `src/web-ui/resources/js/api.js`, `utils.js`, `index.js`, `torrent-details.js` and the shared pages use native fetch, named instances, local feedback and cancellable reads.
- **Validation** — Chrome exercised failure recovery and last-good data. Markup-like names and titles appeared as text. Both theme modes and system appearance worked across pages. Layout checks covered 320, 390, 689, 690 and 1200 pixels.
- **Decisions and deviations** — Native controls, the existing Slate Blue stylesheet and local scripts keep the workbench usable without external asset servers.
- **Follow-up** — Repeat layout and keyboard checks for new shared controls.
- **Next action at completion** — Retain these checks in the integrated S12 walkthrough.

### Work history

- 2026-12-10 — Started the language preference and translation follow-up on the Vue frontend from S16.
- 2026-12-10 — Opened [PR #17](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/17) to integrate both follow-ups into `develop` for `v0.2.0-beta.3`.
- 2026-12-10 — Added `src/web-ui/app/i18n.js` and `app/locales/{en,it}.json`. The Vue views and shared API feedback use the browser's saved language with English fallback. User data and API identifiers retain their original values. Documented dictionary registration in [README.md](../../development/internationalization.md#adding-a-language). The production build and the offline browser test verified switching in both directions, reload, the standalone and sidebar detail views, task categories, narrow layout, and translated errors. Next action is to publish the combined beta with S05 after the container checks.
- 2026-11-21 — Applied the Slate Blue theme to the dashboard and torrent details in light and dark appearances.
- 2026-11-21 — Shared the detail view between the desktop inspector and the standalone page, with local loading and action feedback.
- 2026-11-21 — Recorded the approved Slate Blue workbench and shared rules for future screens. Verified the guide links and all ten light and dark color roles against the stylesheet. [Interface guide](../../development/ui-guide.md)
- 2026-11-21 — Implemented and verified the scope above in the working tree.
