# Torrent Web Manager interface guide

**Approved redesign · 2026-12-11**

The approved redesign keeps the **Slate Blue** palette and puts global navigation in a sidebar on desktop and a hamburger menu on smaller screens. The torrent list stays visible beside the inspector on wide screens. On narrower screens, the same torrent opens in a dedicated view.

Use the approved mockup to evaluate the layout with sample data. The earlier Slate Blue workbench preview records the previous design. The S19 implementation record links the current Vue entry points and validation. [Approved mockup](previews/ui-redesign.html) · [Earlier workbench preview](previews/torrent-workbench.html) · [S19 integration](../planning/steps/S19-ui-redesign-integration.md) · [Product requirements](../product/README.md)

## Visual hierarchy

- Give each page a clear title and an area for its main task. Move details, progress, and contextual actions close to the item they affect.
- Use the blue accent for the current selection, focus, progress, and the main action. Use quiet text and surfaces for supporting information. Keep the page background visually separate from the work surfaces.
- Use one border around a list or related group and thin dividers within it. Prefer spacing and typography for hierarchy. Add visible labels, counts, and icons when they convey information or help people act.
- Keep global destinations in the shared navigation. Put page actions near the title or list they affect and torrent-specific actions in the selected torrent's details.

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

Use a dark slate surface for the desktop navigation and mobile brand bar in both appearances. Pair each client-reported state label with the same color in its badge and progress bar. Use blue for downloading, green for seeding, amber for checking, red for errors, and neutral slate for other groups. Keep the state text and progress percentage visible.

Place **Appearance** in **Settings** on desktop and mobile. Offer **System**, **Light**, and **Dark**. Default to **System** and follow changes in the operating system appearance while it is selected. Apply the choice across every page and preserve it across reloads. The shared appearance module reads `torrent-web-manager.theme` from browser storage and applies the resolved mode through `data-mode` on the document root. [Settings page](../../src/web-ui/app/SettingsPage.vue) · [Shared appearance module](../../src/web-ui/app/appearance.js)

Place **Language** beside **Appearance** in Settings on both layouts. Display each language in its own language, apply the selected option immediately, and use the existing `torrent-web-manager.language` preference across pages and reloads. [S21 language preference](../planning/steps/S21-settings-language.md)

## Typography and spacing

Use `system-ui, sans-serif`. Keep names and actions in sentence case with familiar labels such as **Refresh**, **Recheck**, and **Open page**. Use monospace for filesystem paths and tabular figures for adjacent percentages.

| Element | Approved size and treatment |
| --- | --- |
| Page title | `clamp(2rem, 3.5vw, 2.75rem)`, weight `740` |
| Inspector title | `1.35rem`, wraps to show the full name |
| Brand | `0.925rem`, with the download mark |
| Torrent names and action labels | `0.875rem`, semibold |
| Counts and secondary labels | `0.8125rem`, with tabular figures for comparable counts and percentages |
| Table headings and metadata labels | `0.75rem`, with muted color and medium weight for headings |

Use a `1rem` minimum page gutter with room to expand on wider screens. Keep the `1px` slate borders and use the approved mockup's `0.75rem` panel radius and `0.5rem` control radius. Keep table rows compact while letting names, paths, and action groups wrap. [Approved mockup](previews/ui-redesign.html)

## Layout and navigation

The shared navigation contains **Torrents**, **Media tasks**, optional **Logs**, and **Settings**, in that order. On narrow screens the **Menu** button beside the brand opens the same destinations. Leave search, filter shortcuts, pagination, and mutations in their respective views. Identify the current destination visually and with `aria-current`. When the menu closes without navigation, return focus to **Menu**. After navigating, move focus into the destination.

| Viewport in the approved mockup | Navigation | List and details |
| --- | --- | --- |
| Up to `54rem` (`864px` at the default font size) | Hamburger menu in the brand bar | Single-column list with dedicated torrent details |
| Over `54rem` through `64rem` (`1024px`) | Sidebar | Single-column list with dedicated torrent details |
| Over `64rem` | Sidebar | List and inspector side by side. Select the first visible torrent when the list loads and update the inspector on selection. |

