"""Run the seven browser workflows against a new, disposable qBittorrent profile."""
import argparse
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
import re
import shutil
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading

import requests
import yaml
from playwright.sync_api import expect, sync_playwright

from live_profile import disposable_client, fixture, free_port, until
from browser_add import check_add_dialog, check_category_removal_focus, live_upload
from browser_logs import check_logs
from browser_sort import check_search_sort
from browser_bulk import live_bulk, restart_bulk, selection
from browser_recovery import (add_recovery, browser_recovery, location_browser, selection_recovery,
                              task_recovery, transfer_controls)
from browser_preferences import (check_appearance_and_navigation, check_language, check_mockup_alignment,
                                 check_pagination, check_torrent_statuses)


@contextmanager
def fixture_server(content):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "application/x-bittorrent")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/album.torrent"
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


@contextmanager
def service(root, qbt_port, password, api_port, *, logs=False):
    path = root / "service.yaml"
    path.write_text(yaml.safe_dump({"instances": [{"name": "Test studio", "type": "QBITTORRENT",
        "host": "http://127.0.0.1", "port": qbt_port, "username": "admin", "password": password, "timeout": 1}]}))
    env = {**os.environ, "TWM_CONFIG": str(path), "TWM_TASK_DB": str(root / "tasks.db"),
           "TWM_LOG_DIR": str(root / "logs"), "TWM_LOG_LEVEL": "INFO",
           "TWM_LOG_FILE_ENABLED": str(logs), "TWM_LOG_VIEWER_ENABLED": str(logs)}
    base = f"http://127.0.0.1:{api_port}"
    process = subprocess.Popen([sys.executable, "-m", "uvicorn", "src.main:app", "--port", str(api_port),
                                "--no-access-log", "--log-level", "warning"], env=env,
                               cwd=Path(__file__).resolve().parents[1])

    def ready():
        if process.poll() is not None:
            raise RuntimeError("Test service stopped")
        try:
            return requests.get(base + "/api/ping", timeout=0.5).ok
        except requests.ConnectionError:
            return False

    try:
        until(ready)
        yield base
    finally:
        process.terminate()
        process.wait(timeout=10)


def add(page, source, category=None):
    page.get_by_role("button", name="Add torrent", exact=True).click()
    page.get_by_label("Magnet link or torrent URL").fill(source)
    if category:
        page.locator("#add-category").select_option(category)
    page.get_by_role("button", name="Add", exact=True).click()


def saved_tasks(page, base):
    page.goto(base + "/tasks.html")
    form = page.locator("#task-form")
    for category in ["Files", "Movies", "TV Series", "Music"]:
        title = "<test> " + category
        form.get_by_label("Task title").fill(title)
        form.get_by_label("Category", exact=True).select_option(category)
        form.get_by_role("button", name="Add task").click()
        page.get_by_role("button", name="Complete " + title, exact=True).click()
        expect(page.get_by_text(category + " · Completed", exact=True)).to_be_visible()
    page.reload()
    expect(page.get_by_text(" · Completed", exact=False)).to_have_count(4)


