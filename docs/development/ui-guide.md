# Torrent Web Manager interface guide

**Approved baseline · 2026-11-21**

Torrent Web Manager uses the **Slate Blue workbench**. The list stays in view while a torrent is inspected on desktop. On phones, each torrent opens a dedicated detail page. The same visual hierarchy applies in light and dark appearances.

Use this guide for new browser screens, controls, and interaction states. The product wiki defines the behavior each feature must support, and the development tracker records when that behavior is implemented. [Product wiki](../wiki/README.md) · [Development tracker](tracker.json) · [Workbench preview](previews/torrent-workbench.html)

## Visual hierarchy

- Give each page a clear title and an area for its main task. Move details, progress, and contextual actions close to the item they affect.
- Use the blue accent for the current selection, focus, progress, and the main action. Use quiet text and surfaces for supporting information. Keep the page background visually separate from the work surfaces.
- Use one border around a list or related group and thin dividers within it. Prefer spacing and typography for hierarchy. Add visible labels, counts, and icons when they convey information or help people act.
- Keep appearance controls in the shared header. Put page actions near the page title or list and put torrent-specific actions in the details for that torrent.

## Palette and appearance

Reuse the existing CSS variables for both appearances. Add a shared variable when a genuinely new visual role needs its own color. [Shared stylesheet](../../src/web-ui/resources/css/index.css)

| Role | CSS variable | Light | Dark |
| --- | --- | --- | --- |
| Page background | `--app-background` | `#f0f3f7` | `#151b24` |
| App header, list, detail panel, controls | `--app-surface` | `#fdfefe` | `#1b2330` |
| Table heading background | `--app-header` | `#e4eaf2` | `#222e3e` |
| Borders and dividers | `--app-border` | `#ced8e4` | `#3b4a5b` |
| Titles, names, and values | `--app-text` | `#19283b` | `#e8eef5` |
| Secondary labels, counts, and paths | `--app-muted` | `#455a73` | `#afbed1` |
| Links, focus, progress, and primary actions | `--app-accent` | `#22538e` | `#a9cbff` |
| Text on a primary action | `--app-on-accent` | `#ffffff` | `#14243b` |
| Hover and selected row background | `--app-hover` | `#e4edf9` | `#293d58` |
| Error messages | `--app-error` | `#892f37` | `#ffb0b5` |

The Appearance control offers **System**, **Light**, and **Dark**. System is the default and follows the operating system. The shared theme script applies `data-mode` on the document root and remembers the preference in the browser. Keep the choice consistent between pages. [Theme script](../../src/web-ui/resources/js/theme.js)

## Typography and spacing

Use `system-ui, sans-serif`. Keep names and actions in sentence case with familiar labels such as **Refresh**, **Recheck**, and **Open page**. Use monospace for filesystem paths and tabular figures for adjacent percentages.

| Element | Approved size and treatment |
| --- | --- |
| Page title | `clamp(1.65rem, 4vw, 2.125rem)`, weight `650` |
| Inspector title | `1.25rem`, weight `650`, wraps to show the full name |
| Brand | `0.9375rem`, weight `650`, with the existing 26 px mark |
| Torrent names and action labels | `0.875rem`, weight `620` for names and `600` for buttons |
| Counts, file rows, and feedback | `0.8125rem` for the dashboard count, rows, and messages |
| Table headings and metadata labels | `0.75rem`, with muted color and medium weight for headings |

Use a `1rem` gutter on each side of the page. The workspace is limited to `73rem`, while the dedicated torrent detail page is limited to `51rem`. Use the existing `1px` borders, `10px` panel radius, and `6px` control radius. The workbench gap scales from `0.75rem` to `1.375rem`. Standard row padding is `0.625rem` vertically and `0.75rem` horizontally, with the horizontal padding reduced to `0.625rem` on phones. [Shared stylesheet](../../src/web-ui/resources/css/index.css)

## Layout and navigation

