# S36 Design the Add torrent dialog

## Goal

Extend the single dashboard dialog for [#33](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/33) and [#39](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/39), including multiple magnets. [Milestone 0.3.0](https://github.com/damiano-cacchiarelli/torrent-web-manager/milestone/3) · [F-03](../../product/features.md#f-03-torrent-addition) · [UC-03](../../product/use-cases.md#uc-03-add-a-torrent)

## Design and work history

- [x] Review the existing [S06](S06-add-torrent.md) dialog and recovery flow.
- [x] Agree on the order with the maintainer. On 2027-01-01 the maintainer chose a vertical layout with a textarea, the file button underneath, then the remaining controls. The maintainer asked to implement after reviewing the revised proposal with mixed submissions and a shared category.
- [x] Record the design in the [UI guide](../../development/ui-guide.md#add-torrent). The chat mockup established the layout. Use the implemented dialog for interactive review in a disposable preview.

## Next action

Verify link submission and category handling in [S37](S37-add-links.md) and local file upload in [S38](S38-torrent-file-upload.md).
