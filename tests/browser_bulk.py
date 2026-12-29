"""Issue #38. Exercise the built UI with synthetic rows and a disposable client."""
import requests
from playwright.sync_api import expect

from browser_preferences import mock_torrents
from live_profile import fixture, until


def phone_actions(page, labels):
    title = page.locator(".dashboard-heading h1").bounding_box()
    heading = page.locator(".list-summary h2").bounding_box()
    for selector, label in zip(["#refresh-list", "#bulk-operations", "#bulk-select"], labels):
        button = page.locator(selector)
        expect(button).to_have_accessible_name(label)
        expect(button.locator("svg")).to_be_visible()
        box = button.bounding_box()
        assert box["width"] == box["height"] == 44
        anchor = heading if selector == "#bulk-select" else title
        assert box["x"] >= anchor["x"] + anchor["width"]
        assert box["y"] <= anchor["y"] + anchor["height"] / 2 <= box["y"] + box["height"]
    assert page.locator("#open-add").bounding_box()["y"] >= title["y"] + title["height"]


def selection(page, base):
    rows = mock_torrents(page)
    def preview(route):
        body = route.request.post_data_json
        items = [dict(row, id=row["hash"], state="queued") for row in body["items"]]
        route.fulfill(json={"id": "sample", "action": body["action"], "state": "preview",
                            "counts": {"queued": len(items)}, "items": items})

    page.route("**/api/torrents/bulk/preview?*", preview)
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base)
    table = page.locator("#torrent-table")
    expect(table.locator("tbody tr")).to_have_count(20)
    phone_actions(page, ["Refresh", "Operations", "Select"])
    touch = page.context.new_cdp_session(page)

    def gesture(kind, y=50):
        touch.send("Input.dispatchTouchEvent", {"type": "touch" + kind,
                   "touchPoints": [] if kind in {"End", "Cancel"} else [{"x": 100, "y": y}]})

    for cancel in ["Move", "Cancel", None]:
        table.locator("tbody").evaluate("el => el.scrollIntoView()")
        gesture("Start")
        if cancel:
            gesture(cancel, 10)
        page.wait_for_timeout(620)
        if cancel != "Cancel":
            gesture("End")
        if cancel:
            expect(page.locator(".bulk-bar")).to_be_hidden()
    checked = table.locator("input:checked")
    expect(checked).to_have_count(1)
    toggle = page.locator(".list-heading #bulk-select")
    expect(toggle).to_have_accessible_name("Exit selection")
    table.locator("tbody tr").nth(1).tap()
    expect(checked).to_have_count(2)
    table.locator("tbody tr").nth(1).tap()
    expect(checked).to_have_count(1)
    table.locator("tbody tr").first.tap()
    expect(checked).to_have_count(0)
    expect(page.locator(".bulk-count strong")).to_have_text("0 selected")
    expect(toggle).to_have_accessible_name("Exit selection")
    page.keyboard.press("Escape")
    table.get_by_role("link").first.tap()
    expect(page).to_have_url(base + "/torrent-details.html?id=" + rows[0]["hash"] + "&client_name=Test+studio")
    page.goto(base)
    page.set_viewport_size({"width": 1440, "height": 900})
    expect(page.locator(".workbench-inspector")).to_be_visible()
    toggle.click()
    expect(toggle).to_have_accessible_name("Exit selection")
    expect(toggle.locator("svg")).to_be_visible()
    expect(page.get_by_role("button", name="Exit selection", exact=True)).to_have_count(1)
    page.click("#select-page")
    page.click("#bulk-view")
    page.get_by_role("button", name="Clear selection", exact=True).click()
    expect(page.locator(".bulk-count strong")).to_have_text("0 selected")
    expect(page.locator("#select-page")).to_be_focused()
    toggle.click()
    expect(toggle).to_have_accessible_name("Select")
    expect(toggle).to_be_focused()
    expect(page.locator(".bulk-bar")).to_be_hidden()
    expect(page.locator(".workbench-inspector")).to_be_visible()
    toggle.click()
    expect(page.locator(".workbench-inspector")).to_be_hidden()
    expect(page.locator("#bulk-actions")).to_be_disabled()
    expect(page.locator("#select-page")).to_be_focused()
    table.locator("input").first.press("Space")
    table.locator("tbody tr").nth(4).click(modifiers=["Shift"])
    expect(checked).to_have_count(5)
    page.click("#select-page")
    expect(checked).to_have_count(20)
    expect(page.locator("#select-page")).to_have_attribute("aria-pressed", "true")
    page.get_by_role("button", name="Next", exact=True).click()
    expect(page.locator("#select-page")).to_have_attribute("aria-pressed", "false")
    page.click("#select-page")
    expect(checked).to_have_count(20)
    page.click("#select-page")
    expect(checked).to_have_count(0)
    expect(page.locator(".bulk-count strong")).to_have_text("20 selected")
    table.locator("tbody tr").first.click()
    expect(page.locator(".bulk-count")).to_contain_text("20 hidden")
    page.fill("#search", "Sample 001")
    expect(page.locator("#select-all")).to_have_attribute("aria-pressed", "true")
    page.click("#select-all")
    expect(checked).to_have_count(0)
    expect(page.locator(".bulk-count strong")).to_have_text("20 selected")
    expect(page.locator("#select-all")).to_have_attribute("aria-pressed", "false")
    page.click("#select-all")
    page.click("#bulk-view")
    expect(page.locator(".bulk-entry")).to_have_count(21)
    page.keyboard.press("Escape")
    page.click("#bulk-actions")
    page.click("#bulk-remove")
    expect(page.locator(".bulk-body")).to_contain_text("21 eligible")
    expect(page.get_by_role("button", name="Cancel", exact=True)).to_be_focused()
    expect(page.locator(".bulk-entry")).to_have_count(21)
    page.keyboard.press("Enter")
    expect(page.locator("#bulk-actions")).to_be_focused()
    page.fill("#search", "")
    page.select_option("#page-size", "50")
    page.click("#select-all")
    rows.pop()
    rows.insert(1, dict(rows[0], hash="f"*40, name="Arrival"))
    page.click("#refresh-list")
    expect(page.locator(".bulk-count")).to_contain_text("124 selected")
    expect(checked).to_have_count(49)
    trigger = page.locator("#bulk-actions")
    commands = page.locator("#bulk-commands")
    bar = page.locator(".bulk-bar")
    trigger.press("ArrowDown")
    expect(page.locator("#bulk-move")).to_be_focused()
    page.keyboard.press("End")
    expect(page.locator("#bulk-remove")).to_be_focused()
    page.keyboard.press("Escape")
    expect(trigger).to_be_focused()
    expect(commands).to_be_hidden()
    trigger.click()
    page.click("#search")
    expect(commands).to_be_hidden()
    trigger.click()
    for width in [320, 390, 640, 641, 864, 865, 1024, 1025, 1440]:
        page.set_viewport_size({"width": width, "height": 850})
        expect(commands).to_have_attribute("role", "group" if width <= 640 else "menu")
        expect(commands).to_be_visible()
        expect(toggle).to_have_accessible_name("Exit selection")
        expect(toggle.locator("span")).to_have_text("Exit selection")
        if width <= 640:
            assert toggle.bounding_box()["width"] == 44
            assert toggle.locator("span").bounding_box()["width"] == 1
        else:
            assert toggle.locator("span").bounding_box()["width"] > 1
        table.locator("tbody tr").nth(10).evaluate("row => row.scrollIntoView()")
        expect(bar).to_be_in_viewport()
        assert abs(bar.bounding_box()["y"]) < 1
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        height = bar.bounding_box()["height"]
        trigger.click()
        expect(commands).to_be_hidden()
        closed = bar.bounding_box()["height"]
        if width <= 640:
            assert height >= closed + 3 * 44
        else:
            assert height == closed
        trigger.click()
    page.keyboard.press("Escape")
    expect(trigger).to_be_focused()
    page.keyboard.press("Escape")
    expect(page.locator(".workbench-inspector")).to_be_visible()
    toggle.click()
    table.locator("tbody tr").first.click()
    removed = rows.pop(0)
    page.click("#refresh-list")
    expect(page.locator(".bulk-count strong")).to_have_text("0 selected")
    expect(page.locator("#bulk-actions")).to_be_disabled()
    expect(toggle).to_have_accessible_name("Exit selection")
    rows.insert(0, removed)
    page.click("#refresh-list")
    page.evaluate("""() => {
        localStorage.setItem("torrent-web-manager.language", "it");
        localStorage.setItem("torrent-web-manager.theme", JSON.stringify({appearance: "dark"}));
    }""")
    page.set_viewport_size({"width": 320, "height": 740})
    page.reload()
    expect(page.locator("html")).to_have_attribute("data-mode", "dark")
    expect(page.locator("#bulk-select")).to_be_visible()
    phone_actions(page, ["Aggiorna", "Operazioni", "Seleziona"])
    toggle.tap()
    phone_actions(page, ["Aggiorna", "Operazioni", "Esci dalla selezione"])
    for selector in ["#select-page", "#select-all"]:
        page.tap(selector)
        page.tap(selector)
        expect(page.locator(".bulk-count strong")).to_have_text("0 selezionati")
        expect(page.locator(selector)).to_have_attribute("aria-pressed", "false")
        expect(page.locator("#bulk-actions")).to_be_disabled()
        expect(toggle).to_have_accessible_name("Esci dalla selezione")
    page.tap("#select-page")
    page.tap("#bulk-actions")
    toggle.tap()
    expect(page.locator(".bulk-bar")).to_be_hidden()
    expect(toggle).to_have_accessible_name("Seleziona")
    toggle.tap()
    page.click("#select-page")
    page.click("#bulk-actions")
    expect(page.locator("#bulk-move")).to_contain_text("Sposta e verifica")
    expect(page.locator("#bulk-remove small")).to_have_text("I file rimangono sul disco.")
    page.click("#bulk-remove")
    expect(page.locator(".bulk-body")).to_contain_text("50 ammessi")
    expect(page.get_by_role("button", name="Annulla", exact=True)).to_be_focused()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    print("Issue #38: touch, keyboard, range, hidden targets, refresh, removal focus and layouts", flush=True)


