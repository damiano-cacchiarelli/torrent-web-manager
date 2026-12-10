"""Verify pagination and language preferences against the built browser UI."""
from playwright.sync_api import expect


def mock_torrents(page):
    torrents = [
        dict(hash=f"{index:040x}", name=f"Sample {index:03}", category="Library" if index > 50 else "",
             state="uploading" if index > 50 else "error",
             state_group="Seeding" if index > 50 else "Error", progress=1, files=[],
             save_path="/downloads")
        for index in range(1, 126)
    ]
    visible = torrents.copy()

    def detail(route):
        if route.request.method != "GET":
            return route.fallback()
        torrent_hash = route.request.url.split("?")[0].rsplit("/", 1)[-1]
        route.fulfill(json=next(torrent for torrent in torrents if torrent["hash"] == torrent_hash))

    page.route("**/api/torrents?*", lambda route: route.fulfill(json=visible))
    page.route("**/api/torrents/*?*", detail)
    return visible


def check_pagination(page, base):
    data = mock_torrents(page)
    page.set_viewport_size({"width": 320, "height": 850})
    page.goto(base)
    rows = page.locator("#torrent-table tbody tr")
    previous = page.get_by_role("button", name="Previous", exact=True)
    following = page.get_by_role("button", name="Next", exact=True)
    sizes = page.get_by_label("Torrents per page")
    pager = page.get_by_role("navigation", name="Torrent pagination")
    marker = pager.get_by_role("status")

    expect(rows).to_have_count(20)
    expect(marker).to_have_text("Page 1 of 7")
    expect(previous).to_be_disabled()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    following.click()
    expect(rows.first).to_contain_text("Sample 021")
    sizes.select_option("50")
    expect(marker).to_have_text("Page 1 of 3")
    expect(rows).to_have_count(50)

    page.locator("#category").select_option("name:Library")
    page.locator("#status").select_option("Seeding")
    following.click()
    expect(marker).to_have_text("Page 2 of 2")
    expect(following).to_be_disabled()
    expect(rows).to_have_count(25)
    page.get_by_role("link", name="Sample 101", exact=True).click()
    expect(page.get_by_role("heading", name="Sample 101")).to_be_visible()
    page.get_by_role("link", name="← Torrents").click()
    expect(marker).to_have_text("Page 2 of 2")
    expect(sizes).to_have_value("50")
    expect(page.locator("#category")).to_have_value("name:Library")
    expect(page.locator("#status")).to_have_value("Seeding")
    previous.click()
    expect(rows.first).to_contain_text("Sample 051")
    following.click()

    del data[100:]
    page.locator("#refresh-list").click()
    expect(marker).to_have_text("Page 1 of 1")
    expect(rows).to_have_count(50)
    page.locator("#clear-filters").click()
    following.click()
    page.locator("#search").fill("Sample 099")
    expect(marker).to_have_text("Page 1 of 1")
    expect(rows).to_have_count(1)
    expect(rows.first).to_contain_text("Sample 099")
    page.locator("#search").clear()
    following.click()
    page.get_by_role("button", name="Errors", exact=True).click()
    expect(marker).to_have_text("Page 1 of 1")
    expect(rows).to_have_count(50)
    page.locator("#search").fill("Sample 099")
    expect(page.get_by_text("No torrents match these filters.")).to_be_visible()

    sizes.select_option("100")
    page.locator("#clear-filters").click()
    expect(rows).to_have_count(100)
    page.goto(base + "/?page=999&size=invalid")
    expect(sizes).to_have_value("20")
    expect(marker).to_have_text("Page 5 of 5")
    data.clear()
    page.locator("#refresh-list").click()
    expect(page.get_by_text("No torrents to display.")).to_be_visible()
    expect(pager).to_be_hidden()
    print("Issue #12: page sizes, bounds, filters, refresh clamping, empty states and mobile return verified", flush=True)


def check_language(page, base):
    mock_torrents(page)
    page.goto(base)
    language = page.locator("[data-language]")
    expect(language).to_have_value("en")
    inspector = page.get_by_role("complementary", name="Dettagli del torrent")
    language.select_option("it")
    expect(page.locator("html")).to_have_attribute("lang", "it")
    expect(page.get_by_label("Cerca per nome")).to_be_visible()
    expect(page.get_by_text("Pagina 1 di 7")).to_be_visible()
    expect(inspector.get_by_role("button", name="Verifica di nuovo")).to_be_enabled()
    expect(inspector.get_by_text("Nessun file da mostrare.")).to_be_visible()
    page.get_by_role("button", name="Aggiungi torrent").click()
    page.get_by_label("Link magnet o URL del torrent").fill("invalid")
    page.get_by_role("button", name="Aggiungi", exact=True).click()
    expect(page.locator("#add-feedback")).to_have_text("Inserisci un link magnet valido o un URL HTTP(S) del torrent.")
    page.get_by_role("button", name="Chiudi", exact=True).click()

    page.set_viewport_size({"width": 320, "height": 850})
    page.get_by_role("link", name="Sample 001").click()
    expect(language).to_have_value("it")
    expect(page.get_by_text("Percorso di salvataggio", exact=True)).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_role("link", name="Attività multimediali").click()
    expect(page.get_by_role("heading", name="Attività multimediali")).to_be_visible()
    page.reload()
    expect(language).to_have_value("it")
    form = page.locator("#task-form")
    form.get_by_label("Categoria").select_option(label="Film")
    page.get_by_role("button", name="Aggiungi attività").click()
    expect(page.locator("#task-message")).to_have_text("Inserisci il titolo dell'attività.")
    language.select_option("en")
    expect(page.locator("#task-message")).to_have_text("Enter a task title.")
    expect(form.get_by_label("Category")).to_have_value("Movies")
    expect(form.get_by_label("Category").locator("option:checked")).to_have_text("Movies")
    page.get_by_role("link", name="Torrents", exact=True).click()
    expect(page.get_by_label("Search by name")).to_be_visible()
    expect(language).to_have_value("en")
    print("Issue #6: both languages, live feedback, sidebar, standalone details, tasks and reload verified", flush=True)
