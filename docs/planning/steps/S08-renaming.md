# S08 File and folder renaming

## Goal

Let users preview and confirm a file or folder rename through qBittorrent. [F-04](../../product/features.md#f-04-assisted-renaming) · [UC-04](../../product/use-cases.md#uc-04-rename-a-file-or-folder)

## Context at the start of this step

The interface has file renaming and torrent display-name methods. Folder renaming and API or UI workflows are missing. The adapter's file rename parameters need S01 compatibility evidence. [Client interface](../../../src/clients/base_client.py), [adapter](../../../src/clients/qbittorrent/qbitttorrent_client.py), [torrent routes](../../../src/api/torrents.py), [detail screen](../../../src/web-ui/torrent-details.html)

## Implementation tasks

- [x] Resolve the current file path from the client-reported contents, retaining stable client identity and support for nested folders.
- [x] Implement file and folder rename adapter methods using the verified signatures. Keep torrent display-name behavior distinct in the client contract.
- [x] Add validated rename endpoints and handle missing targets, name collisions, invalid names, and upstream errors. Apply the agreed path rules to client-relative names.
- [x] Add a preview showing current and proposed names, an editable proposal, confirm, and cancel controls using D-03.
- [x] Revalidate the target before applying a stale preview. Send the mutation only after confirmation and refresh names from the client after acceptance.
- [x] Handle timeout or partial observation by rereading client contents before a retry. Refresh the file tree after a folder rename.

## Validation

Check cancel, successful file and nested-folder rename, unchanged name, empty or invalid name, collision, missing target, external rename while a preview is open, and a lost response after the client applied a rename. Use complete disposable data to confirm the client still locates the content for seeding.

## Completion criteria

- Preview and cancel work for both files and folders.
- Successful operations display names read back from qBittorrent.
- Collision, rejection, and uncertain outcomes leave a recoverable UI state with the client's current names.

## Implementation record

- **Changed files** — `src/api/torrents.py`, the client interface and adapter, and the shared detail component implement file and folder previews and confirmation.
- **Validation** — Chrome cancelled a preview without changing the file, confirmed a file rename and a nested folder rename, and read back both client paths. A recheck returned complete data available for seeding. API tests cover collisions, changed index/path, separators and unchanged names.
- **Decisions and deviations** — D-03 uses the current basename as the editable proposal and submits full relative paths through the client. The detail view rereads the current files after a mutation.
- **Follow-up** — Repeat the rename-and-recheck scenario when changing path handling.
- **Next action at completion** — Retain these checks in the integrated S12 walkthrough.

### Work history

- 2026-11-21 — Implemented and verified the scope above in the working tree.