def live_bulk(browser, base, root, client):
    target = root / "bulk-target"
    sources = {}
    for i in range(3):
        name = f"Bulk sample {i}"
        directory = target if i == 2 else root / "bulk-source"
        source, digest = fixture(name, directory, blocks=32)
        sources[digest] = (name, (directory / name / "disc" / "sample.txt").read_bytes())
        client.torrents_add(torrent_files=source, save_path=str(directory), content_layout="Original",
                            is_stopped=i == 1, is_skip_checking=True)
        until(lambda: any(t.progress == 1 and t.state in {"stoppedUP", "stalledUP", "uploading"}
                          for t in client.torrents_info(torrent_hashes=digest)))

    page = browser.new_page(viewport={"width": 1200, "height": 850})
    page.goto(base)
    page.fill("#search", "Bulk sample")

    def select_all():
        expect(page.locator("#torrent-table tbody tr")).to_have_count(3)
        page.click("#bulk-select")
        page.click("#select-all")

    select_all()
    page.click("#bulk-actions")
    page.click("#bulk-stop")
    expect(page.locator(".bulk-body")).to_contain_text("Finished", timeout=25000)
    expect(page.locator(".bulk-body")).to_contain_text("1 Already stopped")
    assert all(client.torrents_info(torrent_hashes=h)[0].state == "stoppedUP" for h in sources)
    page.keyboard.press("Escape")
    select_all()
    page.click("#bulk-actions")
    page.click("#bulk-move")
    page.locator(".bulk-dialog input[name=proposal]").fill(str(target))
    page.get_by_role("button", name="Preview", exact=True).click()
    expect(page.locator(".bulk-body")).to_contain_text("3 eligible")
    expect(page.locator(".bulk-body")).to_contain_text("Already there")
    page.get_by_role("button", name="Confirm (3)").click()
    expect(page.locator(".bulk-body progress")).to_be_visible()
    page.close()
    page = browser.new_page(viewport={"width": 390, "height": 850})
    page.goto(base)
    page.click("#bulk-operations")
    page.locator(".bulk-job").first.click()
    expect(page.locator(".bulk-entry")).to_have_count(3)
    expect(page.locator("#bulk-title")).to_have_text("Move and recheck")
    expect(page.locator(".bulk-body")).to_contain_text("Finished", timeout=45000)
    for item in page.locator(".bulk-entry").all():
        assert any(text in item.inner_text() for text in ["Complete data", "Recheck unconfirmed"]), item.inner_text()
    for digest, (name, content) in sources.items():
        assert client.torrents_info(torrent_hashes=digest)[0].save_path.replace("\\", "/").rstrip("/") == target.as_posix()
        assert (target / name / "disc" / "sample.txt").read_bytes() == content
    page.keyboard.press("Escape")
    page.fill("#search", "Bulk sample")
    select_all()
    page.fill("#search", "Bulk sample 0")
    page.click("#bulk-actions")
    page.click("#bulk-remove")
    expect(page.locator(".bulk-body")).to_contain_text("3 eligible")
    expect(page.locator(".bulk-entry")).to_have_count(3)
    page.keyboard.press("Escape")
    assert all(client.torrents_info(torrent_hashes=h) for h in sources)
    page.click("#bulk-actions")
    page.click("#bulk-remove")
    page.get_by_role("button", name="Remove (3)").click()
    expect(page.locator(".bulk-body")).to_contain_text("Finished", timeout=25000)
    for digest, (name, content) in sources.items():
        assert not client.torrents_info(torrent_hashes=digest)
        assert (target / name / "disc" / "sample.txt").read_bytes() == content
    page.close()
    print("Issue #38: mixed stop, move and recheck across page close, hidden removal, identical files", flush=True)