Keep torrent names as real links to `torrent-details.html?id=…`. On wide screens, ordinary selection updates the inspector in place. **Open page**, modified clicks, and direct URLs open the dedicated view. Provide a clear **Back to torrents** link and restore the search, filters, page size, and current page on return. [Dashboard component](../../src/web-ui/app/Dashboard.vue) · [Dashboard step S05](../planning/steps/S05-dashboard.md)

## Components and placement

### Torrent list

Keep the last successful refresh time near the page title. Above 40rem, label **Refresh**, **Operations** and **Add torrent** beside their icons. Through 40rem, align the **Refresh** and **Operations** icons with **Torrents** and place the labeled **Add torrent** button on its own row. Place **All torrents**, **Downloading**, **Seeding**, and **Errors** above the list with icons on desktop and compact counts on mobile. Their counts cover the active instance. Keep the name search visible, with category and status under **Filters**. Show the funnel with a caption on desktop. Through 40rem keep just the icon, accessible name and active filter badge on the same row as search. Place pagination below the results and preserve the supported page sizes of 20, 50, and 100.

Follow the [approved Status mockup](previews/status-filters.html) and the [15 filter definitions](../user/torrents.md#find-a-torrent). Group the options under General, Execution, Traffic, Waiting and Operations. Keep zero counts visible. Pair each localized label with an icon and a right-aligned instance count in the menu and selected value. Show the matching result count separately beside the list heading.

Keep a single selection synchronized with the four quick views. Reuse their icons. Leave keyboard focus on the combobox and identify the active option as the user moves with arrows, Home, End or typed prefixes. Skip group headings and scroll the active option into view. Enter, Space or a tap selects an option. Escape closes without changing the selection.

Use a semantic table with **Name**, **Status**, and **Progress** columns. At widths up to `40rem` (`640px` at the default font size), give the linked name and category the full row width. Place the status badge beside the progress bar and percentage underneath. Keep the column labels available to assistive technology. Allow the full name to wrap on both layouts, preferring breaks after dots and underscores on phones.

When the inspector is visible, mark its selected row with `--app-hover`, an inset blue bar, and `aria-current` on the link. Keep the focus outline visible independently of selection. Pair a native progress bar with a percentage and an accessible label. Pair each row's status icon with a short activity label. Give a completed stopped torrent a check mark and an incomplete stopped download a stop square. Use the data returned by the active torrent client and the normalized state groups from S03. [API contracts S03](../planning/steps/S03-api-contracts.md)

Follow the [approved search and sort preview](previews/search-sort.html). Keep the clear-search cross inside the field and **Sort** immediately after **Filters**. Through 40rem use 44px icon buttons, a filter count badge and a dot for custom order. Include the field and direction in the accessible name and show the summary below the row. When ordering by addition time or size, show that value under the torrent name.

Open the dialog on the selected field. Use native radio groups for field and direction. Apply commits the order. Escape and Cancel discard edits. Return focus to Sort on close. Place **Default torrent order** after **Language** in Settings. Use one localized selector for client order and all field and direction combinations. See [S35](../planning/steps/S35-search-sort.md).

### Add torrent

Use the same vertical order on desktop and phones. Place the link textarea and its one-per-line hint first. Put the file picker next, followed by the shared category selector, feedback, and actions. Show a selected file's name, size, and removal control next to the picker. Keep both inputs available in the same dialog.

Label the textarea and category selector, give the dialog an accessible title, and return focus to **Add torrent** on close. Let results show the original line number or filename until a matching torrent supplies a name. Keep names and actions within the dialog at 320 CSS pixels. **Check again** reads the torrent list, and **Open torrent** uses the dashboard's detail destination.

### Torrent categories

Place the category management panel in **Settings**, after **Default torrent order**. Show each name and its direct torrent count. Give the remove button an accessible name that includes the category. Explain when a category has subcategories and focus **Cancel** when the confirmation opens. On close, return focus to the opener or the panel heading if the row is gone. This keeps the phone's keyboard closed until the user chooses the text field.

### Multiple selection

The [original preview](previews/bulk-actions.html) and [initial approval](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/38#issuecomment-8094521814) document the workflow. The [S33 C3 revision](../planning/steps/S33-bulk-actions.md#work-history) supersedes the toolbar layout. Keep the selection toggle beside the list heading. Pair the checkmark with **Select** and the cross with **Exit selection**. Through 40rem, show only the icon, preserve the accessible label and let the count wrap below the heading. Hide the inspector, replace name links with labelled checkboxes and keep the selected hashes independent of the visible page.

Keep a single sticky toolbar below search and above the list. Group **Select page** and **All items** with their counts. Show a pressed state when the whole group is selected. Pressing the button in that state deselects that group. The selected and hidden counts open a review of the entire selection. Put **Actions** at the end of the toolbar. Preserve accessible names and 44px touch targets. Through 40rem, expand three labelled buttons with descriptions under the counts. Above 40rem use an anchored dropdown with the same commands and a summary. Opening the dropdown keeps the rows in place. Escape closes the commands before leaving selection. Focus **Cancel** first on removal.

Keep the toolbar and selection controls visible at zero selected. Disable **Actions** and the selection review until a torrent is selected. Cancel a touch hold on movement, scrolling or pointer cancellation and capture the resulting click after selection starts. Use the shared folder browser for the common destination. Show exclusions before confirmation, then display group counts, diagnostic IDs and per-item outcomes in **Operations**.

### Torrent details and files

Use the same component for the inspector and the dedicated page. Give the name a tinted header and wrap long titles. Place the status icon, the more specific status label, and the percentage above a full-width progress bar in the selected state's color. Show the category and save path below, with the path in a shaded block that can wrap. Keep **Open page** in the inspector header and place **Recheck**, file and folder renaming, and reseeding with the selected torrent and its related data. Under **Files**, show a count and rows with the file name and a right-aligned percentage. [Shared detail component](../../src/web-ui/app/components/TorrentDetails.vue) · [Dedicated detail page](../../src/web-ui/torrent-details.html)

Place **Stop** and **Remove torrent** with the other torrent actions. In the removal dialog, show the torrent name and explain that downloaded files stay on disk. Set initial focus to **Cancel** and use the error color for the destructive confirmation button. Closing the confirmation returns focus to the opener when the torrent remains available. Confirmed removal returns focus to the list on desktop or navigates back to the filtered dashboard from the dedicated page.

### Media tasks

Keep task creation above the task list with the title, category, and add action easy to reach. Place the optional description and magnet inputs in a disclosure. Place editing, completion, and deletion with the affected task. Show its category and status, and keep the description and magnet links available in its details or edit form. [Media task feature](../product/features.md#f-07-media-to-do-list)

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
| Empty or no matches | Show `No torrents to display.` for an empty instance. Use a distinct no-match message for filtered results and keep the controls reachable. |
| Initial failure | Explain which list or detail failed. Keep the detail **Refresh** action available when the torrent can be requested again. |
| Refresh in progress or failed | Keep the last usable values and the last successful timestamp visible while refreshing and after a failure. |
| Mutation pending | Show the operation in context and prevent repeated submission while the request is pending. Discard superseded detail reads when the user changes selection. |
| Accepted, complete, or uncertain | Use wording that matches the result reported by the client. `Recheck requested.` confirms submission. Show progress and a completed outcome only when the client supplies evidence. Use the same distinction for a location change followed by a check. |
| Rejected or invalid | Use the error color with a short explanation and retain entered values when the user can correct them. Reconcile an uncertain mutation with the saved or client-reported state before retrying. |

Use a polite live region for status changes and connect field errors to their inputs. Render client-supplied torrent names, paths, categories, file names, and task titles as text. Use the shared request and error contracts for new workflows. [Shared UI step S04](../planning/steps/S04-ui-foundation.md) · [Shared product requirements](../product/features.md#shared-requirements)

## Feature placement

Apply these placements when integrating the redesign. [Feature list](../product/features.md)

| Feature | Fit with the workbench |
| --- | --- |
| [F-01 Connection](../product/features.md#f-01-qbittorrent-connection) | Expose connection problems in the torrent area and keep a successful empty list distinct from a failed read. Keep media tasks available during torrent connection failures. |
| [F-02 Dashboard](../product/features.md#f-02-torrent-dashboard) | Group name search, category, and status controls above the list. When stacked on phones, keep search easy to reach and show which filters are active. Preserve the filter and search values after refresh or return from details. |
| [F-03 Add a torrent](../product/features.md#f-03-torrent-addition) | Put **Add torrent** with the dashboard actions. Use a labeled magnet link or torrent URL field and keep feedback with the form until the outcome is clear. |
| [F-04 Rename](../product/features.md#f-04-assisted-renaming) | Start from a file or folder in the detail view. Put the current and editable proposed names together, then offer **Cancel** and **Rename**. Refresh the file list from the client after the operation. |
| [F-05 Reseeding](../product/features.md#f-05-assisted-reseeding) | Show the current and proposed paths. Keep the proposed path editable and use it to open the accessible folder browser, where users can inspect subfolders and files. Selecting or proposing a folder edits the form. Confirmation applies the location and starts the recheck flow. |
| [F-06 Recheck](../product/features.md#f-06-forced-recheck) | Keep the action and its feedback with the selected torrent. Show progress, outcome, or uncertainty as reported by the client. |
| [F-07 Media tasks](../product/features.md#f-07-media-to-do-list) | Reuse the page shell and list density. Give the form a title and category field. Show each task's saved category and `To do` or `Completed` status with a labeled completion action. |

## Shared frontend code

Keep one shared Vue shell and one implementation of appearance handling across the browser entry points. Reuse `TorrentDetails` for the inspector and the dedicated page. Keep semantic color roles in the shared stylesheet and reuse shared request and feedback components. The runtime pages use native controls, local CSS, and compiled Vue assets so they can load on an isolated network. [Shared stylesheet](../../src/web-ui/resources/css/index.css) · [S19 integration](../planning/steps/S19-ui-redesign-integration.md)

## Logs

Follow the [approved prototype](previews/logs.html) and [D-07](decisions/D-07.md). Display health and retention near **Refresh**, counts above the results and UTC timestamps in each expandable row. Keep filters and related events local to the [viewer](../../src/web-ui/app/LogsPage.vue). Retain previous results with a warning after failed reads. Use shared Settings for theme and language. The prototype's outage button is a simulation control.

Align **Filters** and **Reset** with the search input on desktop. Keep the buttons together below the input on narrow phones. At widths up to 40rem, place the total above a single row of **INFO**, **WARNING** and **ERROR** counts. Show **DEBUG** and **CRITICAL** below when present.

Show 50 events per page in both the list and Raw view. Keep the total and severity counts scoped to all matching pages.

Expanded DEBUG rows show the client method and localized counters when present. Keep zero counts visible and allow the details to wrap on phones.

Keep the **Raw** toggle beside **Refresh**. Preserve filters, page and expanded rows when switching views. Render the current API records as read-only JSONL with soft wrapping. Offer **Copy page** for those records and **Copy JSON** in individual details. Announce success or select the text for manual copying when clipboard access fails. See [Copy log events](../user/README.md#copy-log-events).

## Review checklist for new screens

- Check the screen alongside the existing dashboard and details in both appearances. Use a contrast ratio of at least `4.5:1` for ordinary text against its rendered background.
- Check widths of `320px`, `390px`, and desktop, along with `864px` and `865px` for navigation and `1024px` and `1025px` for the inspector. Look for wrapped labels, long names and paths, clipped focus rings, and horizontal overflow.
- Verify menu destinations with and without Logs enabled, using keyboard and touch. Exercise Escape and focus return, filters and pagination on the list, and the back link from dedicated details.
- Check **System**, **Light**, and **Dark** in **Settings**. Verify that navigation and reload preserve the choice and that **System** responds to the operating system.
- Use sample data to exercise loading, empty, error, and success states. For a mutation, check repeat clicks, a failed request, and how confirmed data is restored or refreshed.
- Record validation in the relevant development step. Update this guide when an approved change becomes a shared interaction or style rule. [Development guide](../planning/README.md#record-implementation)