def manage_task(page):
    rows = page.locator(".task-list > li")
    initial_count = rows.count()
    first = "magnet:?xt=urn:btih:" + "a" * 40
    second = "magnet:?xt=urn:btih:" + "b" * 40 + "&dn=" + "name" * 90
    third = "magnet:?xt=urn:btih:" + "c" * 40
    page.locator("#task-form").get_by_label("Task title").fill("Weeknight queue")
    page.get_by_text("Description and magnet links", exact=True).click()
    page.locator("#task-form").get_by_label("Description").fill("Films to review")
    page.locator("#task-form").get_by_label("Magnet links").fill(first + "\n" + second)
    page.get_by_role("button", name="Add task").click()
    expect(page.get_by_role("link", name=second, exact=True)).to_have_attribute("href", second)
    check_layout(page)

    page.get_by_role("button", name="Edit Weeknight queue").click()
    dialog = page.get_by_role("dialog", name="Edit media task")
    expect(dialog.get_by_label("Magnet links")).to_have_value(first + "\n" + second)
    dialog.get_by_label("Task title").fill("Weekend queue")
    dialog.get_by_label("Category").select_option("Movies")
    dialog.get_by_label("Description").fill("<updated>\nKeep this note.")
    dialog.get_by_label("Magnet links").fill("invalid")
    dialog.get_by_role("button", name="Save changes").click()
    expect(dialog.get_by_role("status")).to_contain_text("Enter a valid magnet link.")
    expect(dialog.get_by_label("Task title")).to_have_value("Weekend queue")
    expect(dialog.get_by_label("Magnet links")).to_have_value("invalid")
    dialog.get_by_label("Magnet links").fill(third)
    dialog.get_by_role("button", name="Save changes").click()
    expect(dialog).to_be_hidden()
    page.reload()
    expect(page.get_by_role("link", name=third, exact=True)).to_be_visible()
    expect(page.get_by_text("<updated>", exact=False)).to_be_visible()
    expect(page.get_by_role("link", name=first, exact=True)).to_have_count(0)
    page.get_by_role("button", name="Complete Weekend queue").click()
    task = rows.filter(has=page.get_by_text("Weekend queue", exact=True))
    expect(task.get_by_text("Movies · Completed", exact=True)).to_be_visible()

    delete = page.get_by_role("button", name="Delete Weekend queue")
    page.once("dialog", lambda confirmation: confirmation.dismiss())
    delete.click()
    expect(delete).to_be_visible()
    page.once("dialog", lambda confirmation: confirmation.accept())
    delete.click()
    expect(page.locator("#task-message")).to_have_text("Task deleted.")
    expect(page.get_by_role("link", name=third, exact=True)).to_have_count(0)
    page.reload()
    expect(rows).to_have_count(initial_count)
    expect(page.get_by_text("Weekend queue", exact=True)).to_have_count(0)
    print("Issue #3: create, edit, reject invalid links, retain input, complete and delete with qBittorrent offline", flush=True)


def check_layout(page):
    for width in [320, 390, 864, 865, 1024, 1025, 1200]:
        page.set_viewport_size({"width": width, "height": 850})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"Overflow at {width}px"