def restart_bulk(service, root, client, port, password, api_port):
    """Terminate the manager after the first move and before the next dispatch."""
    source, target = root / "restart-source", root / "restart-target"
    target.mkdir()
    items = []
    for index in range(2):
        name = f"Restart sample {index}"
        payload, digest = fixture(name, source)
        client.torrents_add(torrent_files=payload, save_path=str(source), content_layout="Original",
                            is_stopped=True, is_skip_checking=True)
        row = until(lambda: next((row for row in client.torrents_info(torrent_hashes=digest)
                                  if row.state == "stoppedUP"), None))
        items.append({"hash": digest, "name": name, "source": row.save_path})
    params = {"client_name": "Test studio"}

    def read():
        response = requests.get(url, params=params, timeout=3)
        response.raise_for_status()
        return response.json()

    with service(root, port, password, api_port) as base:
        preview = requests.post(base + "/api/torrents/bulk/preview", params=params, timeout=10,
                                json={"action": "move", "location": str(target), "items": items})
        preview.raise_for_status()
        url = base + "/api/torrents/bulk/" + preview.json()["id"]
        requests.post(url + "/submit", params=params, timeout=3).raise_for_status()
        until(lambda: (target / items[0]["name"] / "disc" / "sample.txt").exists())
        assert read()["items"][1]["state"] == "queued"
    with service(root, port, password, api_port):
        until(lambda: read()["state"] == "finished", timeout=35)
        result = read()
        assert [r["id"] for r in result["items"]] == [r["id"] for r in preview.json()["items"]]
        assert all(r["state"] in {"complete", "check_unconfirmed"} for r in result["items"])
        for item in items:
            assert (target / item["name"] / "disc" / "sample.txt").exists()
    print("Issue #38: recovered an interrupted move group across manager process restart", flush=True)
