# S07 Recheck progress and outcome

## Goal

Track a recheck from request acceptance to a verified outcome for the selected torrent. [F-06](../../product/features.md#f-06-forced-recheck) · [UC-06](../../product/use-cases.md#uc-06-force-a-recheck)

## Context at the start of this step

The existing button sends a request and leaves the page without operation feedback. A successful request response alone cannot establish that the check has finished. [Recheck route](../../../src/api/torrents.py), [client interface](../../../src/clients/base_client.py), [adapter](../../../src/clients/qbittorrent/qbitttorrent_client.py), [detail component](../../../src/web-ui/app/components/TorrentDetails.vue)

## Implementation tasks

- [x] Use S01 evidence to identify queued, active, and finished checks, including any client properties needed beyond the existing torrent response.
- [x] Validate the selected torrent and translate immediate rejection through the shared API contract.
- [x] Add accepted, queued, checking, and final outcome feedback. Describe complete and incomplete data using the client's verified result.
- [x] Poll at a bounded interval while the operation is being tracked, avoid overlapping polls, and stop on completion or view teardown.
- [x] Handle lost connectivity, a disappeared torrent, and a check that finishes between polls. Keep the outcome uncertain if available evidence cannot establish completion.
- [x] Reconcile actual client state on reload or retry. Prevent duplicate recheck submission while a request or observed check is active.

## Validation

Use controlled state sequences for accepted-to-queued-to-checking-to-complete, incomplete data, immediate rejection, missed transitions, disappearance, timeout, and reload. Run one live complete-data check and one live incomplete-data check on disposable torrents.

## Completion criteria

- The selected torrent alone receives the request.
- The UI distinguishes request acceptance, check progress, verified outcome, and uncertainty.
- Connection recovery and repeat interaction preserve an accurate view of client state.

## Implementation record

- **Changed files** — `src/api/torrents.py`, the torrent models and adapter, and `resources/js/torrent-details.js` track the selected hash from request to client-reported outcome.
- **Validation** — The live browser requested a recheck after renaming complete data. Controlled browser sequences cover queued and active checks, complete and incomplete pieces, missed transitions, disappearing resources, connection loss and tab reload.
- **Decisions and deviations** — D-05 stores tracking per instance and hash in the tab. Only a transition out of an observed active file check can confirm completion. Detail progress reflects the client-reported fraction.
- **Follow-up** — Verify check state names and evidence when expanding the compatibility matrix.
- **Next action at completion** — Retain these checks in the integrated S12 walkthrough.

### Work history

- 2026-11-21 — Implemented and verified the scope above in the working tree.
