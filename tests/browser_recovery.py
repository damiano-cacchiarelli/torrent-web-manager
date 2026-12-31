"""Controlled browser responses for transitions too brief to reproduce reliably on disk."""
import base64
from pathlib import PurePosixPath
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect


def location_browser(page, base):
    torrent_hash = "e" * 40
    data = dict(hash=torrent_hash, name="Folder browser", state="stoppedUP", state_group="Stopped",
                save_path="/downloads", category="", progress=1, files=[], pieces_have=5, pieces_num=5)
    directories = {
        "/downloads": (["Library", "Empty"], []),
        "/downloads/Library": (["disc"], ["cover.png"]),
        "/downloads/Library/disc": ([], ["Track #1 with a long title " + "x" * 72 + ".flac"]),
        "/downloads/Empty": ([], []),
    }
    reads, writes = [], []
    resource = "**/api/torrents/" + torrent_hash

    def contents(route):
        assert route.request.method == "GET"
        query = parse_qs(urlsplit(route.request.url).query)
        assert query["include_files"] == ["true"]
        path = PurePosixPath(query["path"][0])
        reads.append(str(path))
        entry = directories.get(str(path))
        if entry is None:
            route.fulfill(status=404, json={"detail": "Directory does not exist."})
            return
        folders, files = entry
        route.fulfill(json={
            "path": str(path), "windows": False,
            "parents": [{"name": parent.name or "/", "path": str(parent)} for parent in reversed(path.parents)],
            "folders": [{"name": name, "path": str(path / name)} for name in folders],
            "files": [{"name": name, "size": 20} for name in files],
        })

    def confirm(route):
        assert route.request.method == "POST"
        writes.append(route.request.post_data_json)
        data.update(save_path=writes[-1]["location"], state="checkingUP", state_group="Checking")
        route.fulfill(json={"status": "ok", "outcome": "accepted", "path": data["save_path"]})

    page.route("**/api/torrents?*", lambda route: route.fulfill(json=[data]))
    page.route(resource + "?*", lambda route: route.fulfill(json=data))
    page.route(resource + "/location/contents?*", contents)
    page.route(resource + "/location?*", confirm)
    page.emulate_media(reduced_motion="reduce")
    opener = page.get_by_role("button", name="Change save location and recheck", exact=True)
    proposal = page.get_by_label("New save path")
    inline_folders = page.locator(".change-form").get_by_role("combobox", name="Subfolders")
    browse = page.get_by_role("button", name="Browse…")
    dialog = page.get_by_role("dialog", name="Browse save locations")
    current_path = page.locator("[data-path]")
    notice = page.locator("[data-operation]")
    confirm_button = page.get_by_role("button", name="Confirm and recheck", exact=True)

    page.goto(base + "/?id=" + torrent_hash)
    opener.click()
    expect(page.get_by_role("heading", name="Change save location and recheck")).to_be_visible()
    expect(proposal).to_be_focused()
    expect(inline_folders).to_have_count(0)
    proposal.fill("/downloads/Library")
    browse.press("Enter")
    expect(dialog.get_by_role("heading", level=2)).to_be_focused()
    expect(dialog.get_by_text("cover.png", exact=True)).to_be_visible()
    expect(dialog.get_by_text("20 B", exact=True)).to_be_visible()
    assert reads == ["/downloads/Library"]
    dialog.get_by_role("button", name="disc", exact=True).press("Enter")
    expect(dialog.get_by_text("Track #1 with a long title", exact=False)).to_be_visible()
    dialog.get_by_role("button", name="Library", exact=True).click()
    dialog.get_by_role("button", name="disc", exact=True).click()
    expect(dialog.get_by_text("Track #1 with a long title", exact=False)).to_be_visible()
    dialog.get_by_role("button", name="Select this folder").click()
    expect(dialog).to_be_hidden()
    expect(proposal).to_have_value("/downloads/Library/disc")
    expect(browse).to_be_focused()
    expect(current_path).to_have_text("/downloads")
    assert not writes
    confirm_button.click()
    expect(current_path).to_have_text("/downloads/Library/disc")
    expect(notice).to_contain_text("Checking torrent data")
    assert writes == [{"current_path": "/downloads", "location": "/downloads/Library/disc"}]
    data.update(state="stoppedUP", state_group="Stopped")
    expect(notice).to_contain_text("All data is complete.")

    page.set_viewport_size({"width": 375, "height": 720})
    page.goto(base + "/torrent-details.html?id=" + torrent_hash)
    opener.click()
    expect(inline_folders).to_have_count(0)
    page.evaluate("document.documentElement.style.fontSize = '125%'")
    page.evaluate("document.documentElement.dataset.mode = 'dark'")
    proposal.clear()
    browse.click()
    expect(dialog.get_by_text("Track #1 with a long title", exact=False)).to_be_visible()
    page.keyboard.press("Escape")
    expect(proposal).to_have_value("")
    proposal.fill("/downloads/Library")
    browse.click()
    dialog.get_by_role("button", name="disc", exact=True).click()
    expect(dialog.get_by_text("Track #1 with a long title", exact=False)).to_be_visible()
    assert dialog.evaluate("(el) => getComputedStyle(el).colorScheme") == "dark"
    for width, height in [(375, 720), (720, 375), (320, 620)]:
        page.set_viewport_size({"width": width, "height": height})
        assert dialog.evaluate("(el) => el.scrollWidth <= el.clientWidth && el.offsetHeight <= innerHeight")
        for name in ("Close", "/", "New folder", "Select this folder"):
            bounds = dialog.get_by_role("button", name=name, exact=True).bounding_box()
            assert bounds["height"] >= 44 and bounds["width"] >= 44
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    expect(browse).to_be_focused()
    expect(proposal).to_have_value("/downloads/Library")
    proposal.fill("/downloads")
    browse.click()
    dialog.get_by_role("button", name="Empty", exact=True).click()
    expect(dialog.get_by_text("No files or folders visible.")).to_be_visible()
    dialog.get_by_role("button", name="Select this folder").click()
    expect(proposal).to_have_value("/downloads/Empty")
    browse.click()
    dialog.get_by_role("button", name="New folder", exact=True).click()
    name = dialog.get_by_label("New folder name")
    expect(name).to_be_focused()
    name.fill("../outside")
    name.press("Enter")
    expect(dialog.get_by_text("Enter a valid name for a single folder.")).to_be_visible()
    name.fill("New album")
    dialog.get_by_role("button", name="Use new folder").click()
    expect(proposal).to_have_value("/downloads/Empty/New album")
    expect(page.get_by_text("qBittorrent creates this folder when you confirm the location change.")).to_be_visible()
    expect(current_path).to_have_text("/downloads/Library/disc")
    assert len(writes) == 1
    confirm_button.click()
    expect(current_path).to_have_text("/downloads/Empty/New album")
    expect(notice).to_contain_text("Checking torrent data")
    assert writes[1:] == [{"current_path": "/downloads/Library/disc", "location": "/downloads/Empty/New album"}]
    print("Issue #27: read-only browsing, typed paths, and explicit confirmation in both details views", flush=True)


