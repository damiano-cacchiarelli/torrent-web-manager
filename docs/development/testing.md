# Testing

[Development guide](README.md) · [CI checks](../../.github/workflows/checks.yml)

## Offline checks

From the repository root, activate the [Python 3.14 environment](../user/getting-started.md#local-python) with `. .venv/bin/activate` in a POSIX shell or `.\.venv\Scripts\Activate.ps1` in PowerShell.

```sh
python -m pip install -r requirements-dev.txt
python -m pip check
python -m unittest discover -s tests -v
```

The suite covers [API, configuration and SQLite](../../tests/test_workflows.py), [console logging](../../tests/test_console_logging.py) and [release logic](../../tests/test_release.py). It uses temporary data and requires no live torrent client.

For documentation changes run the following check from the checkout with Python alone. It verifies relative Markdown links and headings, tracker IDs and dependencies, decision references and the coverage matrix.

```sh
python .github/scripts/check_docs.py
```

Review [documentation impact](documentation.md#local-checks) for code changes. The [review tests](../../tests/test_docs_impact.py) exercise path matching, exceptions and Git comparisons.

## Browser checks

Use the Node.js version from [local setup](../user/getting-started.md#local-python). Build the Vue pages before running the [offline walkthrough](../../tests/browser_workflows.py), including [preferences](../../tests/browser_preferences.py) and [recovery](../../tests/browser_recovery.py).

```sh
npm --prefix src/web-ui ci
npm --prefix src/web-ui run build
python -m playwright install chromium
python tests/browser_workflows.py --offline --browser chromium
```

On Linux, CI uses `python -m playwright install --with-deps chromium` to install system libraries too. For interactive development, start FastAPI on port 8000 and run `npm --prefix src/web-ui run dev` in another terminal. Vite serves <http://127.0.0.1:5173/> by default and forwards `/api` requests to FastAPI. Rebuild to serve your changes from port 8000.

CI also builds a Linux container with a legacy YAML version and checks ping, embedded version and task storage. The image runs as UID 10001. In restrictive checkouts ensure copied application files and the mounted YAML are readable by that UID. Keep credentials in the environment. See the [release guide](releases.md) for publication.

## Torrent addition

Run the [upload boundary tests](../../tests/test_torrent_upload.py) with the unit suite. They cover empty categories, metadata identity, duplicates, malformed bodies, byte limits, rejection, timeout, diagnostic redaction and cleanup of spooled uploads.

The [browser walkthrough](../../tests/browser_add.py) covers the vertical layout, keyboard dismissal, replacement, category propagation, partial results and read-only recovery. In the live walkthrough the manager uploads the metadata to the receiving qBittorrent profile. A second disposable profile seeds a synthetic file over loopback. Compare the receiver's category and downloaded bytes after progress reaches 100%. The walkthrough also covers the existing link workflow.

The same live walkthrough creates a category in Settings, checks duplicate feedback and uses the new category in Add torrent. It cancels and then confirms removal at 320 CSS pixels, checks keyboard focus, and verifies that the category disappears while the torrent and its bytes are retained. The API tests cover child categories and a count mismatch.

The offline touch check starts with focus in the category name field, then cancels and confirms removal. It verifies that the draft survives, the field receives no focus during removal, and the next Tab can reach the field from the panel heading.

## Torrent search and order

The [offline sort checks](../../tests/browser_sort.py) exercise a browser default, explicit overrides, unavailable storage, partial terms, accent and separator handling, each direction across three matching pages, missing values, numeric names, ties and selected hashes. Verify the search field and both buttons at 320, 375 and 390 CSS pixels with two filters and a custom order. Check that Escape and Cancel restore focus without changing the order. The [live workflow](../../tests/browser_workflows.py) compares the addition timestamp and total size with the disposable client's torrent info.

## Dashboard status filters

The [offline walkthrough](../../tests/browser_preferences.py) compares all 15 options with a state matrix, including legacy paused states, queued checks, errors, transfer rates and rounded progress. The 104-row regression case has 3 stalled uploads, 32 queued uploads, 68 stopped uploads and 1 metadata download. Expect 35 seeding, 103 completed, 36 running, 68 stopped and 1 downloading. Check that filtering by name and category changes the result count while status totals survive a failed refresh. [Transfer checks](../../tests/browser_recovery.py) cover stop and removal.

For the [S34 comparison](../planning/steps/S34-status-filters.md), use a separate disposable client with queueing enabled, one active upload and one active torrent allowed. Count slow torrents toward the limits. Add three complete private fixtures without peers and wait for one stalled upload and two queued uploads. Compare the three names under Seeding in both UIs. Expect three completed, three running, three inactive and one stalled. The manager also shows two under Queued. For activity differences on older clients see [Find a torrent](../user/torrents.md#find-a-torrent).

## Bulk operations

Run [queue tests](../../tests/test_bulk.py) with the unit suite. They cover SQLite reopen, preflight conflicts, cancellation, a rejected check, ambiguous writes, client-initiated checks and deliberate retry. [Browser coverage](../../tests/browser_bulk.py) runs in the offline and live walkthroughs.

The offline walkthrough checks the phone layout at 320, 390 and 640px. Verify that Refresh and Operations align with the title, Add torrent starts on a new row and the selection toggle stays beside the list heading. Icon buttons retain their accessible names and 44px targets. Verify both toggle states beside the list heading. At 640px only the checkmark or cross is visible. At 641px the icons are accompanied by **Select** or **Exit selection**. Test the cross after a long press and with phone actions expanded. Open Actions and resize through 640px. Check that the toolbar stays at the top when scrolling. The buttons expand below the counts on phones. The desktop menu leaves the toolbar height unchanged. Test arrow keys, End, Escape, outside clicks and focus return after cancellation.

1. With 125 synthetic rows, scroll and cancel a touch. Hold once to select, toggle by touch and return to normal navigation. Check Space, Shift-click, Escape, the inspector, a new arrival and a disappeared hash. Press each scope button twice. Deselecting a page or filtered result set preserves selections outside that group. At zero selected, verify that the toolbar remains visible, scope buttons can still select torrents and **Actions** is disabled. Reach zero by toggling a row, toggling a scope, using **Clear selection** and refreshing after the last selected torrent disappears. Verify the hidden count and Cancel focus in English and Italian.
2. With the disposable client, stop two active transfers and one stopped torrent. Move two to the third torrent's directory, close the page, reopen **Operations** on a phone and verify all paths. A check missed between polls must remain unconfirmed. Cancel removal, then remove the group through a filter hiding two rows. Compare file bytes.
3. The live test stops the manager after the first move of a second group. It verifies both destinations and the original item IDs after restarting with the same queue and client. For manual testing, also interrupt a slow cross-volume move. Check the client state and item ID before any retry. Verify a single move, a single recheck or an observed automatic check, cancellation of unsent work and no repeat of uncertain writes.

## Persistent logging

Compare INFO and DEBUG with the same synthetic links. Inspect the call method, duration, zero and nonzero counts, duplicate results, missing counts on older responses, failed calls, numbered observations and expiration. Verify that search text stays private and repeated successful archive reads add no events. The offline browser check also injects a DEBUG result to verify localized zero counts at 320 px. Run both container phases with `-e TWM_LOG_LEVEL=DEBUG` to include diagnostic records and check the same eight business outcomes after recreation.

The [offline viewer check](../../tests/browser_logs.py) starts with a disposable JSONL archive. It verifies the desktop and phone menu, keyboard interaction, combined filters, paging, related events, failed reads, recovery and translated search. The remaining offline walkthrough runs with both switches disabled and checks that the viewer returns 404.

The layout checks compare the positions and heights of the search input and buttons on desktop. At 320, 390 and 640 px they also verify that the three standard severity counts share a row below the total.

The browser check compares two Raw pages of 50 and four records with a single API response for all 54 events. It tests copying both pages, navigation, related IDs, empty results and individual JSON copying, and checks that toggling and copying issue no archive requests. Clipboard writes are simulated so the test leaves the system clipboard untouched. Test automatic copying and manual selection on the actual deployment, including plain HTTP on a phone.

[Archive tests](../../tests/test_log_archive.py) exercise rotation, restart, retention, filtering, queue saturation, permission errors, disk full and redaction. To repeat the three-day investigation with a built preview image, use a fresh Docker volume. The [fixture](../../tests/container_logging.py) runs the manager on container loopback, substitutes the client and UTC clock, and lowers the file limit to 1 KiB to force rotation. The second container must find eight distinct add IDs, one confirmed presence, two pending and five other outcomes. Check console output for accidental exposure of the synthetic marker `SECRET`.

```sh
volume=$(docker volume create)
docker run --rm -i --network none -v "$volume:/logs" "$TWM_PREVIEW_IMAGE" python - seed < tests/container_logging.py
docker run --rm -i --network none -v "$volume:/logs" "$TWM_PREVIEW_IMAGE" python - check < tests/container_logging.py
docker volume rm "$volume"
```

For real SMB acceptance use a dedicated host-mounted share, disposable data and the [preview procedure](preview-environments.md). Record the number of files, bytes and timings for a filtered page and summary before and after a disconnect. Verify that torrents remain responsive, inspect writer health and dropped counts, restore storage, and confirm a new event and any gap marker. Repeat with write access denied and a test quota exhausted. Never interrupt a production mount.

## Functional review

Use an [isolated preview](preview-environments.md) to check a proposed revision before integration. Record the observed results against the issue criteria. During stabilization, run the [regression checklist](releases.md#regression-checklist) against each pinned beta.

## Optional Windows walkthrough

Install Chrome and desktop qBittorrent, then run this command from the activated environment in PowerShell.

```powershell
python tests/browser_workflows.py "C:\Program Files\qBittorrent\qbittorrent.exe"
```

The [walkthrough](../../tests/browser_workflows.py) runs the seven use cases with a temporary [client profile](../../tests/live_profile.py), private synthetic torrents, a local HTTP source, temporary SQLite storage and FastAPI. It includes [controlled recovery tests](../../tests/browser_recovery.py) for short transitions. It closes the test processes afterward. Repeat it when changing client compatibility or file handling. For visual changes also use the [screen checklist](ui-guide.md#review-checklist-for-new-screens).