def live_torrents(page, base, root, client):
    page.goto(base)
    expect(page.get_by_text("No torrents to display.")).to_be_visible()
    expect(page.locator("#instance-status")).to_contain_text("Test studio · Connected")
    source, torrent_hash = fixture("Studio Album", root / "downloads", blocks=80)
    client.app_set_preferences({"save_path": str(root / "downloads"), "torrent_content_layout": "Original"})
    with fixture_server(source) as url:
        add(page, url)
        expect(page.locator("#add-feedback")).to_contain_text("accepted")
        page.get_by_role("button", name="Close", exact=True).click()
        until(lambda: client.torrents_info(torrent_hashes=torrent_hash))
    page.locator("#refresh-list").click()
    link = page.get_by_role("link", name="Studio Album", exact=True)
    expect(link).to_be_visible()
    expect(page.get_by_role("heading", name="Studio Album")).to_be_visible()
    listed = requests.get(base + "/api/torrents", params={"client_name": "Test studio"}, timeout=5).json()[0]
    original = client.torrents_info(torrent_hashes=torrent_hash)[0]
    assert listed["hash"] == torrent_hash
    for key in ("added_on", "total_size"):
        assert listed[key] == original[key] and listed[key] > 0, key
    until(lambda: not client.torrents_info(torrent_hashes=torrent_hash)[0].state.startswith("checking"))
    if client.torrents_info(torrent_hashes=torrent_hash)[0].progress != 1:
        client.torrents_recheck(torrent_hash)
    try:
        until(lambda: client.torrents_info(torrent_hashes=torrent_hash)[0].progress == 1)
    except AssertionError:
        selected = client.torrents_info(torrent_hashes=torrent_hash)[0]
        print({k: selected.get(k) for k in ("state", "progress", "save_path", "content_path", "download_path")})
        print("Synthetic files:", list((root / "downloads").rglob("*")))
        print("Related client events:", [entry.message for entry in client.log_main() if "Studio Album" in entry.message])
        raise
    print("UC-01, UC-03: connected, empty instance and local torrent URL verified", flush=True)

    # A distinct private fixture supplies a magnet hash, with no public tracker or peers.
    _, magnet_hash = fixture("Magnet Item", root / "other")
    magnet = "magnet:?xt=urn:btih:" + magnet_hash + "&dn=Magnet+Item"
    add_route = "**/api/torrents/add?*"
    writes = []

    def replace_add_response(route):
        writes.append(route.request.method)
        accepted = route.fetch(max_redirects=0)
        assert accepted.ok, accepted.text()
        until(lambda: client.torrents_info(torrent_hashes=magnet_hash))
        route.fulfill(status=200, content_type="text/html", body="<html>Unexpected response</html>")

    page.route(add_route, replace_add_response)
    client.torrents_create_category("Magnet test")
    add(page, magnet, category="Magnet test")
    expect(page.locator("#add-feedback")).to_have_text("Torrent added to the instance.")
    assert writes == ["POST"], writes
    assert client.torrents_info(torrent_hashes=magnet_hash)[0].category == "Magnet test"
    page.unroute(add_route, replace_add_response)
    page.get_by_role("button", name="Close", exact=True).click()
    metadata_view = requests.get(base + "/api/torrents/" + magnet_hash, params={"client_name": "Test studio"}, timeout=5)
    assert metadata_view.ok, metadata_view.text
    expect(page.get_by_role("link", name="Magnet Item", exact=True)).to_be_visible()
    search = page.get_by_label("Search by name")
    search.fill("studio")
    add(page, magnet)
    expect(page.locator("#add-feedback")).to_contain_text("already")
    expect(page.get_by_label("Magnet link or torrent URL")).to_have_value(magnet)
    expect(page.get_by_role("link", name="Open torrent")).to_have_attribute(
        "href", re.compile(r"/torrent-details\.html\?q=studio&id=" + magnet_hash))
    page.get_by_role("button", name="Close", exact=True).click()

    page.get_by_label("Search by name").fill("sTuDio")
    page.get_by_role("button", name="Filters", exact=True).click()
    page.locator("#category").select_option("none")
    page.get_by_role("button", name="Errors", exact=True).click()
    expect(page.get_by_text("No torrents match these filters.")).to_be_visible()
    page.get_by_role("button", name="Errors", exact=True).click()
    expect(link).to_be_visible()
    link.focus()
    link.press("Enter")
    expect(link).to_be_focused()
    check_layout(page)
    page.set_viewport_size({"width": 390, "height": 850})
    link.click()
    expect(page.get_by_role("heading", name="Studio Album")).to_be_visible()
    page.get_by_role("link", name="← Torrents").click()
    expect(page.get_by_label("Search by name")).to_have_value("sTuDio")
    page.set_viewport_size({"width": 1200, "height": 850})
    print("UC-02: search, filters, desktop selection and phone round trip verified", flush=True)

    file = page.get_by_role("button", name="Rename file Studio Album/disc/sample.txt", exact=True)
    file.click()
    page.get_by_label("Proposed name").fill("track.txt")
    page.get_by_role("button", name="Cancel", exact=True).click()
    expect(file).to_be_focused()
    file.click()
    page.get_by_label("Proposed name").fill("track.txt")
    page.get_by_role("button", name="Rename", exact=True).click()
    until(lambda: client.torrents_files(torrent_hash)[0].name.endswith("/track.txt"))
    page.locator("[data-refresh]").click()
    folder = page.get_by_role("button", name="Rename folder Studio Album/disc", exact=True)
    folder.click()
    page.get_by_label("Proposed name").fill("volume")
    page.get_by_role("button", name="Rename", exact=True).click()
    until(lambda: client.torrents_files(torrent_hash)[0].name == "Studio Album/volume/track.txt")
    page.locator("[data-refresh]").click()
    expect(page.get_by_role("button", name="Rename file Studio Album/volume/track.txt")).to_be_visible()
    page.get_by_role("button", name="Recheck", exact=True).click()
    expect(page.locator("[data-operation]")).to_contain_text(re.compile("check|Check"))
    until(lambda: client.torrents_info(torrent_hashes=torrent_hash)[0].state in {"stalledUP", "uploading"})
    assert (root / "downloads" / "Studio Album" / "volume" / "track.txt").is_file()
    print("UC-04, UC-06: renamed file and nested folder are available for seeding", flush=True)

    # Use a stopped torrent with missing data at its old location and complete data at its new location.
    target = root / "existing"
    empty = root / "empty"
    empty.mkdir(exist_ok=True)
    other, selected = fixture("Reuse", target)
    client.torrents_add(torrent_files=other, save_path=str(empty), is_stopped=True,
                        content_layout="Original")
    until(lambda: client.torrents_info(torrent_hashes=selected) and
          client.torrents_info(torrent_hashes=selected)[0].state == "stoppedDL")
    page.goto(base + "/torrent-details.html?id=" + selected)
    page.get_by_role("button", name="Change save location and recheck", exact=True).click()
    page.get_by_role("button", name="Browse…").click()
    browser = page.get_by_role("dialog", name="Browse save locations")
    browser.get_by_role("button", name=root.name, exact=True).click()
    browser.get_by_role("button", name="existing", exact=True).click()
    browser.get_by_role("button", name="Reuse", exact=True).click()
    browser.get_by_role("button", name="disc", exact=True).click()
    expect(browser.get_by_text("sample.txt", exact=True)).to_be_visible()
    browser.get_by_role("button", name="existing", exact=True).click()
    browser.get_by_role("button", name="Select this folder").click()
    expect(page.get_by_label("New save path")).to_have_value(target.as_posix())
    assert Path(client.torrents_info(torrent_hashes=selected)[0].save_path) == empty
    page.get_by_role("button", name="Confirm and recheck", exact=True).click()
    until(lambda: Path(client.torrents_info(torrent_hashes=selected)[0].save_path) == target)
    until(lambda: client.torrents_info(torrent_hashes=selected)[0].state == "stoppedUP"
          and client.torrents_info(torrent_hashes=selected)[0].progress == 1)
    page.reload()
    expect(page.locator("[data-path]")).to_contain_text("existing")
    check_layout(page)
    print("UC-05: existing content rechecked at the new path and stopped state preserved", flush=True)