def transfer_controls(page, base):
    first, second = "1" * 40, "2" * 40
    torrents = {
        key: dict(hash=key, name=name, state="uploading", state_group="Seeding", progress=1,
                  category="", save_path="/downloads", files=[])
        for key, name in [(first, "Archive <sample>"), (second, "Archive second")]
    }
    writes = []
    replies = [409, 200, 503, 200, 200]

    def detail(route):
        path = urlsplit(route.request.url).path.split("/")
        if route.request.method == "GET":
            data = torrents.get(path[-1])
            if data:
                route.fulfill(json=data)
            else:
                route.fulfill(status=404, json={"detail": "Torrent no longer exists on this instance."})
            return
        torrent_hash, action = path[-2:]
        writes.append((torrent_hash, action))
        status = replies.pop(0)
        if status != 200:
            route.fulfill(status=status, json={"detail": "Client rejected the stop." if status == 409 else "Client unavailable."})
            return
        if action == "stop":
            torrents[torrent_hash].update(state="pausedUP", state_group="Stopped")
        else:
            assert action == "remove"
            torrents.pop(torrent_hash)
        route.fulfill(json={"status": "ok", "outcome": "confirmed"})

    page.route("**/api/torrents?*", lambda route: route.fulfill(json=list(torrents.values())))
    page.route("**/api/torrents/**", detail)
    page.goto(base + "/?q=Archive&id=" + first)
    stop = page.get_by_role("button", name="Stop", exact=True)
    opener = page.get_by_role("button", name="Remove torrent", exact=True)
    dialog = page.get_by_role("dialog", name="Remove torrent?")
    confirm = dialog.get_by_role("button", name="Remove torrent", exact=True)
    notice = page.locator("[data-operation]")
    first_row = page.locator(f'[data-hash="{first}"]')

    stop.click()
    expect(notice).to_have_text("Client rejected the stop.")
    expect(first_row.locator(".torrent-state")).to_have_attribute("data-group", "Seeding")
    expect(page.locator("#count-Seeding")).to_have_text("2")
    stop.click()
    expect(first_row.locator(".torrent-state")).to_have_attribute("data-group", "Stopped")
    expect(first_row.locator(".torrent-state")).to_have_text("Completed · Stopped")
    expect(page.locator(".quick-views strong")).to_have_text(["2", "0", "1", "0"])
    expect(page.locator(".workbench-inspector .torrent-state")).to_have_text("Download complete · Torrent stopped")
    expect(page.locator("#count-Seeding")).to_have_text("1")
    expect(notice).to_have_text("Torrent stopped.")
    expect(stop).to_be_disabled()

    opener.press("Enter")
    expect(dialog.get_by_text("“Archive <sample>” will be removed", exact=False)).to_be_visible()
    expect(dialog.get_by_text("Downloaded files will stay on disk.", exact=False)).to_be_visible()
    expect(dialog.get_by_role("button", name="Cancel")).to_be_focused()
    page.keyboard.press("Tab")
    expect(confirm).to_be_focused()
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    expect(opener).to_be_focused()
    assert writes == [(first, "stop")] * 2

    opener.click()
    confirm.click()
    expect(notice).to_have_text("Client unavailable.")
    expect(first_row).to_be_visible()
    expect(opener).to_be_focused()
    opener.click()
    confirm.click()
    expect(first_row).to_have_count(0)
    expect(page.locator(".quick-views strong")).to_have_text(["1", "0", "1", "0"])
    expect(page.get_by_role("heading", name="Archive second")).to_be_visible()
    expect(page.get_by_role("heading", name="Torrent list", exact=True)).to_be_focused()
    expect(page.get_by_text("Its downloaded files were kept.", exact=False)).to_be_visible()

    page.set_viewport_size({"width": 390, "height": 844})
    page.get_by_role("link", name="Archive second", exact=True).click()
    page.emulate_media(reduced_motion="reduce")
    page.evaluate("document.documentElement.style.fontSize = '125%'")
    page.evaluate("document.documentElement.dataset.mode = 'dark'")
    opener.click()
    expect(dialog.get_by_text("Archive second", exact=False)).to_be_visible()
    for width, height in [(390, 844), (375, 640), (320, 620), (640, 375)]:
        page.set_viewport_size({"width": width, "height": height})
        assert dialog.evaluate("(el) => el.scrollWidth <= el.clientWidth && el.offsetHeight <= innerHeight")
        for button in (dialog.get_by_role("button", name="Cancel"), confirm):
            bounds = button.bounding_box()
            assert bounds["height"] >= 44 and bounds["width"] >= 44
    confirm.click()
    expect(page).to_have_url(base + "/?q=Archive")
    expect(page.get_by_text("No torrents to display.")).to_be_visible()
    assert writes == [(first, "stop")] * 2 + [(first, "remove")] * 2 + [(second, "remove")]
    print("Issue #2: rejection, outage, keyboard cancellation, stop, and removal in both layouts", flush=True)