The shared header contains the Torrent Web Manager mark and name on the left and the Appearance control on the right. The brand links to the torrent dashboard. The dashboard starts with **Torrents** and a count when results are available. When page-level controls are added, place them between the title and the table. Keep the selected torrent's actions in its detail view.

| Viewport | List and detail behavior |
| --- | --- |
| At least `690px` | Use a list column of `1.8fr` and an inspector of `1fr`, with an inspector minimum of `255px`. Select the first torrent when a nonempty list loads. Update the panel when a row is selected. |
| Below `690px` | Use a single-column list. Follow the torrent link to the dedicated detail page and provide a clear **Torrents** back link. |
| `420px` and below | The Appearance label can be visually hidden while the control keeps its accessible name. |

Keep torrent names as real links to `torrent-details.html?id=…`. On desktop, ordinary selection updates the inspector in place. The **Open page** link, modified clicks, and direct URLs provide access to the same full detail page. Preserve the list context when users return from a detail or action screen once search and filters are available. [Dashboard markup and behavior](../../src/web-ui/index.html) · [Dashboard script](../../src/web-ui/resources/js/index.js) · [Dashboard step S05](steps/S05-dashboard.md)

## Components and placement

### Torrent list

Use a semantic table. On desktop, order the columns **Name**, **Status**, and **Progress**. Put the category underneath the name when a category exists. On phones, show **Name** and **Progress**, with status below the progress display. Keep the same data available in both layouts.

Mark the selected row with `--app-hover`, a `3px` inset blue bar at its leading edge, and `aria-current` on its link. Keep the focus outline visible independently of selection. Show progress as a native bar paired with a whole percentage and a usable accessible label. Use the data returned by the active torrent client for progress, category, and status. Apply the normalized state groups from S03 when adding status filters. [Dashboard markup](../../src/web-ui/index.html) · [API contracts S03](steps/S03-api-contracts.md)

### Torrent details and files

Use the same component for the desktop inspector and the dedicated page. The torrent name leads, followed by progress and status side by side, then the save path across the full width. Wrap long names and paths. Place **Refresh** as an outlined secondary button and **Recheck** as the filled primary button. Keep **Open page** as a text link in the desktop action row. Use the **Files** heading with a small count and rows that show the file name and a right-aligned percentage. [Shared detail component](../../src/web-ui/resources/js/torrent-details.js) · [Dedicated detail page](../../src/web-ui/torrent-details.html)

### Buttons and forms

- Give each action group one filled primary action where there is a clear next step. Use outlined buttons for secondary actions and links for navigation. Group related actions and let them wrap with a `0.5rem` gap.
- Use native controls with visible labels. Place hints and validation messages beside the field they describe. Use placeholders for examples and keep labels available after typing.
- Keep the affected torrent, file, or task visible during a confirmation. For a change to a name or path, show the current value and the proposed value close to the confirm and cancel actions.
- On phones, give controls a touch target of at least `44px`. Let rows and form fields grow with their contents and keep primary actions accessible by touch and keyboard.

## Feedback and focus

Use concise inline messages near the list, form, or detail panel they affect. Pair visual cues with text. Use the shared blue outline on keyboard focus at `2px` with a `3px` offset. When a keyboard user selects a torrent on desktop, leave focus on the row link so they can continue through the list. When transient UI closes, return focus to the control that opened it. Use native HTML landmarks, headings, links, buttons, tables, and form labels.