def location_cases(base, root, client):
    for case in ["partial", "missing", "nested"]:
        name = "Fixture-" + case
        target = root / case
        source, torrent_hash = fixture(name, root / "source", blocks=40)
        sample = root / "source" / name / "disc" / "sample.txt"
        if case == "partial":
            destination = target / name / "disc" / "sample.txt"
            destination.parent.mkdir(parents=True)
            destination.write_bytes(sample.read_bytes()[:262144])
        elif case == "nested":
            (target / "extra").mkdir(parents=True)
            shutil.copytree(sample.parent.parent, target / "extra" / name)
        client.torrents_add(torrent_files=source, is_stopped=case != "partial",
                            save_path=str(root / "empty"), use_auto_torrent_management=case == "partial",
                            content_layout="Original")

        def current():
            rows = client.torrents_info(torrent_hashes=torrent_hash)
            return rows[0] if rows else None

        until(lambda: current() and current().state in {"stoppedDL", "stalledDL", "downloading"})
        before = current()
        url = base + "/api/torrents/" + torrent_hash
        query = {"client_name": "Test studio"}
        if case == "partial":
            assert before.auto_tmm
            invalid = root / "regular-file"
            invalid.write_bytes(b"fixture")
            rejected = requests.post(url + "/location", params=query, timeout=10,
                                     json={"current_path": before.save_path, "location": str(invalid)})
            assert rejected.status_code == 409
        result = requests.post(url + "/location", params=query, timeout=10,
                               json={"current_path": before.save_path, "location": str(target)})
        assert result.ok, result.text
        until(lambda: Path(current().save_path) == target)
        assert target.is_dir()
        if case == "partial":
            until(lambda: 0 < current().progress < 1 and current().state in {"stalledDL", "downloading"})
            assert not current().auto_tmm
        else:
            until(lambda: current().progress == 0 and current().state == "stoppedDL")
        data = requests.get(url, params=query, timeout=5).json()
        assert data["pieces_have"] < data["pieces_num"]
    print("Location cases: rejected, partial, missing and incorrectly nested data; automatic and running state verified", flush=True)