def add_recovery(page, base):
    page.set_viewport_size({"width": 320, "height": 740})
    torrent_hash = "ab" * 20
    encoded = base64.b32encode(bytes.fromhex(torrent_hash)).decode().lower()
    source = f"magnet:?xt=URN%3ABTIH%3A{encoded}"
    data = dict(hash="d" * 40, infohash_v1=torrent_hash.upper(), name="Recovered magnet",
                state="metaDL", state_group="Downloading", category="", progress=0)
    listed = []
    writes = []
    reads = []
    response = {"status": 200, "content_type": "text/html", "body": "<html>Unexpected response</html>"}

    def rows(route):
        reads.append(route.request.method)
        route.fulfill(json=listed)

    def add(route):
        writes.append(route.request.post_data_json["magnet"])
        route.fulfill(**response)

    page.route("**/api/torrents?*", rows)
    page.route("**/api/torrents/add?*", add)
    page.goto(base)
    expect(page.get_by_text("No torrents to display.")).to_be_visible()
    page.get_by_role("button", name="Add torrent", exact=True).click()
    link_input = page.get_by_label("Magnet link or torrent URL")
    feedback = page.locator("#add-feedback")
    check = page.get_by_role("button", name="Check again")
    link_input.fill(source)
    page.get_by_role("button", name="Add", exact=True).click()
    expect(feedback).to_contain_text("Could not confirm the addition")
    expect(link_input).to_have_value(source)
    check.press("Enter")
    expect(check).to_be_enabled()
    expect(feedback).to_contain_text("Could not confirm the addition")
    assert reads == ["GET"] * 3 and writes == [source], (reads, writes)
    assert page.evaluate("document.querySelector('#add-dialog').scrollWidth <= document.querySelector('#add-dialog').clientWidth")
    listed.append(data)
    check.click()
    expect(feedback).to_have_text("Torrent added to the instance.")
    expect(link_input).to_have_value("")
    assert reads == ["GET"] * 4 and writes == [source], (reads, writes)
    page.get_by_role("button", name="Close", exact=True).click()
    expect(page.get_by_role("link", name=data["name"])).to_be_visible()

    v2_hash = "ef" * 32
    source = "magnet:?xt=urn:btmh:1220" + v2_hash
    listed.append({**data, "hash": v2_hash[:40], "infohash_v1": "", "infohash_v2": v2_hash, "name": "Version 2 magnet"})
    response = {"status": 200, "json": {"unexpected": True}}
    page.get_by_role("button", name="Add torrent", exact=True).click()
    link_input.fill(source)
    page.get_by_role("button", name="Add", exact=True).click()
    expect(feedback).to_have_text("Torrent added to the instance.")
    assert writes[-1] == source and len(writes) == 2, writes
    page.get_by_role("button", name="Close", exact=True).click()
    expect(page.get_by_role("link", name="Version 2 magnet")).to_be_visible()

    response = {"status": 409, "json": {"detail": "qBittorrent rejected this link."}}
    page.get_by_role("button", name="Add torrent", exact=True).click()
    link_input.fill("https://archive.example/rejected.torrent")
    page.get_by_role("button", name="Add", exact=True).click()
    expect(feedback).to_have_text("qBittorrent rejected this link.")
    expect(link_input).to_have_value("https://archive.example/rejected.torrent")
    expect(check).to_have_count(0)
    assert reads == ["GET"] * 5 and len(writes) == 3, (reads, writes)
    print("Issue #14: unexpected add responses reconciled by hash and check again only reads", flush=True)


