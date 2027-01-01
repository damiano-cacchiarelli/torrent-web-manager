"""Exercise dashboard search, ordering and the browser default without a live client."""

from playwright.sync_api import expect

from browser_preferences import mock_torrents


def check_search_sort(page, base):
    data = mock_torrents(page)
    for index, row in enumerate(data):
        row.update(name=f"Studio.Episode_{index + 1}", category="Media" if index < 60 else "Other",
                   state="downloading" if index < 65 else "uploading",
                   state_group="Downloading" if index < 65 else "Seeding",
                   progress=(index * 7 % 60) / 60, added_on=1700000000 + (index // 2) * 3600,
                   total_size=(index * 13 % 60) * 1024)
    data[2].pop("added_on")
    data[4]["total_size"] = None
    data[65].update(category="", name="Ubuntu.24.04.Desktop")
    data[66]["name"] = "Ubuntu.24.04.Server"
    data[67]["name"] = "Caffè_del-Mondo"
    requests = []
    page.set_viewport_size({"width": 375, "height": 850})
    page.goto(base + "/settings.html")
    setting = page.locator("#settings-order")
    expect(setting).to_have_value("client")
    expect(setting.locator("option")).to_have_count(11)
    page.evaluate("localStorage.setItem('torrent-web-manager.torrent-order', 'not-an-order')")
    page.reload()
    expect(setting).to_have_value("client")
    setting.select_option("added_on-desc")
    page.reload()
    expect(setting).to_have_value("added_on-desc")
    page.on("request", lambda request: requests.append(request.method) if "/api/torrents" in request.url else None)
    page.goto(base)
    search = page.locator("#search")
    rows = page.locator("#torrent-table tbody tr")
    sort = page.locator("#sort-torrents")
    dialog = page.locator("#sort-dialog")
    filters = page.locator("#toggle-filters")
    next_page = page.get_by_role("button", name="Next", exact=True)

    def apply(key, direction=None):
        sort.tap()
        dialog.locator(f'input[value="{key}"]').check()
        if direction:
            dialog.locator(f'input[value="{direction}"]').check()
        dialog.locator("button[type=submit]").tap()
        expect(sort).to_be_focused()

    expect(rows.first).to_have_attribute("data-hash", data[124]["hash"])
    expect(rows.first.locator(".torrent-category")).to_contain_text("2023")
    expect(sort).to_have_accessible_name("Sort, Date added · Newest first")
    for term in ["ubuntu desktop", "DESKTOP ubuntu", "  desK._-uBu   ", "24-04-desK", "mond CAFFE"]:
        search.fill(term)
        expect(rows).to_have_count(1)
        expect(rows.first).to_have_attribute("data-hash", data[67 if term == "mond CAFFE" else 65]["hash"])
    search.fill("ubuntu 25")
    expect(rows).to_have_count(0)
    expect(page.get_by_text("Try fewer words or change your filters.")).to_be_visible()
    search.fill("   ")
    expect(rows).to_have_count(20)
    filters.tap()
    page.locator("#category").select_option("name:Media")
    page.locator('[data-view="Downloading"]').tap()
    search.fill("epis stu")
    filters.tap()
    expect(page.locator("[data-torrent-count]")).to_have_text("60 of 125 torrents")
    next_page.click()
    for key in ["name", "added_on", "progress", "total_size", "category"]:
        for direction in ["asc", "desc"]:
            apply(key, direction)
            expect(page.locator(".list-pagination [role=status]")).to_have_text("Page 1 of 3")
            # Episode numbers follow fixture indices. Equal keys keep natural name order.
            known = [i for i in range(60) if data[i].get(key) is not None]
            expected = sorted(known, key=lambda i: i if key == "name" else data[i][key],
                              reverse=direction == "desc")
            expected.extend(i for i in range(60) if i not in known)
            hashes = []
            for part in range(3):
                if part:
                    next_page.click()
                hashes.extend(rows.evaluate_all("rows => rows.map(row => row.dataset.hash)"))
            assert hashes == [data[i]["hash"] for i in expected], (key, direction)
    apply("client")
    expect(rows.first).to_have_attribute("data-hash", data[0]["hash"])
    assert requests == ["GET"], requests
    page.locator("#page-size").select_option("50")
    next_page.click()
    page.locator("#refresh-list").click()
    expect(page.locator("#refresh-list")).to_be_enabled()
    page.reload()
    expect(rows.first).to_have_attribute("data-hash", data[50]["hash"])
    rows.first.locator("a").click()
    page.locator(".app-back").click()
    expect(rows.first).to_have_attribute("data-hash", data[50]["hash"])
    expect(page.locator("#page-size")).to_have_value("50")
    expect(sort).to_have_accessible_name("Sort, qBittorrent order")
    expect(search).to_have_value("epis stu")
    expect(filters.locator("b")).to_have_text("2")
    apply("name", "desc")
    expect(rows.first).to_have_attribute("data-hash", data[59]["hash"])
    sort.press("Enter")
    expect(dialog.locator("input[value=name]")).to_be_focused()
    expect(dialog.locator("input[value=desc]")).to_be_checked()
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Escape")
    expect(sort).to_be_focused()
    expect(rows.first).to_have_attribute("data-hash", data[59]["hash"])
    page.locator("#clear-search").tap()
    expect(search).to_be_focused()
    expect(filters.locator("b")).to_have_text("2")
    expect(sort).to_have_accessible_name("Sort, Name · Z–A")
    page.locator("#bulk-select").tap()
    rows.first.locator("input").check()
    apply("name", "asc")
    next_page.click()
    expect(rows.last.locator("input")).to_be_checked()
    page.locator("#bulk-select").tap()
    page.goto(base)
    expect(sort).to_have_accessible_name("Sort, Date added · Newest first")
    for direction in ["asc", "desc"]:
        apply("category", direction)
        expect(rows.first).to_have_attribute("data-hash", data[0 if direction == "asc" else 67]["hash"])
        for _ in range(6):
            next_page.click()
        expect(rows.last).to_have_attribute("data-hash", data[65]["hash"])
    assert set(requests) == {"GET"}

    for lang, theme in [("en", "light"), ("it", "dark")]:
        page.set_viewport_size({"width": 320, "height": 850})
        page.goto(base + "/settings.html")
        page.locator("#settings-language").select_option(lang)
        page.locator(f'input[value="{theme}"]').check()
        expect(setting.locator("option:checked")).to_have_text("Date added · Newest first" if lang == "en"
                                                             else "Data di aggiunta · Più recenti")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.goto(base + "/?sort=bad&category=name%3AMedia&status=Downloading&q=studio")
        expect(sort).to_have_accessible_name("Sort, Date added · Newest first" if lang == "en"
                                             else "Ordina, Data di aggiunta · Più recenti")
        expect(page.locator("html")).to_have_attribute("data-mode", theme)
        for width in [320, 375, 390, 640, 641, 1025, 1440]:
            page.set_viewport_size({"width": width, "height": 850})
            expect(filters.locator("b")).to_have_text("2")
            assert page.evaluate("""() => {
                const [a,b,c] = ['#search','#toggle-filters','#sort-torrents'].map(id =>
                    document.querySelector(id).getBoundingClientRect());
                const badge = document.querySelector('#toggle-filters b').getBoundingClientRect();
                return document.documentElement.scrollWidth <= innerWidth && a.right <= b.left &&
                    badge.right <= c.left && a.bottom === b.bottom && b.bottom === c.bottom &&
                    [a,b,c].every(r => r.height >= 44 && r.width >= 44) &&
                    (innerWidth <= 640 ? c.width === 44 : c.width > 44);
            }"""), (lang, width)
            sort.tap()
            expect(dialog.locator("input[value=added_on]")).to_be_checked()
            dialog.locator("button[type=button]").tap()
            expect(sort).to_be_focused()
    page.goto(base + "/settings.html")
    setting.select_option("client")
    page.goto(base)
    expect(rows.first).to_have_attribute("data-hash", data[0]["hash"])
    page.add_init_script("""Object.defineProperty(window, 'localStorage', {
        get() { throw new Error('Storage disabled'); }
    })""")
    page.goto(base + "/settings.html")
    setting.select_option("name-asc")
    expect(page.get_by_role("alert")).to_be_visible()
    expect(setting).to_have_value("client")
    page.goto(base)
    expect(rows.first).to_have_attribute("data-hash", data[0]["hash"])
    print("Issue #40: search, all sort directions, default, detail return, selection and mobile layout", flush=True)
