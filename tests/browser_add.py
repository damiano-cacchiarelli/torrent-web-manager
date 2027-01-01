"""Verify the vertical add dialog, mixed outcomes and read-only recovery."""

import hashlib
from pathlib import Path

from playwright.sync_api import expect

from live_profile import bencode, disposable_client, free_port, until


def check_add_dialog(page, base):
    a, b = "a" * 40, "b" * 40
    magnet = "magnet:?xt=urn:btih:" + a
    rows = []
    requests = []
    categories_available = True
    file_reply = {"status": 504, "json": {"detail": "qBittorrent timed out. Refresh to check the current state."}}

    def row(hash, name):
        return dict(hash=hash, name=name, category="Empty category", state="stoppedDL",
                    state_group="Stopped", progress=0)

    def categories(route):
        if categories_available:
            route.fulfill(json=["Empty category"])
        else:
            route.fulfill(status=503, json={"detail": "Unavailable."})

    def link(route):
        requests.append(("link", route.request.post_data_json))
        rows.append(row(a, "Added magnet"))
        route.fulfill(json={"status": "ok", "outcome": "accepted", "hash": a})

    def upload(route):
        path = route.request.url.split("?")[0].rsplit("/", 1)[-1]
        requests.append((path, route.request.post_data_buffer))
        if path == "inspect-file":
            route.fulfill(json={"hashes": [b]})
        else:
            route.fulfill(**file_reply)

    page.route("**/api/torrents?*", lambda route: route.fulfill(json=rows))
    page.route("**/api/torrents/categories?*", categories)
    page.route("**/api/torrents/add?*", link)
    page.route("**/api/torrents/inspect-file", upload)
    page.route("**/api/torrents/add-file?*", upload)
    page.set_viewport_size({"width": 320, "height": 640})
    page.goto(base)
    opener = page.get_by_role("button", name="Add torrent", exact=True)
    dialog = page.get_by_role("dialog", name="Add torrent")
    textarea = dialog.get_by_label("Magnet link or torrent URL")
    category = dialog.get_by_role("combobox", name="Category")
    add = dialog.get_by_role("button", name="Add 4")
    picker = dialog.locator("input[type=file]")
    opener.click()
    expect(textarea).to_be_focused()
    expect(dialog.get_by_role("button", name="Add", exact=True)).to_be_disabled()
    picker.set_input_files({"name": "cancelled.torrent", "mimeType": "application/x-bittorrent", "buffer": b"data"})
    page.keyboard.press("Escape")
    expect(opener).to_be_focused()
    assert not requests

    opener.click()
    textarea.fill(magnet)
    textarea.press("End")
    textarea.press("Enter")
    expect(textarea).to_have_value(magnet + "\n")
    textarea.fill(f"  {magnet}\n\n{magnet}\ninvalid")
    for filename in ["previous.torrent", "selected.torrent"]:
        picker.set_input_files({"name": filename, "mimeType": "application/x-bittorrent", "buffer": b"data"})
    expect(dialog.get_by_text("selected.torrent", exact=False)).to_be_visible()
    expect(dialog.get_by_text("previous.torrent", exact=False)).to_have_count(0)
    category.select_option("Empty category")
    page.evaluate("document.documentElement.dataset.mode = 'dark'")
    assert dialog.evaluate("(el) => el.scrollWidth <= el.clientWidth && el.offsetHeight <= innerHeight")
    assert textarea.bounding_box()["y"] < dialog.get_by_role("button", name="Replace .torrent file").bounding_box()["y"]
    add.click()
    expect(dialog.get_by_text("Line 4", exact=True)).to_be_visible()
    expect(dialog.get_by_text("Repeated in this submission", exact=True)).to_be_visible()
    expect(dialog.get_by_text("Addition unconfirmed", exact=True)).to_be_visible()
    expect(textarea).to_have_value("invalid")
    expect(category).to_have_value("Empty category")
    assert [kind for kind, _ in requests] == ["link", "inspect-file", "add-file"]
    assert requests[0][1] == {"magnet": magnet, "category": "Empty category"}
    assert b"selected.torrent" in requests[2][1] and b"Empty category" in requests[2][1]

    rows.append(row(b, "Recovered file"))
    dialog.get_by_role("button", name="Check again").click()
    expect(dialog.get_by_text("Recovered file", exact=True)).to_be_visible()
    expect(dialog.get_by_role("link", name="Open torrent")).to_have_count(2)
    assert len(requests) == 3
    dialog.get_by_role("button", name="Close", exact=True).click()
    page.get_by_role("button", name="Filters", exact=True).click()
    page.locator("#category").select_option("name:Empty category")
    expect(page.get_by_role("link", name="Added magnet", exact=True)).to_be_visible()
    expect(page.get_by_role("link", name="Recovered file", exact=True)).to_be_visible()

    categories_available = False
    page.evaluate("localStorage.setItem('torrent-web-manager.language', 'it')")
    page.reload()
    page.locator("#open-add").click()
    expect(page.locator("#add-category-status")).to_contain_text("Non è stato possibile")
    expect(page.get_by_role("dialog", name="Aggiungi torrent")).to_be_visible()
    expect(page.locator("#add-dialog select")).to_have_value("")
    page.locator("#add-dialog textarea").fill(magnet)
    expect(page.locator("#add-dialog button[type=submit]")).to_be_enabled()
    page.evaluate("localStorage.removeItem('torrent-web-manager.language')")
    print("S36–S38: vertical dialog, batch and file results, category filter, and read-only recovery", flush=True)


