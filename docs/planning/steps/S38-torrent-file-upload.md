# S38 Upload a local torrent file

## Goal

Deliver [#39 and its acceptance criteria](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/39) in the shared dialog. [Milestone 0.3.0](https://github.com/damiano-cacchiarelli/torrent-web-manager/milestone/3) · [F-03](../../product/features.md#f-03-torrent-addition) · [UC-03](../../product/use-cases.md#uc-03-add-a-torrent) · [Approved layout](S36-add-dialog-design.md)

## Implementation

- [x] Let users select, replace, drop or remove one file and include it with links if needed.
- [x] Validate bounded multipart data, identify v1 and v2 metadata and distinguish rejection, acceptance and confirmed presence.
- [x] Pass the selected category to qBittorrent and preserve its download settings. Use a fixed upstream filename and close multipart spools on every exit.
- [ ] Record functional acceptance of the tested revision.

## Validation and decisions

The file limit is 10 MiB. A validation-only multipart request gives the browser the original file's identity before the second request can add it. This supports recovery if the add response is lost, including over local HTTP. [API contract](../../development/api.md) · [Operation outcomes](../../development/decisions/D-05.md)

- 2027-01-01 — Implemented on the same local branch as S37 so the form can submit links and the file together. Request parsing and file identification are in `src/api/torrent_upload.py` and `src/services/torrent_metainfo.py`.
- The API tests covered validation, byte limits, duplicates, timeout, diagnostic redaction and closing spool files on successful, rejected and incomplete uploads. The live Windows Chrome walkthrough used two disposable qBittorrent 5.1.2 profiles. The receiving profile assigned the requested category, went from zero to complete after connecting to the loopback seed, and produced identical bytes. The browser check simulated a lost upload response and confirmed that checking again only read the instance.

## Next action

Record maintainer acceptance, including file selection on a physical phone, using the [testing guide](../../development/testing.md#torrent-addition).
