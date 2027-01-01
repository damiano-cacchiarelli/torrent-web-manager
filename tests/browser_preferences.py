"""Verify pagination, navigation, and preferences against the built browser UI."""
import re

from playwright.sync_api import expect


def choose_status(page, label, *, touch=False):
    trigger = page.locator("#status")
    if touch:
        trigger.tap()
    else:
        trigger.click()
    option = page.get_by_role("listbox").get_by_role("option", name=re.compile(rf"^{re.escape(label)}\s+\d+$"))
    if touch:
        option.tap()
    else:
        option.click()
    expect(trigger.locator("#status-value")).to_have_text(label)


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
    page.route("**/api/torrents/categories?*", lambda route: route.fulfill(json=["Library"]))
    page.route("**/api/torrents/categories/details?*", lambda route: route.fulfill(json=[
        {"name": "Library", "count": 75, "has_subcategories": False},
    ]))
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

    page.get_by_role("button", name="Filters", exact=True).click()
    page.locator("#category").select_option("name:Library")
    choose_status(page, "Completed")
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
    expect(page.locator("#status-value")).to_have_text("Completed")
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


def check_torrent_statuses(page, base):
    states_by_group = {
        "Seeding": ["uploading", "stalledUP", "forcedUP"],
        "Downloading": ["downloading", "stalledDL", "forcedDL", "metaDL", "forcedMetaDL"],
        "Stopped": ["stoppedUP", "pausedUP", "stoppedDL", "pausedDL"],
        "Queued": ["queuedUP", "queuedDL"],
        "Checking": ["checkingUP", "checkingDL", "checkingResumeData", "queuedForChecking"],
        "Moving": ["moving"],
        "Error": ["error", "missingFiles"],
        "Other": ["allocating", "unknown", "futureState"],
    }
    cases = [(state, group) for group, states in states_by_group.items() for state in states]
    torrents = mock_torrents(page)
    del torrents[len(cases):]
    for torrent, (state, group) in zip(torrents, cases):
        torrent.update(name=state, state=state, state_group=group, category="Library",
                       progress=0.25 if state == "checkingUP" else 0.999)

    page.set_viewport_size({"width": 1440, "height": 900})
    for torrent in torrents:
        torrent.update(dlspeed=10 if torrent["state"] == "forcedDL" else 0,
                       upspeed=20 if torrent["state"] == "stalledDL" else 0)
    page.goto(base + "/?size=50")
    quick = page.locator(".quick-views")
    expect(quick.locator(".quick-view-label")).to_have_text(["All torrents", "Downloading", "Seeding", "Errors"])
    expect(quick.locator("strong")).to_have_text([str(len(cases)), "9", "5", "3"])
    rows = page.locator("#torrent-table tbody tr")
    expect(rows).to_have_count(len(cases))
    for name, label in [
        ("stoppedUP", "Completed · Stopped"), ("pausedUP", "Completed · Stopped"),
        ("stoppedDL", "Download stopped"), ("pausedDL", "Download stopped"),
        ("stalledUP", "Seeding · Waiting"), ("uploading", "Seeding"), ("moving", "Moving"),
        ("error", "Error"), ("missingFiles", "Missing files"), ("futureState", "Unknown status"),
    ]:
        row = rows.filter(has=page.get_by_role("link", name=name, exact=True))
        expect(row.locator(".torrent-state")).to_have_text(label)
        expect(row.locator(".torrent-state svg")).to_be_visible()
    stopped_download = rows.filter(has=page.get_by_role("link", name="stoppedDL", exact=True))
    expect(stopped_download.locator("progress")).to_have_attribute("value", "100")

    page.get_by_role("button", name="Filters", exact=True).click()
    trigger = page.get_by_role("combobox", name="Status", exact=True)
    trigger.press("ArrowDown")
    options = page.get_by_role("listbox").get_by_role("option")
    names = [state for state, group in cases]
    stopped = states_by_group["Stopped"]
    active = ["stalledDL", "forcedDL"]
    expected = {
        "All statuses": names,
        "Downloading": states_by_group["Downloading"] + ["stoppedDL", "pausedDL", "queuedDL", "checkingDL"],
        "Seeding": states_by_group["Seeding"] + ["queuedUP", "checkingUP"],
        "Completed": states_by_group["Seeding"] + ["stoppedUP", "pausedUP", "queuedUP", "checkingUP"],
        "Running": [state for state in names if state not in stopped],
        "Stopped": stopped,
        "Queued": states_by_group["Queued"],
        "Active": active,
        "Inactive": [state for state in names if state not in active],
        "Stalled": ["stalledUP", "stalledDL"],
        "Stalled uploading": ["stalledUP"],
        "Stalled downloading": ["stalledDL"],
        "Checking": states_by_group["Checking"],
        "Moving": ["moving"],
        "Errors": ["error", "missingFiles", "unknown"],
    }
    expect(options.locator("span:first-of-type")).to_have_text(list(expected))
    expect(options.locator(".status-count")).to_have_text([str(len(items)) for items in expected.values()])
    expect(options.locator("svg")).to_have_count(15)
    expect(page.get_by_role("listbox").get_by_role("group")).to_have_count(5)
    trigger.press("End")
    expect(trigger).to_have_attribute("aria-activedescendant", "status-option-14")
    trigger.press("Escape")
    expect(trigger).to_be_focused()
    expect(trigger.locator("#status-value")).to_have_text("All statuses")
    expect(options).to_have_count(0)
    for label, matches in expected.items():
        choose_status(page, label)
        expect(rows.locator(".torrent-name")).to_have_text(matches)
        expect(page.locator("#status-total")).to_have_text(str(len(matches)))
    choose_status(page, "Active")
    for torrent in torrents:
        torrent.update(dlspeed=0, upspeed=1 if torrent["state"] == "uploading" else 0)
    page.locator("#refresh-list").click()
    expect(rows.locator(".torrent-name")).to_have_text(["uploading"])
    choose_status(page, "Inactive")
    expect(rows.locator(".torrent-name")).to_have_text(names[1:])
    trigger.press("Enter")
    trigger.press("c")
    trigger.press("Enter")
    expect(trigger.locator("#status-value")).to_have_text("Completed")
    expect(trigger.locator("svg").first).to_be_visible()
    expect(rows.locator(".torrent-name")).to_have_text(
        ["uploading", "stalledUP", "forcedUP", "stoppedUP", "pausedUP", "queuedUP", "checkingUP"])

    inspector = page.locator(".workbench-inspector")
    page.get_by_role("link", name="stoppedUP", exact=True).click()
    expect(inspector.locator(".torrent-state")).to_have_text("Download complete · Torrent stopped")
    choose_status(page, "Stopped")
    expect(rows.locator(".torrent-name")).to_have_text(states_by_group["Stopped"])
    page.get_by_role("link", name="pausedDL", exact=True).click()
    expect(inspector.locator(".torrent-state")).to_have_text("Download incomplete · Torrent stopped")
    choose_status(page, "Errors")
    expect(quick.get_by_role("button", name="Errors")).to_have_attribute("aria-pressed", "true")
    expect(rows.locator(".torrent-name")).to_have_text(expected["Errors"])
    page.locator("#category").select_option("name:Library")
    page.locator("#search").fill("forcedMetaDL")
    expect(page.get_by_text("No torrents match these filters.")).to_be_visible()
    quick.get_by_role("button", name="All torrents").click()
    expect(trigger.locator("#status-value")).to_have_text("All statuses")
    expect(page.locator("#category")).to_have_value("name:Library")
    expect(page.locator("#search")).to_have_value("forcedMetaDL")
    expect(rows.locator(".torrent-name")).to_have_text(["forcedMetaDL"])
    expect(inspector.locator(".torrent-state")).to_have_text("Forced metadata download")
    expect(quick.locator("strong")).to_have_text([str(len(cases)), "9", "5", "3"])

    check_seeding_counts(page, base, torrents)
    page.evaluate("localStorage.setItem('torrent-web-manager.language', 'it')")
    page.emulate_media(color_scheme="dark")
    for width in [320, 390]:
        page.set_viewport_size({"width": width, "height": 850})
        page.goto(base + "/?size=50")
        expect(quick.locator(".quick-view-label")).to_have_text(["Tutti i torrent", "In download", "In seeding", "Errori"])
        page.get_by_role("button", name="Filtri", exact=True).tap()
        trigger = page.get_by_role("combobox", name="Stato", exact=True)
        trigger.tap()
        expect(options.locator("span:first-of-type")).to_have_text([
            "Tutti gli stati", "In download", "In seeding", "Completati", "In esecuzione", "Fermati", "In coda",
            "Attivi", "Inattivi", "In attesa", "In attesa di upload", "In attesa di download", "In verifica",
            "In spostamento", "Errori",
        ])
        assert page.locator("#toggle-filters").bounding_box()["width"] >= 44
        assert options.evaluate_all("els => els.every(el => el.scrollWidth <= el.clientWidth && el.offsetHeight >= 44)")
        assert trigger.bounding_box()["height"] >= 44
        assert options.first.bounding_box()["height"] >= 44
        page.locator("#search").tap()
        expect(options).to_have_count(0)
        choose_status(page, "Completati", touch=True)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.get_by_role("link", name="pausedUP", exact=True).tap()
        expect(page.locator(".torrent-state")).to_have_text("Download completato · Torrent fermo")
        expect(page.locator(".torrent-state svg")).to_be_visible()
        page.locator(".app-back").tap()
        expect(trigger.locator("#status-value")).to_have_text("Completati")
        expect(page.locator("#page-size")).to_have_value("50")
        expect(rows.locator(".torrent-state")).to_contain_text(
            ["In seeding", "In seeding · In attesa", "In seeding", "Completato · Fermo",
             "Completato · Fermo", "In coda", "In verifica"])
    print("Issue #31: completion, legacy states, icons, quick views, and keyboard and touch filtering verified", flush=True)


