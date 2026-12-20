# S18 Interactive UI redesign preview

## Goal

Evaluate a revised browser interface with the existing Slate Blue palette. The preview covers the torrent dashboard, torrent details, sample addition and recheck, and media tasks. [UC-02](../../product/use-cases.md#uc-02-browse-torrents) · [UC-03](../../product/use-cases.md#uc-03-add-a-torrent) · [UC-06](../../product/use-cases.md#uc-06-force-a-recheck) · [UC-07](../../product/use-cases.md#uc-07-manage-a-media-task)

The final preview was approved on 2026-12-11 at revision `181e5b0`. It is the design reference for the Vue integration. [Interface guide](../../development/ui-guide.md) · [S19](S19-ui-redesign-integration.md)

## Checklist

- [x] Provide a browser preview with a sidebar, status shortcuts, a filtered list, and a torrent inspector.
- [x] Support light and dark mode, plus a dedicated detail view on narrow screens.
- [x] Exercise the sample flows in a browser using desktop and mobile layouts.
- [x] Keep the mobile hamburger menu limited to the three global destinations. Place filters and actions beside the content they affect.
- [x] Move appearance to Settings on both layouts and verify the preference across views.
- [x] Keep the file preview readable and the menu usable when the viewer blocks JavaScript.

## Try the preview

Open [ui-redesign.html](../../development/previews/ui-redesign.html) directly in a browser. Use the name search and status filters together, select a torrent, and open its full details. The dashboard switches to one column at 1024 CSS pixels or narrower. At 864 pixels or narrower, **Menu** links to **Torrent**, **Attività media**, and **Impostazioni**. Torrent filters and actions are on the Torrent page, and integrity checking is in the torrent details. Use **Attività media** to add and complete a sample task.

Open **Impostazioni** from the desktop sidebar or the mobile menu and choose **Sistema**, **Chiaro**, or **Scuro**. The browser remembers the choice when it allows local storage. The preview runs offline with Italian labels. Sample torrent and task changes remain in memory until reload. In the add dialog, `https://example.com/demo.torrent` is sufficient to simulate an addition.

A viewer that blocks scripts presents a sample list and a native HTML menu. The menu switches between the torrent list, media tasks, and settings. Download the file and open it in a browser to exercise the full interactions.

## Implementation record

- **Changed files** — `docs/development/previews/ui-redesign.html` contains the self-contained preview. The tracker and plan reference this step.
- **Decisions** — Keep the shared Slate Blue palette in both appearances. Apply the UI UX Pro Max app shell recommendation through a dark sidebar, filterable table, and desktop detail panel. Sample additions, integrity checks, and task changes run locally without API or qBittorrent requests.
- **Validation** — Chrome via Playwright loaded the file offline and exercised combined filters, no results, pagination, detail selection, return focus, simulated refresh and integrity check, add-form validation, and task creation and completion. Checked the dashboard, details, and tasks for horizontal overflow at 320, 375, 390, 689, 690, 812, 1024, and 1025 CSS pixels. Reviewed screenshots at 1440 and 375 pixels. Sampled text contrast was at least 6.25:1 in light mode and 7.34:1 in dark mode.
- **Mobile and settings follow-up** — The initial drawer included both navigation and page actions. Playwright checked menu focus, Escape, details, pagination, addition, integrity checking, task completion, and theme changes across navigation and reload. Reviewed mobile dashboard and menu screenshots at 375 pixels and settings screenshots at 375 and 1280 pixels.
- **File viewer follow-up** — Hide script-dependent controls until the mockup has initialized. The static preview uses native HTML disclosure and radio controls with CSS for navigation and appearance. Chrome via Playwright checked the menu and all three static views with JavaScript disabled, the script removed, and an iframe sandbox that blocks scripts. Checked for horizontal overflow from 320 to 1280 CSS pixels and reran interactive mobile and desktop smoke checks. The ChatGPT mobile viewer was not available for a direct retest.
- **Navigation refinement** — Limit the drawer to global navigation. Keep search, filters, refresh, addition, and pagination on the torrent dashboard, integrity checking in the torrent details, and task creation on the task page. Chrome via Playwright verified the three destinations, combined filters, retained filter state, pagination, addition, integrity checking, task creation, and theme persistence. Checked the layouts at widths from 320 to 1440 CSS pixels and reviewed screenshots of the menu and expanded filters at 375 pixels. The script-free preview still exposes the same three destinations.
- **Next action at completion** — Use the approved mockup and interface guide when starting S19. [Vue integration](S19-ui-redesign-integration.md)
