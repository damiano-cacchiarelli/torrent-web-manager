# S06 Add torrents from the browser

## Goal

Let users add a magnet link or URL and see the actual request outcome. [F-03](../../wiki/features.md#f-03-torrent-addition) · [UC-03](../../wiki/use-cases.md#uc-03-add-a-torrent)

## Context and entry points

The add endpoint accepts query parameters but has no browser form. The adapter discards the wrapper's return value. [Add route](../../../src/api/torrents.py), [adapter](../../../src/clients/qbittorrent/qbitttorrent_client.py), [browser API](../../../src/web-ui/resources/js/api.js), [dashboard](../../../src/web-ui/index.html)

## Implementation tasks

- [x] Validate magnet and HTTP or HTTPS torrent URLs consistently in the backend and give helpful form feedback for empty or malformed input.
- [x] Interpret client responses and exceptions using S01 evidence, including duplicate or rejected additions. Preserve the existing route and parameter behavior for callers.
- [x] Add an input form and submit action using the active configured instance. Retain an existing optional category value when supplied by an API caller.
- [x] Disable repeat submission while the request is pending and preserve the entered link after a failure.
- [x] Show the accepted or rejected outcome and refresh the torrent list after acceptance. Handle delayed client visibility with an accurate pending message.
- [x] Reconcile a timed-out addition with the client list before retrying. Let the user decide to resubmit when the result remains uncertain.

## Validation

Run an API and browser check for a valid magnet, valid torrent URL, malformed input, duplicate torrent, explicit rejection, and timeout after possible acceptance. Verify that the backend passes the URL to qBittorrent and the browser displays the reported outcome.

## Completion criteria

- Both supported link types work through the normal browser form.
- Rejected additions show an actionable error and preserve the input.
- A successful request is reconciled with the displayed list, including delayed visibility.

## Implementation record

- **Changed files** — `src/api/torrents.py`, the qBittorrent adapter, `src/web-ui/index.html` and `resources/js/index.js` implement link validation, submission and reconciliation.
- **Validation** — The live browser added a synthetic magnet and a local HTTP torrent URL, then identified a duplicate magnet. API checks cover invalid input, optional categories and an explicit `Fails.` response.
- **Decisions and deviations** — D-02 distinguishes accepted URL retrieval from a visible torrent. The form retains rejected input and refreshes the list after uncertain submissions.
- **Follow-up** — Repeat both link types after a client upgrade.
- **Next action** — Retain these checks in the integrated S12 walkthrough.

### Work history

- 2026-11-21 — Implemented and verified the scope above in the working tree.