def check_seeding_counts(page, base, torrents):
    original = torrents.copy()
    states = ([("stalledUP", "Seeding")] * 3 + [("queuedUP", "Queued")] * 32
              + [("stoppedUP", "Stopped")] * 68 + [("metaDL", "Downloading")])
    torrents[:] = [dict(original[0], hash=f"{i:040x}", state=state, state_group=group, name=f"Sample {i:03}",
                        category="Library" if i % 2 else "", progress=0 if state == "metaDL" else 1,
                        dlspeed=0, upspeed=0) for i, (state, group) in enumerate(states, 1)]
    page.set_viewport_size({"width": 390, "height": 850})
    page.goto(base + "/?page=2")
    counts = page.locator(".quick-views strong")
    expect(counts).to_have_text(["104", "1", "35", "0"])
    seeding = page.get_by_role("button", name="Seeding", exact=True)
    expect(seeding).to_have_accessible_description("35")
    seeding.tap()
    page.locator("#toggle-filters").tap()
    expect(page.locator("#status-value")).to_have_text("Seeding")
    expect(page.locator("#status")).to_have_accessible_description("Seeding 35")
    rows = page.locator("#torrent-table tbody tr")
    names = [item["name"] for item in torrents]
    expect(rows.locator(".torrent-name")).to_have_text(names[:20])
    expect(rows.locator(".torrent-state")).to_have_text(["Seeding · Waiting"] * 3 + ["Queued"] * 17)
    page.get_by_role("button", name="Next", exact=True).tap()
    expect(rows.locator(".torrent-name")).to_have_text(names[20:35])
    page.locator("#search").fill("Sample 01")
    page.locator("#category").select_option("name:Library")
    # The partial term "01" also occurs in "001".
    matches = [names[0], *names[10:19:2]]
    expect(rows.locator(".torrent-name")).to_have_text(matches)
    expect(page.locator("[data-torrent-count]")).to_contain_text("6 of 104")
    page.route("**/api/torrents?*", lambda r: r.fulfill(status=503, json={"detail": "Refresh failed."}), times=1)
    page.locator("#refresh-list").tap()
    expect(page.locator("#instance-status")).to_contain_text("Refresh failed.")
    expect(rows.locator(".torrent-name")).to_have_text(matches)
    expect(counts).to_have_text(["104", "1", "35", "0"])
    page.locator("#status").tap()
    expect(page.locator("#status-options .status-count")).to_have_text(
        "104 1 35 103 36 68 32 0 104 3 3 0 0 0 0".split())
    page.locator("#status").press("Escape")
    page.locator("#clear-filters").tap()
    page.locator("#page-size").select_option("100")
    for label, matches in [("Downloading", names[-1:]), ("Completed", names[:103]), ("Running", names[:35] + names[-1:]),
                           ("Stopped", names[35:103]), ("Queued", names[3:35]), ("Stalled", names[:3]),
                           ("Checking", []), ("Errors", [])]:
        choose_status(page, label, touch=True)
        expect(rows.locator(".torrent-name")).to_have_text(matches[:100])
        if len(matches) > 100:
            page.get_by_role("button", name="Next", exact=True).tap()
            expect(rows.locator(".torrent-name")).to_have_text(matches[100:])
    torrents[:] = original
    print("Issue #41: WebUI state matrix, rates, 104 torrents, overlapping counts and refresh failure verified", flush=True)