def check_category_removal_focus(page, base):
    categories = [{"name": "Temporary", "count": 0, "has_subcategories": False}]

    def remove_category(route):
        assert route.request.post_data_json == {"name": "Temporary", "expected_count": 0}
        categories.clear()
        route.fulfill(json={"status": "ok", "outcome": "confirmed"})

    page.route("**/api/torrents/categories/details?*", lambda route: route.fulfill(json=categories))
    page.route("**/api/torrents/categories/remove?*", remove_category)
    page.goto(base + "/settings.html")
    field = page.get_by_label("New category name")
    remove = page.get_by_role("button", name="Remove category “Temporary”")
    dialog = page.get_by_role("dialog")
    cancel = dialog.get_by_role("button", name="Cancel")
    expect(remove).to_be_enabled()
    # Model touch browsers that leave focus on the input when a button is tapped.
    remove.evaluate("button => button.addEventListener('pointerdown', event => event.preventDefault())")
    field.fill("Draft category")
    field.focus()
    field.evaluate("""field => {
        window.categoryInputFocused = false;
        field.addEventListener('focus', () => { window.categoryInputFocused = true; });
    }""")
    remove.tap()
    expect(cancel).to_be_focused()
    cancel.tap()
    expect(remove).to_be_focused()
    remove.tap()
    dialog.get_by_role("button", name="Remove category", exact=True).tap()
    expect(dialog).to_be_hidden()
    expect(remove).to_have_count(0)
    expect(page.get_by_role("heading", name="Torrent categories")).to_be_focused()
    assert not page.evaluate("window.categoryInputFocused")
    expect(field).to_have_value("Draft category")
    page.keyboard.press("Tab")
    expect(field).to_be_focused()
    print("S37: category removal preserves the draft and keeps focus out of the text field on touch", flush=True)


def live_upload(page, base, client, client_path):
    with disposable_client(client_path) as (root, seeder, _, _):
        seed_port = free_port()
        seeder.app_set_preferences({"listen_port": seed_port})
        verify_seeded_upload(page, base, client, seeder, root / "downloads", seed_port)