def browser_recovery(page, base):
    torrent_hash = "b" * 40
    data = dict(hash=torrent_hash, name="<library>", state="stoppedUP", state_group="Stopped",
                save_path="/downloads", category="Music", progress=1, files=[], pieces_have=5, pieces_num=5)
    status = 200
    requests = []
    list_url = "**/api/torrents?*"
    detail_url = "**/api/torrents/" + torrent_hash + "**"

    def rows(route):
        route.fulfill(status=status, json=[data] if status == 200 else {"detail": "Test connection lost."})

    def detail(route):
        if route.request.method == "POST":
            requests.append(route.request.url)
            route.fulfill(json={"status": "ok", "outcome": "accepted"})
        else:
            route.fulfill(status=status, json=data if status == 200 else {"detail": "Test connection lost."})

    page.route(list_url, rows)
    page.route(detail_url, detail)
    page.goto(base)
    expect(page.get_by_role("link", name="<library>")).to_be_visible()
    timestamp = page.locator("#last-refresh").get_attribute("datetime")
    status = 503
    page.locator("#refresh-list").click()
    expect(page.locator("#instance-status")).to_contain_text("Test connection lost.")
    assert page.locator("#last-refresh").get_attribute("datetime") == timestamp
    expect(page.get_by_role("link", name="<library>")).to_be_visible()
    status = 200
    page.get_by_role("button", name="Add torrent", exact=True).click()
    source = page.get_by_label("Magnet link or torrent URL")
    source.fill("not-a-link")
    page.get_by_role("button", name="Add", exact=True).click()
    expect(page.locator("#add-feedback")).to_contain_text("valid magnet link")
    expect(source).to_have_value("not-a-link")
    page.get_by_role("button", name="Close", exact=True).click()
    page.goto(base + "/torrent-details.html?id=" + torrent_hash)
    check = page.get_by_role("button", name="Recheck", exact=True)
    notice = page.locator("[data-operation]")
    for pieces, expected in [(5, "All data is complete."), (2, "Data is incomplete.")]:
        check.click()
        expect(notice).to_contain_text("Recheck requested")
        expect(check).to_be_disabled()
        data.update(state="checkingResumeData", state_group="Checking")
        expect(notice).to_contain_text("Check pending")
        data.update(state="checkingDL")
        expect(notice).to_contain_text("Checking torrent data")
        page.reload()
        expect(notice).to_contain_text("Checking torrent data")
        data.update(state="stoppedDL", state_group="Stopped", pieces_have=pieces)
        expect(notice).to_contain_text(expected)
    assert len(requests) == 2
    check.click()
    expect(notice).to_contain_text("Recheck requested")
    status = 503
    expect(page.locator("[data-read]")).to_contain_text("Test connection lost.")
    expect(check).to_be_disabled()
    status = 200
    # Advance the page clock through the waiting window for an unobserved check.
    page.clock.install()
    page.clock.fast_forward(20000)
    page.locator("[data-refresh]").click()
    expect(notice).to_contain_text("outcome unconfirmed")
    assert len(requests) == 3
    status = 404
    page.locator("[data-refresh]").click()
    expect(page.locator("[data-read]")).to_contain_text("Test connection lost.")
    expect(check).to_be_disabled()
    page.unroute(list_url, rows)
    page.unroute(detail_url, detail)
    print("Recovery: stale list, queued and active checks, complete/incomplete, reload and missed transitions verified", flush=True)


