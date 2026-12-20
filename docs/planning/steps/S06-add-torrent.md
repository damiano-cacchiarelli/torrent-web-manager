# S06 Add torrents from the browser

## Goal

Let users add a magnet link or URL and see the actual request outcome. [F-03](../../product/features.md#f-03-torrent-addition) · [UC-03](../../product/use-cases.md#uc-03-add-a-torrent)

## Context at the start of this step

The add endpoint accepts query parameters but has no browser form. The adapter discards the wrapper's return value. [Add route](../../../src/api/torrents.py), [adapter](../../../src/clients/qbittorrent/qbitttorrent_client.py), [browser API](../../../src/web-ui/app/api.js), [dashboard](../../../src/web-ui/index.html)

## Implementation tasks

- [x] Validate magnet and HTTP or HTTPS torrent URLs consistently in the backend and give helpful form feedback for empty or malformed input.
- [x] Interpret client responses and exceptions using S01 evidence, including duplicate or rejected additions. Preserve the existing route and parameter behavior for callers.
- [x] Add an input form and submit action using the active configured instance. Retain an existing optional category value when supplied by an API caller.
- [x] Disable repeat submission while the request is pending and preserve the entered link after a failure.
- [x] Show the accepted or rejected outcome and refresh the torrent list after acceptance. Handle delayed client visibility with an accurate pending message.
- [x] Reconcile a timed-out addition with the client list before retrying. Let the user decide to resubmit when the result remains uncertain.
- [x] Reconcile ambiguous add responses by magnet info hash and offer a read-only check in the dialog. Cover the regression and link to a torrent that is already present. [Issue #14](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/14)
- [x] Handle both the legacy text and the structured Web API add result.

## Validation

Run an API and browser check for a valid magnet, valid torrent URL, malformed input, duplicate torrent, explicit rejection, and timeout after possible acceptance. Verify that the backend passes the URL to qBittorrent and the browser displays the reported outcome.

## Completion criteria

- Both supported link types work through the normal browser form.
- Rejected additions show an actionable error and preserve the input.
- A successful request is reconciled with the displayed list, including delayed visibility.

## Implementation record

- **Changed files** — `src/api/torrents.py` handles both add response formats. `src/clients/base_client.py` and the qBittorrent adapter expose both info hashes. `src/web-ui/app/components/AddTorrent.vue`, `Dashboard.vue`, `api.js`, `magnet-hashes.js` and the English and Italian dictionaries handle reconciliation, verification and opening a matched torrent. Regression checks live in `tests/test_workflows.py`, `tests/browser_recovery.py` and `tests/browser_workflows.py`.
- **Validation** — The Vue build and 23 Python tests passed. The live browser suite with qBittorrent 5.1.2 added a synthetic magnet, received a substituted HTTP 200 `text/html` response, and confirmed the torrent with one POST. It also checked a duplicate hidden by active search and added a local torrent URL. The offline browser regression covered delayed visibility, Base32 and v2 hashes, an unexpected JSON response and a confirmed rejection. The structured Web API 2.14 response was tested with fixtures.
- **Decisions and deviations** — D-02 distinguishes a link accepted for processing from a torrent found on the active instance. Verification reads the refreshed list and compares the magnet's normalized info hashes. An HTTP(S) URL can be matched automatically when the add response supplies a torrent ID. A duplicate can be opened directly from the dialog. Browser diagnostics show the status, media type and response shape for unexpected replies while omitting the request and response contents.
- **Follow-up** — The original deployment response was unavailable. The live regression used a disposable client and a synthetic magnet.
- **Next action at completion** — Verify the release workflow and multi-platform image for `v0.2.0-beta.7` after merging. [Release guide](../../development/releases.md)

### Work history

- 2026-11-21 — Implemented and verified the scope above in the working tree.
- 2026-12-11 — Reopened for issue #14 and the duplicate feedback reported on beta.6.