def verify_seeded_upload(page, base, client, seeder, seed_dir, seed_port):
    name = "Local upload.txt"
    data = b"Local torrent upload test\n" * 32768
    piece_size = 16384
    pieces = b"".join(hashlib.sha1(data[i:i + piece_size]).digest() for i in range(0, len(data), piece_size))
    info = {b"name": name.encode(), b"length": len(data), b"piece length": piece_size, b"pieces": pieces}
    torrent_hash = hashlib.sha1(bencode(info)).hexdigest()
    metadata = bencode({b"info": info})
    destination = Path(client.app_preferences().save_path) / name
    assert not destination.exists()
    (seed_dir / name).write_bytes(data)
    seeder.torrents_add(torrent_files=metadata, save_path=seed_dir.as_posix())
    until(lambda: any(t.progress == 1 for t in seeder.torrents_info(torrent_hashes=torrent_hash)))
    page.set_viewport_size({"width": 1200, "height": 850})
    page.goto(base + "/settings.html")
    category_input = page.get_by_label("New category name")
    category_input.fill("Upload test")
    page.get_by_role("button", name="Add category", exact=True).click()
    progress = page.locator("#category-settings-feedback")
    expect(progress).to_contain_text("added")
    assert "Upload test" in client.torrents_categories()
    category_input.fill("Upload test")
    page.get_by_role("button", name="Add category", exact=True).click()
    expect(progress).to_contain_text("already exists")
    expect(category_input).to_have_value("Upload test")
    page.set_viewport_size({"width": 390, "height": 740})
    page.goto(base)
    page.get_by_role("button", name="Add torrent", exact=True).click()
    dialog = page.get_by_role("dialog", name="Add torrent")
    dialog.get_by_role("combobox", name="Category").select_option("Upload test")
    dialog.locator("input[type=file]").set_input_files({
        "name": "local.torrent", "mimeType": "application/x-bittorrent", "buffer": metadata,
    })
    dialog.get_by_role("button", name="Add", exact=True).click()
    until(lambda: client.torrents_info(torrent_hashes=torrent_hash))
    check = dialog.get_by_role("button", name="Check again")
    if check.is_visible():
        check.click()
    expect(dialog.get_by_role("link", name="Open torrent")).to_be_visible()
    dialog.get_by_role("button", name="Close", exact=True).click()
    assert client.torrents_info(torrent_hashes=torrent_hash)[0].progress == 0
    client.torrents_add_peers(peers=f"127.0.0.1:{seed_port}", torrent_hashes=torrent_hash)
    until(lambda: client.torrents_info(torrent_hashes=torrent_hash)[0].progress == 1)
    assert destination.read_bytes() == data
    assert client.torrents_info(torrent_hashes=torrent_hash)[0].category == "Upload test"
    page.set_viewport_size({"width": 320, "height": 640})
    page.emulate_media(color_scheme="dark")
    page.goto(base + "/settings.html")
    remove = page.get_by_role("button", name="Remove category “Upload test”")
    remove.click()
    confirmation = page.get_by_role("dialog")
    expect(confirmation).to_contain_text("Affected torrents (1)")
    expect(confirmation.get_by_role("button", name="Cancel")).to_be_focused()
    assert confirmation.evaluate("(el) => el.scrollWidth <= el.clientWidth")
    assert remove.bounding_box()["width"] >= 44
    page.keyboard.press("Escape")
    expect(remove).to_be_focused()
    assert "Upload test" in client.torrents_categories()
    remove.click()
    confirmation.get_by_role("button", name="Remove category", exact=True).click()
    expect(progress).to_contain_text("removed")
    expect(remove).to_have_count(0)
    expect(page.get_by_role("heading", name="Torrent categories")).to_be_focused()
    assert not client.torrents_info(torrent_hashes=torrent_hash)[0].category
    assert destination.read_bytes() == data
    page.goto(base)
    page.get_by_role("button", name="Add torrent", exact=True).click()
    expect(dialog.locator("#add-category-status")).to_be_empty()
    expect(dialog.get_by_role("option", name="Upload test")).to_have_count(0)
    page.emulate_media(color_scheme=None)
    client.torrents_delete(torrent_hashes=torrent_hash, delete_files=True)
    print("S37 and S38: category creation and removal, upload and complete download from a controlled seed", flush=True)