def live_transfer_controls(page, base, root, client):
    for width, name in [(1200, "Removal desktop"), (390, "Removal mobile")]:
        save_path = root / "removal"
        source, torrent_hash = fixture(name, save_path, blocks=40)
        sample = save_path / name / "disc" / "sample.txt"
        contents = sample.read_bytes()
        client.torrents_add(torrent_files=source, save_path=str(save_path), content_layout="Original",
                            is_stopped=False, is_skip_checking=True)
        until(lambda: any(t.progress == 1 and t.state in {"stalledUP", "uploading"}
                          for t in client.torrents_info(torrent_hashes=torrent_hash)))
        page.set_viewport_size({"width": width, "height": 850})
        page.goto(base)
        page.get_by_role("link", name=name, exact=True).click()
        stop = page.get_by_role("button", name="Stop", exact=True)
        stop.click()
        expect(page.locator(".detail-state-row .torrent-state")).to_have_attribute("data-group", "Stopped")
        if width == 1200:
            row = page.locator(f'[data-hash="{torrent_hash}"]')
            expect(row.locator(".torrent-state")).to_have_attribute("data-group", "Stopped")
        opener = page.get_by_role("button", name="Remove torrent", exact=True)
        opener.click()
        dialog = page.get_by_role("dialog", name="Remove torrent?")
        expect(dialog.get_by_text(name, exact=False)).to_be_visible()
        dialog.get_by_role("button", name="Cancel", exact=True).click()
        expect(opener).to_be_focused()
        assert client.torrents_info(torrent_hashes=torrent_hash)[0].state == "stoppedUP"
        opener.click()
        dialog.get_by_role("button", name="Remove torrent", exact=True).click()
        expect(dialog).to_be_hidden()
        if width == 390:
            expect(page).to_have_url(base + "/")
            expect(page.get_by_role("link", name="Studio Album", exact=True)).to_be_visible()
        expect(page.get_by_role("link", name=name, exact=True)).to_have_count(0)
        assert not client.torrents_info(torrent_hashes=torrent_hash)
        assert sample.read_bytes() == contents
    page.set_viewport_size({"width": 1200, "height": 850})
    print("Issue #2: real qBittorrent stop, cancelled and confirmed removal, and identical file bytes on desktop and phone", flush=True)


