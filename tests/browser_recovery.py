"""Controlled browser responses for transitions too brief to reproduce reliably on disk."""
from playwright.sync_api import expect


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
