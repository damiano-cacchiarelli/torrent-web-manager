# S33 Multiple torrent selection and bulk actions

## Goal

Review a fixed set of torrents across pages, stop them, remove them while keeping their data or move and recheck them. Track each result independently of the browser. [Issue #38 and acceptance criteria](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/38) · [0.3.0](https://github.com/damiano-cacchiarelli/torrent-web-manager/milestone/3) · P2.

## Context at the start of this step

Extend [S05](S05-dashboard.md), [S09](S09-reseeding.md), [S22](S22-save-location-browser.md) and [S23](S23-torrent-management.md) for [UC-02](../../product/use-cases.md#uc-02-browse-torrents), [UC-05](../../product/use-cases.md#uc-05-reuse-existing-data-for-seeding) and [UC-06](../../product/use-cases.md#uc-06-force-a-recheck). Preserve [D-04](../../development/decisions/D-04.md) path preconditions and [D-05](../../development/decisions/D-05.md) evidence requirements.

## Implementation tasks

- [x] Review the [interactive preview](../../development/previews/bulk-actions.html) and record [design approval](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/38#issuecomment-8094521814).
- [ ] Persist groups and items. Verify dispatch, readback, duplicate prevention, cancellation, connection loss, restart and retry.
- [ ] Integrate selection, review, confirmations, folder browsing and operation progress in both languages.
- [ ] Exercise the issue scenarios with synthetic data and a disposable qBittorrent profile.
- [ ] Check the [definition of done](../../development/documentation.md#definition-of-done) and record documentation impact.

## Validation and completion criteria

Repeat the issue checklist against the running application. Include single-torrent regressions, file preservation and evidence for each observed check. Obtain functional acceptance separately from the design decision.

## Implementation record

- **Design** — Open the preview locally. Select the first five rows and preview /data/library for two eligible torrents and three exclusions. Refresh adds an unselected arrival. The preview simulates one group in memory.
- **Validation** — Local Playwright checks in Chrome passed at 320, 390, 640, 641, 864, 865, 1024, 1025 and 1440 px. Reviewed both languages and themes. Checked touch scrolling, cancellation, long press, tap, Shift-click, Space, Escape, hidden targets, removal focus and simulated queue recovery. Capturing the release click prevented a long press from selecting the entire page.

### Work history

- 2026-12-26 — Started from develop at `24ad325`. The maintainer selected #38 and approved the design before application implementation.