def run(client_path, browser_channel):
    with disposable_client(client_path) as (root, client, qport, password), sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=browser_channel)
        page = browser.new_page(viewport={"width": 1200, "height": 850})
        page.set_default_timeout(12000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        port = free_port()
        with service(root, qport, password, port) as base:
            assert requests.get(base + "/api/version", timeout=2).ok
            live_torrents(page, base, root, client)
            live_upload(page, base, client, client_path)
            live_transfer_controls(page, base, root, client)
            location_cases(base, root, client)
            live_bulk(browser, base, root, client)
            saved_tasks(page, base)
            recovery_page = browser.new_page()
            browser_recovery(recovery_page, base)
            recovery_page.close()
            selection_page = browser.new_page()
            selection_page.on("pageerror", lambda error: errors.append(str(error)))
            selection_recovery(selection_page, base)
            selection_page.close()
            task_recovery(page, base)
        restart_bulk(service, root, client, qport, password, port)
        # Restart the service with the same database and an unreachable client.
        with service(root, free_port(), password, port) as base:
            page.goto(base)
            expect(page.get_by_text("Could not load torrents.")).to_be_visible()
            page.get_by_role("link", name="Media tasks", exact=True).click()
            expect(page.get_by_text(" · Completed", exact=False)).to_have_count(4)
            check_layout(page)
            manage_task(page)
            print("UC-07: all categories persisted across reload, restart and client outage", flush=True)
        browser.close()
        assert not errors, errors


def check_header_version(page, base):
    repository = "https://github.com/damiano-cacchiarelli/torrent-web-manager"
    deployed_version = requests.get(base + "/api/version", timeout=2).json()["version"]
    header = page.locator(".app-header")
    link = header.get_by_role("link", name=re.compile("GitHub"))
    sidebar = page.locator(".app-sidebar")
    for width in [1200, 320]:
        page.set_viewport_size({"width": width, "height": 850})
        for path in ["/", "/torrent-details.html?id=" + "a" * 40, "/tasks.html", "/settings.html"]:
            page.goto(base + path)
            expect(link).to_have_text(deployed_version)
            expect(link).to_have_attribute("href", repository)
            expect(header.get_by_role("combobox")).to_have_count(0)
            previous = (sidebar.get_by_role("button", name="Menu") if width == 320
                        else sidebar.get_by_role("link", name="Settings"))
            previous.press("Tab")
            expect(link).to_be_focused()
            bounds = link.bounding_box()
            gutter = header.locator(".app-header-content").evaluate(
                "(element) => parseFloat(getComputedStyle(element).paddingRight)"
            )
            assert abs(bounds["x"] + bounds["width"] - (width - gutter)) <= 1
            if width == 320:
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    version_route = "**/api/version"
    page.route(version_route, lambda route: route.fulfill(json={"version": "0.2.0-beta.2"}))
    page.reload()
    expect(link).to_have_text("0.2.0-beta.2")
    page.unroute(version_route)

    page.route(version_route, lambda route: route.fulfill(status=503, json={"detail": "Unavailable"}))
    with page.expect_response(version_route):
        page.reload()
    expect(link).to_have_text("GitHub")
    expect(link).to_have_attribute("href", repository)
    print("Issue #11: running version and GitHub link verified on all pages, including beta and offline fallback", flush=True)


def run_offline(browser_channel):
    with TemporaryDirectory(prefix="twm-browser-") as directory, sync_playwright() as playwright:
        with service(Path(directory), free_port(), "offline", free_port(), logs=True) as base:
            with playwright.chromium.launch(channel=browser_channel) as browser:
                check_logs(browser, base)
        with service(Path(directory), free_port(), "offline", free_port()) as base:
            assert requests.get(base + "/logs.html", timeout=2).status_code == 404
            browser = playwright.chromium.launch(channel=browser_channel)
            context = browser.new_context(viewport={"width": 1200, "height": 850})
            recovery_page = context.new_page()
            task_page = context.new_page()
            selection_page = context.new_page()
            version_page = context.new_page()
            errors = []
            for page in [recovery_page, task_page, selection_page, version_page]:
                page.on("pageerror", lambda error: errors.append(str(error)))
            for check in [check_pagination, check_language, check_appearance_and_navigation, check_mockup_alignment,
                          add_recovery, check_add_dialog, location_browser, transfer_controls]:
                page = context.new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))
                check(page, base)
                page.close()
            with browser.new_context(has_touch=True) as touch_context:
                sort_page = touch_context.new_page()
                sort_page.on("pageerror", lambda error: errors.append(str(error)))
                check_search_sort(sort_page, base)
                sort_page.close()
            with browser.new_context(has_touch=True, is_mobile=True, viewport={"width": 320, "height": 640}) as touch_context:
                category_page = touch_context.new_page()
                category_page.on("pageerror", lambda error: errors.append(str(error)))
                check_category_removal_focus(category_page, base)
            with browser.new_context(has_touch=True) as touch_context:
                status_page = touch_context.new_page()
                status_page.on("pageerror", lambda error: errors.append(str(error)))
                check_torrent_statuses(status_page, base)
            with browser.new_context(has_touch=True) as bulk_context:
                bulk_page = bulk_context.new_page()
                bulk_page.on("pageerror", lambda error: errors.append(str(error)))
                selection(bulk_page, base)
            check_header_version(version_page, base)
            browser_recovery(recovery_page, base)
            selection_recovery(selection_page, base)
            saved_tasks(task_page, base)
            manage_task(task_page)
            task_recovery(task_page, base)
            browser.close()
            assert not errors, errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("qbittorrent", nargs="?", help="Path to the qBittorrent 5.1.2 executable")
    parser.add_argument("--offline", action="store_true", help="Run recovery and media tasks with qBittorrent offline")
    parser.add_argument("--browser", default="chrome", help="Installed Chromium browser channel")
    args = parser.parse_args()
    if args.offline:
        run_offline(args.browser)
    elif args.qbittorrent:
        run(args.qbittorrent, args.browser)
    else:
        parser.error("provide a qBittorrent executable or use --offline")
