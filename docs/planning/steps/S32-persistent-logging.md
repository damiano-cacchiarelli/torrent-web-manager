# S32 Persistent application logs and viewer

## Goal

Reconstruct [F-03](../../product/features.md#f-03-torrent-addition) / [UC-03](../../product/use-cases.md#uc-03-add-a-torrent) across restarts. [Issue #37 and acceptance criteria](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/37) · [0.3.0](https://github.com/damiano-cacchiarelli/torrent-web-manager/milestone/3) · P2.

## Context at the start of this step

[S15](S15-diagnostic-logging.md) sanitizes console diagnostics. [S06](S06-add-torrent.md) reconciles adds against the list. Preserve configured instance selection, observed outcomes and navigation under [D-01, D-02, D-05 and D-07](../../development/decisions/README.md).

## Implementation tasks

- [ ] Define safe events, optional persistence, rotation, retention and recovery.
- [ ] Instrument operations and verify eight synthetic submissions across three days.
- [ ] Add read-only queries and check filtering, paging, redaction and disabled access.
- [ ] Review a bilingual interactive prototype and record maintainer approval on #37.
- [ ] Integrate the approved viewer and test navigation and accessibility.
- [ ] Verify container recreation and a real Samba share including disconnect and performance.
- [ ] Check the [definition of done](../../development/documentation.md#definition-of-done).

## Implementation record

- **Documentation impact** — Product coverage, deployment settings, security, troubleshooting, architecture, API, interface, tests and changelog.

### Work history

- 2026-12-25 — Maintainer selected #37. Started from develop at `d018699`. Viewer design approval pending.
