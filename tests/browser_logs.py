"""Verify the opt-in viewer with a real disposable JSONL archive."""
import requests
from playwright.sync_api import expect

from live_profile import until


def check_logs(browser, base):
    errors = []
    page = browser.new_page(viewport={"width": 1366, "height": 850}, color_scheme="light")
    page.set_default_timeout(7000)
    page.on("pageerror", lambda error: errors.append(str(error)))
    for _ in range(5):
        response = requests.post(base + "/api/torrents/add", params={"client_name": "Test studio"},
                                 json={"magnet": "invalid-private-example"}, timeout=2)
        assert response.status_code == 422
    until(lambda: requests.get(base + "/api/logs/summary", timeout=2).json()["total"] == 12)

    page.goto(base + "/settings.html")
    nav = page.locator(".app-nav")
    expect(nav.get_by_role("link")).to_have_text(["Torrents", "Media tasks", "Logs", "Settings"])
    nav.get_by_text("Logs").press("Enter")
    expect(nav.locator("[aria-current]")).to_have_text("Logs")
    counts = page.locator("#events-label")
    rows = page.locator("summary")
    expect(counts).to_contain_text("12 events")
    expect(rows).to_have_count(8)
    expect(page.locator("body")).not_to_contain_text("invalid-private-example")
    page.get_by_role("button", name="Next").press("Enter")
    expect(rows).to_have_count(4)
    expect(counts).to_be_focused()
    page.get_by_role("button", name="Previous").click()
    expect(rows).to_have_count(8)
    rows.first.press("Enter")
    page.get_by_role("button", name="Related events").press("Enter")
    expect(rows).to_have_count(2)
    expect(rows.last).to_contain_text("Add request received")
    page.get_by_role("button", name="Reset").click()
    page.get_by_role("button", name="Filters").press("Enter")
    for label, value in [("Level", "WARNING"), ("Instance", "Test studio"), ("Operation", "add_torrent"),
                         ("Component", "torrents"), ("Outcome", "invalid")]:
        page.get_by_role("combobox", name=label, exact=True).select_option(value)
    page.get_by_label("From (UTC)").fill("2000-01-01T00:00")
    page.get_by_label("Until (UTC)").fill("2099-01-01T00:00")
    expect(counts).to_contain_text("5 events")
    expect(counts).to_contain_text("WARNING 5")
    page.get_by_label("Until (UTC)").fill("1999-01-01T00:00")
    expect(page.locator("#logs-notice")).to_contain_text("later")
    page.get_by_role("button", name="Reset").click()
    expect(counts).to_contain_text("12 events")
    page.get_by_role("searchbox").fill("no matching entry")
    expect(page.get_by_text("No matching events.")).to_be_visible()
    page.get_by_role("button", name="Reset").click()
    expect(rows).to_have_count(8)

    def verify_layout():
        rows.first.press("Enter")
        for width in [320, 390, 640, 641, 864, 865, 1024, 1025, 1366]:
            page.set_viewport_size({"width": width, "height": 850})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
            search, filters, reset = page.locator(".search-bar input, .search-bar button").evaluate_all(
                "controls => controls.map(el => [el.offsetTop, el.offsetHeight])"
            )
            assert filters == reset, (width, filters, reset)
            if width > 640:
                assert search == filters, (width, search, filters)
            else:
                total = counts.locator("b").bounding_box()
                chips = [counts.locator("." + level).bounding_box() for level in ("INFO", "WARNING", "ERROR")]
                assert len({chip["y"] for chip in chips}) == 1, (width, chips)
                assert total["y"] + total["height"] <= chips[0]["y"], width
        rows.first.press("Enter")

    verify_layout()
    page.route("**/api/logs?*", lambda route: route.fulfill(status=503, json={"detail": "Unavailable"}))
    page.get_by_role("button", name="Refresh").click()
    expect(page.locator("#logs-notice")).to_contain_text("previous results")
    expect(rows).to_have_count(8)
    page.unroute("**/api/logs?*")
    page.get_by_role("button", name="Refresh").click()
    expect(page.locator("#logs-notice")).to_be_hidden()
    nav.get_by_text("Settings").click()
    page.get_by_role("radio", name="Dark").check()
    page.locator("#settings-language").select_option("it")
    page.set_viewport_size({"width": 320, "height": 850})
    menu = page.get_by_role("button", name="Menu", exact=True)
    menu.press("Enter")
    page.keyboard.press("Escape")
    expect(menu).to_be_focused()
    menu.click()
    nav.get_by_text("Registro eventi").click()
    expect(page.locator("h1")).to_have_text("Registro eventi")
    expect(page.locator("html")).to_have_attribute("data-mode", "dark")
    expect(counts).to_contain_text("12 eventi")
    page.get_by_role("searchbox").fill("dati non validi")
    expect(counts).to_contain_text("5 eventi")
    page.get_by_role("button", name="Filtri").click()
    verify_layout()

    def debug_page(route):
        response = route.fetch()
        data = response.json()
        data["items"][0].update(severity="DEBUG", outcome="client_returned", client_method="torrents_info",
                                metrics={"torrent_count": 0})
        route.fulfill(response=response, json=data)

    page.route("**/api/logs?*", debug_page)
    page.set_viewport_size({"width": 320, "height": 850})
    page.get_by_role("searchbox").fill("")
    expect(rows.first).to_contain_text("Chiamata a qBittorrent completata")
    rows.first.press("Enter")
    expect(page.get_by_text("torrents_info", exact=True)).to_be_visible()
    expect(page.get_by_text("Torrent restituiti · 0")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.close()
    assert not errors, errors
    print("Issue #37: archive, filters, keyboard, navigation, languages, themes and recovery verified", flush=True)
