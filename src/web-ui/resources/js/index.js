(() => {
  const find = selector => document.querySelector(selector);
  const workbench = find(".workbench");
  const table = find("#torrent-table");
  const message = find("[data-list-message]");
  const inspector = find("[data-torrent-details]");
  const details = createTorrentDetails(inspector);
  const desktop = matchMedia("(min-width: 690px)");
  const search = find("#search");
  const category = find("#category");
  const status = find("#status");
  const quickViews = [...document.querySelectorAll("[data-view]")];
  const refreshButton = find("#refresh-list");
  const openAdd = find("#open-add");
  const addDialog = find("#add-dialog");
  const addForm = find("#add-form");
  const params = dashboardParams();
  const groups = ["Error", "Checking", "Seeding", "Downloading", "Stopped", "Queued", "Moving", "Other"];
  let instance, selected, data = null, generation = 0;

  search.value = params.get("q") || "";
  groups.forEach(group => status.add(new Option(group, group)));
  status.value = params.get("status") || "";
  if (params.has("category")) category.add(new Option(params.get("category"), params.get("category"), true, true));

  function selection() {
    const active = desktop.matches && selected;
    inspector.hidden = !active;
    workbench.toggleAttribute("data-inspector-open", Boolean(active));
    let href;
    for (const row of table.tBodies[0].rows) {
      const current = Boolean(active && row.dataset.hash === active.hash);
      row.toggleAttribute("data-selected", current);
      const link = row.querySelector("a");
      if (current) {
        link.setAttribute("aria-current", "true");
        href = link.href;
      } else link.removeAttribute("aria-current");
    }
    details.select(active?.hash, active?.name, href, instance);
  }

  function render() {
    const query = search.value.trim().toLocaleLowerCase();
    const result = (data || []).filter(torrent => torrent.name.toLocaleLowerCase().includes(query)
      && (!category.value || category.value === (torrent.category ? "name:" + torrent.category : "none"))
      && (!status.value || status.value === torrent.state_group));
    table.tBodies[0].replaceChildren();
    for (const torrent of result) {
      const url = dashboardParams();
      url.set("id", torrent.hash);
      url.set("client_name", instance);
      const row = table.tBodies[0].insertRow();
      row.dataset.hash = torrent.hash;
      const name = row.insertCell();
      const link = element("a", "torrent-link", torrent.name);
      link.href = "torrent-details.html?" + url;
      name.append(link);
      if (torrent.category) name.append(element("span", "torrent-category", torrent.category));
      const state = row.insertCell();
      state.className = "torrent-table-desktop torrent-state";
      state.textContent = torrent.state;
      const cell = row.insertCell();
      const meter = element("div", "torrent-meter");
      const percent = Math.round(torrent.progress * 100);
      const bar = element("progress");
      bar.max = 100;
      bar.value = percent;
      bar.setAttribute("aria-label", "Torrent progress");
      meter.append(bar, element("span", "", percent + "%"));
      cell.append(meter, element("span", "torrent-table-mobile torrent-state", torrent.state));
      row.addEventListener("click", event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        if (desktop.matches) {
          event.preventDefault();
          selected = torrent;
          selection();
        } else if (!event.target.closest("a")) location.assign(link.href);
      });
    }

    table.hidden = !result.length;
    if (data !== null) {
      feedback(message, result.length ? "" : data.length ? "No torrents match these filters." : "No torrents to display.");
      const filtered = data.length !== result.length;
      find("[data-torrent-count]").textContent = (filtered ? result.length + " of " : "") + data.length
        + (data.length === 1 ? " torrent" : " torrents");
    }
    for (const button of quickViews) button.setAttribute("aria-pressed", String(status.value === button.dataset.view));
    find("#clear-filters").disabled = !search.value && !category.value && !status.value;
    selected = result.find(torrent => torrent.hash === selected?.hash) || result[0];
    selection();
  }

  function filtersChanged() {
    const url = new URL(location.href);
    for (const [key, value] of [["q", search.value], ["category", category.value], ["status", status.value]]) {
      if (value) url.searchParams.set(key, value);
      else url.searchParams.delete(key);
    }
    history.replaceState(null, "", url);
    render();
  }

  function updateCategories() {
    const value = category.value;
    const categories = new Set(data.filter(t => t.category).map(t => t.category));
    if (value.startsWith("name:")) categories.add(value.slice(5));
    category.replaceChildren(new Option("All categories", ""), new Option("Uncategorized", "none"));
    for (const item of [...categories].sort()) category.add(new Option(item, "name:" + item));
    category.value = value;
  }

  async function refresh() {
    const version = ++generation;
    refreshButton.disabled = true;
    const connection = find("#instance-status");
    feedback(connection, data === null ? "Connecting…" : "Refreshing " + instance + "…");
    try {
      const name = await activeInstance();
      if (version !== generation) return;
      instance = name;
      openAdd.disabled = false;
      const latest = await fetchTorrents(name);
      if (version !== generation) return;
      data = latest;
      updateCategories();
      const time = find("#last-refresh");
      const now = new Date();
      time.dateTime = now.toISOString();
      time.textContent = now.toLocaleTimeString();
      find(".list-footer").hidden = false;
      feedback(connection, name + " · Connected");
      render();
      details.refreshIfIdle();
      return latest;
    } catch (error) {
      if (version !== generation) return;
      feedback(connection, (instance ? instance + " · " : "") + error.message, true);
      if (data === null) feedback(message, "Could not load torrents.", true);
    } finally {
      if (version === generation) refreshButton.disabled = false;
    }
  }

  quickViews.forEach(button => button.addEventListener("click", () => {
    status.value = status.value === button.dataset.view ? "" : button.dataset.view;
    filtersChanged();
  }));
  find("#clear-filters").onclick = () => {
    search.value = category.value = status.value = "";
    filtersChanged();
  };
  search.oninput = category.onchange = status.onchange = filtersChanged;
  refreshButton.onclick = refresh;
  desktop.addEventListener("change", selection);
  openAdd.onclick = () => addDialog.showModal();
  find("#close-add").onclick = () => addDialog.close();
  addDialog.addEventListener("close", () => openAdd.focus());
  addDialog.addEventListener("cancel", event => {
    if (addForm.querySelector("[type=submit]").disabled) event.preventDefault();
  });
  addForm.onsubmit = async event => {
    event.preventDefault();
    const submit = addForm.querySelector("[type=submit]");
    if (submit.disabled || !instance) return;
    const source = addForm.elements.source;
    const notice = find("#add-feedback");
    submit.disabled = source.disabled = find("#close-add").disabled = true;
    feedback(notice, "Submitting link…");
    try {
      const outcome = await api("torrents/add", {method: "POST", params: {client_name: instance}, body: {magnet: source.value}});
      const latest = await refresh();
      const visible = outcome.hash && latest?.some(t => t.hash === outcome.hash);
      feedback(notice, visible ? "Torrent added to the instance." : "Link accepted. Refresh the list to check when the torrent appears.");
      source.value = "";
    } catch (error) {
      const uncertain = !error.status || error.status >= 500;
      if (uncertain) await refresh();
      feedback(notice, error.message + (uncertain ? " Check the list before submitting again." : ""), true);
    } finally {
      submit.disabled = source.disabled = find("#close-add").disabled = false;
    }
  };
  render();
  refresh();
})();
