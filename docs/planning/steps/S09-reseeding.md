# S09 Assisted reseeding

## Goal

Associate a selected torrent with existing data and show whether the verified data is ready for seeding. [F-05](../../product/features.md#f-05-assisted-reseeding) · [UC-05](../../product/use-cases.md#uc-05-reuse-existing-data-for-seeding) · [Location decision](../../development/decisions/D-04.md)

## Context at the start of this step

The UI has a commented location control and the adapter has no location workflow. Location selection can affect client state and existing data, so S01 supplies the verified sequence. [Client interface](../../../src/clients/base_client.py), [adapter](../../../src/clients/qbittorrent/qbitttorrent_client.py), [torrent routes](../../../src/api/torrents.py), [details](../../../src/web-ui/torrent-details.html)

## Implementation tasks

- [x] Capture the client's current torrent state, save path, and applicable management settings before applying the D-04 sequence.
- [x] Add client methods and an API workflow for selecting an existing data location. Validate path input using the client's platform semantics.
- [x] Show the current and requested locations with a clear explanation that the path is interpreted by qBittorrent. Apply the verified location-change behavior on confirmation.
- [x] Perform the client-side steps required by D-04 and start an integrity check only after confirming the location operation's outcome.
- [x] Reuse S07 tracking to display queued checks, active checks, complete data, incomplete data, and uncertain outcomes.
- [x] Preserve or restore the appropriate torrent running state according to the verified sequence and client settings. Record partial completion when location selection succeeds but recheck fails.
- [x] Reconcile actual path and client state before retrying after timeout or reload. Give the user a correction path for rejected locations and incomplete data.

## Validation

Use disposable complete, partial, missing, inaccessible, and incorrectly nested data locations. Check automatic torrent management and initially stopped and running torrents. Interrupt the workflow after location selection and during recheck, then verify the resumed screen reflects the client's actual path and state. Confirm complete data remains available for seeding.

## Completion criteria

- Torrent data operations execute through qBittorrent and follow the tested D-04 sequence.
- Complete, incomplete, rejected, and partially completed workflows have accurate feedback and recovery actions.
- Reseeding completion is based on integrity-check evidence and the observed client state.

## Implementation record

- **Changed files** — `src/api/torrents.py`, the client interface and adapter, and `resources/js/torrent-details.js` implement path preconditions, move observation and recheck.
- **Validation** — A stopped torrent recovered complete existing data and remained stopped. A running automatically managed torrent recovered partial data and stayed running. Missing and incorrectly nested paths produced missing pieces. A file used as a directory was rejected. Boundary tests cover a move still pending and check submission failure after a confirmed move.
- **Decisions and deviations** — D-04 keeps paths on the client host. Confirmed location changes can switch management mode and move files. A separate incomplete-download path is reported when it would change which data is checked.
- **Follow-up** — Repeat the location scenarios against any new supported qBittorrent version.
- **Next action at completion** — Retain these checks in the integrated S12 walkthrough.

### Work history

- 2026-11-21 — Implemented and verified the scope above in the working tree.