def task_recovery(page, base):
    page.goto(base + "/tasks.html")
    expect(page.locator(".task-list li")).to_have_count(4)
    url = "**/api/tasks"
    writes = []

    def lose_first_response(route):
        if route.request.method != "POST":
            return route.continue_()
        writes.append(route.request.post_data_json["request_id"])
        if len(writes) == 1:
            assert route.fetch().ok
            return route.abort()
        return route.continue_()

    page.route(url, lose_first_response)
    title = page.locator("#task-form").get_by_label("Task title")
    title.fill("<recover>")
    page.get_by_role("button", name="Add task").click()
    expect(page.locator("#task-message")).to_contain_text("Service unavailable")
    expect(title).to_have_value("<recover>")
    expect(page.locator(".task-list li")).to_have_count(5)
    page.get_by_role("button", name="Add task").click()
    expect(page.locator("#task-message")).to_contain_text("Task added")
    expect(page.locator(".task-list li")).to_have_count(5)
    assert len(writes) == 2 and writes[0] == writes[1]
    change = "**/api/tasks/*"
    page.route(change, lambda route: route.fulfill(status=503, json={"detail": "Write failed."}))
    complete = page.get_by_role("button", name="Complete <recover>", exact=True)
    complete.click()
    expect(page.get_by_text("Write failed.")).to_be_visible()
    expect(complete).to_be_enabled()
    page.unroute(url, lose_first_response)
    page.unroute(change)