| State | Interface behavior |
| --- | --- |
| Initial load | Show `Loading torrents…` or `Loading details…` in the relevant area. Display a result count once a list is available. |
| Empty or no matches | Show `No torrents to display.` for an empty instance. For future search and filters, use a distinct no-match message and keep the controls reachable. |
| Initial failure | Explain which list or detail failed. Keep the detail **Refresh** action available when the torrent can be requested again. |
| Refresh in progress or failed | Keep the last usable values visible while refreshing and after a failure. When the dashboard freshness feature is added, preserve its last successful timestamp until the next successful refresh. |
| Mutation pending | Show the operation in context and prevent repeated submission while the request is pending. Discard superseded detail reads when the user changes selection. |
| Accepted, complete, or uncertain | Use wording that matches the result reported by the client. `Recheck requested.` confirms submission. Show progress and a completed outcome only when the client supplies evidence. Use the same distinction for a location change followed by a check. |
| Rejected or invalid | Use the error color with a short explanation and retain entered values when the user can correct them. Reconcile an uncertain mutation with the saved or client-reported state before retrying. |

Use a polite live region for status changes and connect field errors to their inputs. Render client-supplied torrent names, paths, categories, file names, and task titles as text. Use the shared request and error contracts for new workflows. [Shared UI step S04](steps/S04-ui-foundation.md) · [Shared product requirements](../wiki/features.md#shared-requirements)

## Patterns for planned features

Use these locations and interaction patterns as the corresponding steps are implemented. [Feature list](../wiki/features.md)

| Feature | Fit with the workbench |
| --- | --- |
| [F-01 Connection](../wiki/features.md#f-01-qbittorrent-connection) | Expose connection problems in the torrent area and keep a successful empty list distinct from a failed read. Keep media tasks available during torrent connection failures. |
| [F-02 Dashboard](../wiki/features.md#f-02-torrent-dashboard) | Group name search, category, and status controls above the list. When stacked on phones, keep search easy to reach and show which filters are active. Preserve the filter and search values after refresh or return from details. |
| [F-03 Add a torrent](../wiki/features.md#f-03-torrent-addition) | Put **Add torrent** with the dashboard actions. Use a labeled magnet link or torrent URL field and keep feedback with the form until the outcome is clear. |
| [F-04 Rename](../wiki/features.md#f-04-assisted-renaming) | Start from a file or folder in the detail view. Put the current and editable proposed names together, then offer **Cancel** and **Rename**. Refresh the file list from the client after the operation. |
| [F-05 Reseeding](../wiki/features.md#f-05-assisted-reseeding) | Show the current and requested paths in context. Explain that qBittorrent must be able to access the path. Show the location outcome and integrity check state separately. |
| [F-06 Recheck](../wiki/features.md#f-06-forced-recheck) | Keep the action and its feedback with the selected torrent. Show progress, outcome, or uncertainty as reported by the client. |
| [F-07 Media tasks](../wiki/features.md#f-07-media-to-do-list) | Reuse the page shell and list density. Give the form a title and category field. Show each task's saved category and `To do` or `Completed` status with a labeled completion action. |

## Shared frontend code

Use `.app-width`, `.app-header`, and `.theme-control` for the page shell. Use `.app-button` and its `.app-button-primary` modifier for actions, and `.view-message` for inline feedback. Keep the shared tokens and component rules in the existing stylesheet. Reuse `createTorrentDetails()` for any view that presents the same torrent details and actions. The runtime pages use native HTML controls, local CSS and browser JavaScript so they also load on an isolated network. [Shared stylesheet](../../src/web-ui/resources/css/index.css) · [Shared detail component](../../src/web-ui/resources/js/torrent-details.js)

## Review checklist for new screens

- Check the screen alongside the existing dashboard and details in both appearances. Use a contrast ratio of at least `4.5:1` for ordinary text against its rendered background.
- Check widths of `320px`, `390px`, and desktop. For workbench changes, check both `689px` and `690px`. Look for wrapped labels, long names and paths, clipped focus rings, and horizontal overflow.
- Complete the main flow with keyboard and touch. Verify focus order, readable labels, visible focus, and status messages that make sense without color.
- Use sample data to exercise loading, empty, error, and success states. For a mutation, check repeat clicks, a failed request, and how confirmed data is restored or refreshed.
- Record validation in the relevant development step. Update this guide when an approved change becomes a shared interaction or style rule. [Development guide](README.md#record-implementation)