def check_language(page, base):
    mock_torrents(page)
    page.goto(base)
    root = page.locator("html")
    expect(root).to_have_attribute("lang", "en")
    page.evaluate("localStorage.setItem('torrent-web-manager.language', 'it')")

    language = page.locator("#settings-language")
    menu = page.get_by_role("button", name="Menu", exact=True)
    for width in [1200, 320]:
        page.set_viewport_size({"width": width, "height": 850})
        page.goto(base)
        if width == 320:
            menu.click()
        page.get_by_role("link", name="Impostazioni", exact=True).click()
        expect(page.get_by_role("heading", name="Aspetto")).to_be_visible()
        expect(page.get_by_role("combobox", name="Lingua")).to_have_value("it")
        expect(language.locator("option")).to_have_text(["English", "Italiano"])

        language.select_option("en")
        expect(root).to_have_attribute("lang", "en")
        expect(page).to_have_title("Settings – Torrent Web Manager")
        expect(page.get_by_role("combobox", name="Language")).to_be_visible()
        if width == 320:
            assert language.bounding_box()["height"] >= 44
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            menu.click()
        page.get_by_role("link", name="Media tasks", exact=True).click()
        expect(page.get_by_role("heading", name="Media tasks")).to_be_visible()
        page.reload()
        expect(root).to_have_attribute("lang", "en")
        if width == 320:
            menu.click()
        page.get_by_role("link", name="Settings", exact=True).click()
        expect(language).to_have_value("en")

        language.select_option("it")
        expect(root).to_have_attribute("lang", "it")
        expect(page.get_by_role("heading", name="Impostazioni")).to_be_visible()
        page.reload()
        expect(page.get_by_role("combobox", name="Lingua")).to_have_value("it")

    page.set_viewport_size({"width": 1200, "height": 850})
    page.get_by_role("link", name="Torrent", exact=True).click()
    inspector = page.get_by_role("complementary", name="Dettagli del torrent")
    expect(page.get_by_label("Cerca per nome")).to_be_visible()
    expect(page.get_by_text("Pagina 1 di 7")).to_be_visible()
    expect(inspector.get_by_role("button", name="Verifica integrità")).to_be_enabled()
    expect(inspector.get_by_text("Nessun file da mostrare.")).to_be_visible()
    page.get_by_role("button", name="Aggiungi torrent").click()
    page.get_by_label("Link magnet o URL del torrent").fill("invalid")
    page.get_by_role("button", name="Aggiungi", exact=True).click()
    expect(page.locator("#add-feedback")).to_have_text("Inserisci un link magnet valido o un URL HTTP(S) del torrent.")
    page.get_by_role("button", name="Chiudi", exact=True).click()

    page.set_viewport_size({"width": 320, "height": 850})
    page.get_by_role("link", name="Sample 001").click()
    expect(root).to_have_attribute("lang", "it")
    expect(page.get_by_text("Percorso di salvataggio", exact=True)).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    menu.click()
    page.get_by_role("link", name="Attività media").click()
    expect(page.get_by_role("heading", name="Attività media")).to_be_visible()
    page.reload()
    expect(root).to_have_attribute("lang", "it")
    form = page.locator("#task-form")
    form.get_by_label("Categoria").select_option(label="Film")
    page.get_by_role("button", name="Aggiungi attività").click()
    expect(page.locator("#task-message")).to_have_text("Inserisci il titolo dell'attività.")
    settings = page.context.new_page()
    try:
        settings.goto(base + "/settings.html")
        settings.get_by_role("combobox", name="Lingua").select_option("en")
        expect(page.locator("#task-message")).to_have_text("Enter a task title.")
    finally:
        settings.close()
    expect(form.get_by_label("Category")).to_have_value("Movies")
    expect(form.get_by_label("Category").locator("option:checked")).to_have_text("Movies")
    menu.click()
    page.get_by_role("link", name="Torrents", exact=True).click()
    expect(page.get_by_label("Search by name")).to_be_visible()
    print("Issue #21: Settings language changes and saved preferences verified on desktop and mobile", flush=True)


