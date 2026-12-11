# S18 Interactive UI redesign preview

## Goal

Evaluate a revised browser interface with the existing Slate Blue palette. The preview covers the torrent dashboard, torrent details, sample addition and recheck, and media tasks. [UC-02](../../wiki/use-cases.md#uc-02-browse-torrents) · [UC-03](../../wiki/use-cases.md#uc-03-add-a-torrent) · [UC-06](../../wiki/use-cases.md#uc-06-force-a-recheck) · [UC-07](../../wiki/use-cases.md#uc-07-manage-a-media-task)

## Checklist

- [x] Provide a browser preview with a sidebar, status shortcuts, a filtered list, and a torrent inspector.
- [x] Support light and dark mode, plus a dedicated detail view on narrow screens.
- [x] Exercise the sample flows in a browser using desktop and mobile layouts.

## Try the preview

Open [ui-redesign.html](../previews/ui-redesign.html) directly in a browser. Use the status cards and the name search together, select a torrent, and open its full details. The **Aspetto** control offers system, light, and dark appearance. Resize the window to 1024 CSS pixels or narrower to try the single-column layout. Open **Attività media** to add and complete a sample task.

The preview runs offline with Italian labels. It keeps sample changes in memory until the page is reloaded. In the add dialog, `https://example.com/demo.torrent` is sufficient to simulate an addition.

## Implementation record

- **Changed files** — `docs/development/previews/ui-redesign.html` contains the self-contained preview. The tracker and plan reference this step.
- **Decisions** — Keep the shared Slate Blue palette in both appearances. Apply the UI UX Pro Max app shell recommendation through a dark sidebar, filterable table, and desktop detail panel. Sample additions, integrity checks, and task changes run locally without API or qBittorrent requests.
- **Validation** — Chrome via Playwright loaded the file offline and exercised combined filters, no results, pagination, detail selection, return focus, simulated refresh and integrity check, add-form validation, and task creation and completion. Checked the dashboard, details, and tasks for horizontal overflow at 320, 375, 390, 689, 690, 812, 1024, and 1025 CSS pixels. Reviewed screenshots at 1440 and 375 pixels. Sampled text contrast was at least 6.25:1 in light mode and 7.34:1 in dark mode.
- **Next action** — Review the mockup before deciding which changes to implement in Vue for a future beta.