def selection_recovery(page, base):
    first, second = "a" * 40, "c" * 40
    data = {
        first: dict(hash=first, name="First torrent", state="checkingDL", state_group="Checking",
                    category="Music", progress=0.5, files=[], save_path="/first"),
        second: dict(hash=second, name="Second torrent", state="stoppedUP", state_group="Stopped",
                     category="Music", progress=1, files=[], save_path="/second", pieces_have=5, pieces_num=5),
    }

    def list_torrents(route):
        route.fulfill(json=[data[second], data[first]])

    page.route("**/api/torrents?*", list_torrents)
    def torrent_details(route):
        torrent_hash = route.request.url.split("?")[0].rsplit("/", 1)[-1]
        route.fulfill(json=data[torrent_hash])

    for torrent_hash in data:
        page.route("**/api/torrents/" + torrent_hash + "?*", torrent_details)

    # Hold the first detail read and deliver its result even after the browser aborts it.
    page.add_init_script("""
        const fetchDetail = window.fetch;
        window.fetch = (url, options) => {
            if (new URL(url, location.origin).pathname === '/api/torrents/' + 'a'.repeat(40) && !window.lateRead) {
                return new Promise(resolve => {
                    window.lateRead = { signal: options.signal, resolve };
                });
            }
            return fetchDetail(url, options);
        };
    """)
    page.clock.install()
    page.goto(base + "/?q=torrent&category=name%3AMusic&id=" + first)
    first_link = page.get_by_role("link", name=data[first]["name"])
    second_link = page.get_by_role("link", name=data[second]["name"])
    expect(first_link).to_have_attribute("aria-current", "true")
    page.wait_for_function("window.lateRead !== undefined")
    second_link.press("Enter")
    expect(second_link).to_be_focused()
    expect(page.locator("[data-path]")).to_have_text("/second")
    assert page.evaluate("window.lateRead.signal.aborted")
    page.evaluate("""async payload => {
        window.lateRead.resolve(new Response(JSON.stringify(payload)));
        await new Promise(resolve => setTimeout(resolve, 0));
    }""", data[first])
    expect(page.locator("[data-path]")).to_have_text("/second")
    expect(page.get_by_role("heading", name=data[first]["name"])).to_have_count(0)
    expect(page).to_have_url(base + "/?q=torrent&category=name%3AMusic&id=" + second)

    first_link.click()
    notice = page.locator("[data-operation]")
    expect(notice).to_contain_text("Checking torrent data")
    second_link.click()
    expect(page.locator("[data-path]")).to_have_text("/second")
    previous_reads = []

    def record_read(request):
        if "/api/torrents/" + first in request.url:
            previous_reads.append(request.url)

    page.on("request", record_read)
    page.clock.run_for(2500)
    assert not previous_reads, previous_reads
    first_link.click()
    expect(notice).to_contain_text("Checking torrent data")

    page.set_viewport_size({"width": 390, "height": 850})
    # Wait for Vue to close the inspector before advancing the poll timer.
    expect(page.locator("aside[data-torrent-details][hidden]")).to_have_count(1)
    previous_reads.clear()
    page.clock.run_for(2500)
    assert not previous_reads, previous_reads
    data[first].update(state="stoppedUP", state_group="Stopped", pieces_have=5, pieces_num=5)
    page.set_viewport_size({"width": 1200, "height": 850})
    expect(notice).to_contain_text("All data is complete.")
    print("Recovery: late selection response discarded, mobile polling stops, tracked check resumes", flush=True)