def check_appearance_and_navigation(page, base):
    mock_torrents(page)
    page.goto(base)
    page.evaluate("""localStorage.setItem('torrent-web-manager.theme', '{"appearance":"dark"}')""")
    page.reload()
    root = page.locator("html")
    expect(root).to_have_attribute("data-mode", "dark")
    expect(page.get_by_role("radio")).to_have_count(0)
    expect(page.get_by_role("complementary", name="Torrent details")).to_be_visible()
    destinations = page.get_by_role("navigation", name="Workspace").get_by_role("link")
    expect(destinations).to_have_text(["Torrents", "Media tasks", "Settings"])

    for width in [1024, 1025]:
        page.set_viewport_size({"width": width, "height": 850})
        inspector = page.get_by_role("complementary", name="Torrent details")
        if width == 1024:
            expect(inspector).to_have_count(0)
        else:
            expect(inspector).to_be_visible()

    page.set_viewport_size({"width": 864, "height": 850})
    menu = page.get_by_role("button", name="Menu", exact=True)
    drawer = page.get_by_role("dialog", name="Menu")
    menu.press("Enter")
    expect(drawer.get_by_role("link")).to_have_text(["Torrents", "Media tasks", "Settings"])
    expect(drawer.get_by_role("button")).to_have_text("Close")
    expect(drawer.get_by_role("button")).to_be_focused()
    page.keyboard.press("Escape")
    expect(menu).to_be_focused()
    menu.click()
    page.set_viewport_size({"width": 865, "height": 850})
    expect(menu).to_have_count(0)
    expect(drawer).to_be_hidden()
    expect(destinations.first).to_be_focused()

    page.set_viewport_size({"width": 320, "height": 850})
    menu.click()
    drawer.get_by_role("link", name="Settings").click()
    expect(page.get_by_role("heading", name="Settings")).to_be_visible()
    expect(page.get_by_role("radio", name="Dark")).to_be_checked()
    page.get_by_role("radio", name="Light").check()
    expect(root).to_have_attribute("data-mode", "light")
    page.reload()
    expect(page.get_by_role("radio", name="Light")).to_be_checked()
    page.get_by_role("radio", name="System").check()
    page.emulate_media(color_scheme="dark")
    expect(root).to_have_attribute("data-mode", "dark")
    page.emulate_media(color_scheme="light")
    expect(root).to_have_attribute("data-mode", "light")
    page.get_by_role("combobox", name="Language").select_option("it")
    expect(page.get_by_role("heading", name="Impostazioni")).to_be_visible()
    expect(page.get_by_role("radio", name="Sistema")).to_be_checked()
    menu.click()
    drawer.get_by_role("link", name="Attività media").click()
    expect(root).to_have_attribute("data-mode", "light")
    expect(page.get_by_role("heading", name="Attività media")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.goto(base + "/settings.html")
    page.get_by_role("combobox", name="Lingua").select_option("en")
    print("S19: responsive navigation, keyboard focus, and saved appearance on built pages", flush=True)


def check_mockup_alignment(page, base):
    torrents = mock_torrents(page)
    sample_names = [
        "OpenArchive.Documentary.Collection.2026.S01E07.2160p.WEB-DL",
        "OpenArchive.Documentary.Collection.2026.S01E08.2160p.WEB-DL",
        "BotanicalAtlasInternationalEditionSupplementaryReferenceImagesVolume014",
        "Fedora 44",
        "Open Maps 2026",
    ]
    sample_states = [
        ("downloading", "Downloading"), ("uploading", "Seeding"),
        ("checkingDL", "Checking"), ("error", "Error"), ("queuedUP", "Queued"),
    ]
    for torrent, name, (state, group) in zip(torrents, sample_names, sample_states):
        torrent.update(name=name, state=state, state_group=group, category="Library", progress=0.64)

    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(base)
    table = page.locator("#torrent-table")
    expect(table.locator("tbody tr")).to_have_count(20)
    expect(page.locator(".quick-views .status-icon:visible")).to_have_count(4)
    expect(page.locator("#refresh-list svg")).to_be_visible()
    expect(page.locator("#open-add svg")).to_be_visible()
    expect(table.locator(".torrent-file-icon:visible")).to_have_count(20)
    assert page.locator(".search-field").evaluate("""element => {
        const icon = element.querySelector('svg').getBoundingClientRect();
        const input = element.querySelector('input');
        const textStart = input.getBoundingClientRect().left + parseFloat(getComputedStyle(input).paddingLeft);
        return textStart > icon.right;
    }""")

    rows = table.locator("tbody tr")
    for width in [1440, 390, 320]:
        page.set_viewport_size({"width": width, "height": 850})
        page.get_by_role("button", name="Filters", exact=True).click()
        filters = page.locator("#torrent-filters")
        expect(filters.get_by_role("button", name="Checking", exact=True)).to_have_count(0)
        choose_status(page, "Checking")
        expect(rows).to_have_count(1)
        expect(rows.get_by_role("link", name=sample_names[2], exact=True)).to_be_visible()
        expect(rows.locator(".torrent-state")).to_have_attribute("data-group", "Checking")
        filters.locator("#clear-filters").click()
        expect(rows).to_have_count(20)
        page.get_by_role("button", name="Filters", exact=True).click()
    page.set_viewport_size({"width": 1440, "height": 900})
    print("Issue #25: Checking dropdown filters mixed states at 1440px, 390px and 320px", flush=True)

    def color(locator):
        return locator.evaluate("(element) => getComputedStyle(element).color")

    inspector = page.locator(".workbench-inspector")
    for theme in ["light", "dark"]:
        page.goto(base + "/settings.html")
        page.get_by_role("radio", name=theme.title(), exact=True).check()
        page.goto(base)
        tones = []
        for index, (_, group) in enumerate(sample_states, start=1):
            row = table.locator("tbody tr").nth(index - 1)
            row.get_by_role("link").click()
            badge = row.locator(".torrent-state")
            expect(badge).to_have_attribute("data-group", group)
            meter = row.locator("progress")
            expect(meter).to_have_attribute("value", "64")
            expect(inspector.locator(".detail-progress")).to_have_attribute("data-group", group)
            tones.append(color(badge))
            assert tones[-1] == color(meter) == color(inspector.locator(".detail-progress"))
        assert len(set(tones)) == len(sample_states), tones
        assert inspector.locator(".detail-heading").evaluate(
            "(element) => getComputedStyle(element).backgroundColor"
        ) == table.locator("th").first.evaluate("(element) => getComputedStyle(element).backgroundColor")
        expect(inspector.get_by_text("Library", exact=True)).to_be_visible()

    page.goto(base + "/settings.html")
    page.get_by_role("combobox", name="Language").select_option("it")
    page.goto(base)
    for width in [320, 390]:
        page.set_viewport_size({"width": width, "height": 850})
        expect(table.get_by_role("columnheader", name="Progresso")).to_have_count(1)
        expect(inspector).to_be_hidden()
        for name, (_, group) in zip(sample_names, sample_states):
            row = table.get_by_role("row").filter(has=page.get_by_role("link", name=name, exact=True))
            expect(row.get_by_role("cell")).to_have_count(3)
            expect(row.locator(".torrent-name")).to_have_text(name)
            expect(row.locator(".torrent-state")).to_have_attribute("data-group", group)
            expect(row.get_by_role("progressbar", name="Avanzamento del torrent")).to_be_visible()
            expect(row.get_by_text("64%", exact=True)).to_be_visible()
            assert row.evaluate("""element => {
                const row = element.getBoundingClientRect();
                const link = element.querySelector('.torrent-link').getBoundingClientRect();
                const name = element.querySelector('.torrent-name');
                const badge = element.querySelector('.torrent-state').getBoundingClientRect();
                const bar = element.querySelector('progress').getBoundingClientRect();
                return link.width === row.width && link.height >= 44 &&
                    [...name.getClientRects()].every(rect => rect.right <= link.right) &&
                    badge.top >= link.bottom && bar.top >= link.bottom &&
                    badge.right < bar.left && bar.right <= row.right && bar.width > 0;
            }"""), f"Torrent name or status and progress layout at {width}px: {name}"
        assert table.locator("tbody tr").first.locator(".torrent-name").evaluate("""element => {
            const episode = [...element.childNodes].find(node => node.textContent === 'S01E07.');
            if (!episode) return false;
            const range = document.createRange();
            range.selectNodeContents(episode);
            return range.getClientRects().length === 1;
        }"""), f"Episode number wraps at {width}px"
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"Overflow at {width}px"
    page.goto(base + "/settings.html")
    page.get_by_role("combobox", name="Lingua").select_option("en")
    print("S20 and issue #26: desktop inspector and colors, full-width names at 320px and 390px", flush=True)
