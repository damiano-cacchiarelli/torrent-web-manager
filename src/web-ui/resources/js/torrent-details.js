function createTorrentDetails(panel, headingTag = "h2") {
  panel.innerHTML = `
    <header class="detail-heading"></header>
    <p class="view-message" data-read role="status"></p>
    <div class="detail-summary" hidden>
      <dl class="torrent-info">
        <div><dt>Progress</dt><dd class="torrent-meter"><progress max="100" aria-label="Torrent progress"></progress><span data-percent></span></dd></div>
        <div><dt>Status</dt><dd data-state></dd></div>
        <div class="torrent-info-path"><dt>Save path</dt><dd><code data-path></code></dd></div>
      </dl>
    </div>
    <div class="detail-actions" hidden>
      <button class="app-button" data-refresh type="button">Refresh</button>
      <button class="app-button app-button-primary" data-recheck type="button">Recheck</button>
      <button class="app-button" data-location type="button">Reuse existing data</button>
      <a class="detail-page-link" hidden>Open page →</a>
    </div>
    <p class="view-message operation-message" data-operation role="status"></p>
    <form class="change-form" hidden>
      <h3></h3>
      <p class="view-message" data-help></p>
      <div class="field"><span data-current-label></span><code data-current></code></div>
      <label class="field"><span data-new-label></span><input name="proposal" required aria-describedby="change-error"></label>
      <p class="view-message" id="change-error" role="status"></p>
      <div class="action-row"><button class="app-button" data-cancel type="button">Cancel</button>
        <button class="app-button app-button-primary" type="submit"></button></div>
    </form>
    <section class="detail-files" hidden>
      <div class="files-heading"><h2>Files</h2><span data-file-count></span></div>
      <ul class="file-list"></ul><p class="view-message" data-empty-files>No files to display.</p>
    </section>`;

  const find = selector => panel.querySelector(selector);
  const title = element(headingTag);
  find(".detail-heading").append(title);
  const read = find("[data-read]");
  const notice = find("[data-operation]");
  const refresh = find("[data-refresh]");
  const recheck = find("[data-recheck]");
  const locationButton = find("[data-location]");
  const form = find("form");
  const input = form.elements.proposal;
  const submit = form.querySelector("[type=submit]");
  const cancel = find("[data-cancel]");
  const pageLink = find(".detail-page-link");
  const pending = new Set();
  const checks = new Map();
  let hash, instance, key, request, timer, torrent, editor, fresh = false;

  function remember(id, check) {
    if (check) checks.set(id, check);
    else checks.delete(id);
    try {
      if (check) sessionStorage.setItem(id, JSON.stringify(check));
      else sessionStorage.removeItem(id);
    } catch { /* The current page also keeps its own state. */ }
  }

  function updateControls() {
    const busy = pending.has(key);
    const tracking = checks.get(key);
    const checking = torrent?.state_group === "Checking";
    find(".detail-actions").hidden = !hash;
    refresh.disabled = Boolean(request) || busy;
    recheck.disabled = !fresh || busy || checking || Boolean(tracking) || !form.hidden;
    locationButton.disabled = recheck.disabled;
    form.querySelectorAll("button, input").forEach(control => control.disabled = busy);
    submit.disabled = busy || !fresh;
    for (const button of find(".file-list").querySelectorAll("button")) {
      button.disabled = !fresh || busy || checking || Boolean(tracking) || !form.hidden;
    }
  }

  function renderFiles(files) {
    const list = find(".file-list");
    list.replaceChildren();
    const folders = new Set();
    function add(kind, path, file) {
      const row = element("li");
      const name = element("button", "path-button", path);
      name.type = "button";
      name.setAttribute("aria-label", "Rename " + kind + " " + path);
      name.onclick = () => edit({kind, old_path: path, file_index: file?.index}, name);
      row.append(name, element("span", "", file ? Math.round(file.progress * 100) + "%" : "Folder"));
      list.append(row);
    }
    for (const file of files) {
      const parts = file.name.split("/");
      for (let i = 1; i < parts.length; i++) {
        const path = parts.slice(0, i).join("/");
        if (!folders.has(path)) { folders.add(path); add("folder", path); }
      }
      add("file", file.name, file);
    }
    find("[data-file-count]").textContent = String(files.length);
    find("[data-empty-files]").hidden = Boolean(files.length);
  }

  function render(data) {
    const previous = torrent;
    torrent = data;
    fresh = true;
    title.textContent = data.name;
    const percent = Math.round(data.progress * 100);
    find("[data-percent]").textContent = percent + "%";
    find("progress").value = percent;
    find("[data-state]").textContent = data.state;
    find("[data-path]").textContent = data.save_path;
    find(".detail-summary").hidden = find(".detail-files").hidden = false;
    if (!previous || JSON.stringify(previous.files) !== JSON.stringify(data.files)) renderFiles(data.files || []);
  }

  function track(data) {
    let check = checks.get(key);
    const active = ["checkingDL", "checkingUP"].includes(data.state);
    if (check?.location) {
      const normalize = path => {
        const windows = /^(?:[A-Za-z]:|[/\\]{2})/.test(path);
        return windows ? path.replaceAll("\\", "/").replace(/\/$/, "").toLowerCase() : path.replace(/\/$/, "");
      };
      if (normalize(data.save_path) === normalize(check.location) && data.state !== "moving") {
        if (data.state_group !== "Checking") {
          // The backend revalidates the confirmed path before submitting the check.
          void mutate("location", {location: data.save_path, current_path: data.save_path});
          return;
        }
        check = {started: Date.now(), seen: active};
        remember(key, check);
      } else if (Date.now() - check.started > 30 * 60 * 1000) {
        feedback(notice, "Location still unconfirmed. Review the save path before retrying.");
        remember(key, null);
        return;
      } else {
        feedback(notice, "Waiting for qBittorrent to confirm the new location.");
        timer = setTimeout(load, 1200);
        return;
      }
    }
    if (data.state_group === "Checking") {
      if (!check) check = {started: Date.now(), seen: false, external: true};
      if (active) check.seen = true;
      remember(key, check);
      feedback(notice, active ? "Checking torrent data · " + Math.round(data.progress * 100) + "%" : "Check pending · " + data.state);
    } else if (!check) {
      return;
    } else if (check.seen && ["Stopped", "Queued", "Seeding", "Downloading", "Error"].includes(data.state_group)) {
      let outcome = "Check ended. The amount of verified data is unknown.";
      if (data.state === "error") outcome = "Check ended with a qBittorrent error. Review the torrent and its path.";
      else if (data.state === "missingFiles") outcome = "Check finished. Data is missing.";
      else if (data.pieces_num > 0 && data.pieces_have >= 0 && data.pieces_have != null) {
        outcome = data.pieces_have === data.pieces_num ? "Check finished. All data is complete." : "Check finished. Data is incomplete.";
      }
      feedback(notice, outcome);
      remember(key, null);
      return;
    } else if ((check.external && !check.seen) || Date.now() - check.started >= (check.seen ? 30 * 60 * 1000 : 15000)) {
      feedback(notice, "Check outcome unconfirmed. Refresh to inspect the current client state.");
      remember(key, null);
      return;
    } else {
      feedback(notice, "Recheck requested. Waiting for qBittorrent to report the check.");
    }
    timer = setTimeout(load, 1200);
  }

  async function load() {
    clearTimeout(timer);
    if (!hash) return;
    request?.abort();
    const controller = new AbortController();
    request = controller;
    if (!checks.has(key)) feedback(read, torrent ? "Refreshing details…" : "Loading details…");
    updateControls();
    try {
      const data = await getTorrent(hash, instance, controller.signal);
      if (request !== controller) return;
      render(data);
      feedback(read);
      track(data);
      return data;
    } catch (error) {
      if (request !== controller || error.name === "AbortError") return;
      fresh = false;
      feedback(read, error.message, true);
      if (checks.has(key)) feedback(notice, "Check outcome unconfirmed. Refresh to reconnect.");
      if (error.status === 404) remember(key, null);
    } finally {
      if (request === controller) {
        request = null;
        updateControls();
      }
    }
  }

  function select(nextHash, name, href, clientName) {
    if (nextHash === hash && instance === clientName && title.textContent) {
      if (href) pageLink.href = href;
      return;
    }
    clearTimeout(timer);
    request?.abort();
    request = null;
    hash = nextHash;
    instance = clientName;
    key = JSON.stringify(["torrent-check", instance, hash]);
    try {
      const saved = JSON.parse(sessionStorage.getItem(key));
      if (saved?.started && !checks.has(key)) checks.set(key, saved);
    } catch { /* A new selection can always be read from the client. */ }
    torrent = editor = null;
    fresh = false;
    title.textContent = name || "Torrent details";
    pageLink.hidden = !href;
    if (href) pageLink.href = href;
    find(".detail-summary").hidden = find(".detail-files").hidden = form.hidden = true;
    feedback(notice);
    updateControls();
    if (hash) load();
    else feedback(read, "No torrent selected.");
  }

  function edit(change, opener) {
    editor = {...change, opener};
    const moving = change.kind === "location";
    form.hidden = false;
    find("h3").textContent = moving ? "Reuse existing data" : "Rename " + change.kind;
    feedback(find("[data-help]"), moving ? "Use a directory on the qBittorrent host. qBittorrent may move existing files there and create the directory."
      + (torrent.auto_tmm ? " Changing the location switches this torrent to manual management." : "") : "");
    find("[data-current-label]").textContent = moving ? "Current save path" : "Current path";
    find("[data-current]").textContent = change.old_path;
    find("[data-new-label]").textContent = moving ? "Existing data directory" : "Proposed name";
    input.value = moving ? change.old_path : change.old_path.split("/").pop();
    submit.textContent = moving ? "Use location and recheck" : "Rename";
    feedback(find("#change-error"));
    updateControls();
    input.focus();
    if (!moving) input.select();
  }

  function closeEditor() {
    const opener = editor?.opener;
    editor = null;
    form.hidden = true;
    updateControls();
    if (opener?.isConnected && !opener.disabled) opener.focus();
    else refresh.focus();
  }

  async function mutate(action, body) {
    const id = key;
    if (pending.has(id)) return;
    clearTimeout(timer);
    request?.abort();
    request = null;
    pending.add(id);
    const checking = action !== "rename";
    if (checking) remember(id, {started: Date.now(), seen: false});
    feedback(notice, action === "location" ? "Requesting location and check…" : action === "rename" ? "Requesting rename…" : "Sending recheck request…");
    updateControls();
    let result, failure;
    try {
      result = await torrentAction(hash, instance, action, body);
      if (result.outcome === "location_pending") remember(id, {location: result.path, started: Date.now()});
    } catch (error) {
      failure = error;
      if (checking && error.status && error.status < 500) remember(id, null);
    } finally {
      pending.delete(id);
    }
    if (key !== id) return;
    if (!failure && editor) closeEditor();
    const current = await load();
    if (key !== id) return;
    if (failure) {
      const target = !form.hidden ? find("#change-error") : notice;
      let text = failure.message;
      if (action === "location") text += " Review the reported save path before retrying.";
      feedback(target, text, true);
    } else if (result.outcome === "check_unconfirmed") feedback(notice, result.detail, true);
    else if (action === "rename") {
      const changed = current?.files.some(file => file.name === result.path || file.name.startsWith(result.path + "/"));
      feedback(notice, changed ? "Rename confirmed by qBittorrent." : "Rename requested. Refresh to confirm the new path.");
    } else if (action === "location" && result.outcome === "accepted" && checks.has(id)) {
      feedback(notice, "Location confirmed. " + notice.textContent);
    }
    updateControls();
  }

  refresh.onclick = load;
  recheck.onclick = () => mutate("recheck");
  locationButton.onclick = () => edit({kind: "location", old_path: torrent.save_path}, locationButton);
  cancel.onclick = closeEditor;
  form.onsubmit = event => {
    event.preventDefault();
    if (!editor || submit.disabled) return;
    const {kind, old_path, file_index} = editor;
    if (kind === "location") mutate("location", {current_path: old_path, location: input.value});
    else mutate("rename", {kind, old_path, file_index, new_name: input.value});
  };
  window.addEventListener("pagehide", () => {
    clearTimeout(timer);
    request?.abort();
    request = null;
  });
  window.addEventListener("pageshow", event => { if (event.persisted && hash) load(); });
  function refreshIfIdle() {
    if (hash && !request && !pending.has(key) && !checks.has(key) && !editor) return load();
  }
  return {select, refreshIfIdle};
}

(async () => {
  const panel = document.querySelector(".detail-page [data-torrent-details]");
  if (!panel) return;
  const params = new URLSearchParams(location.search);
  const filters = dashboardParams().toString();
  document.querySelector(".app-back").href = filters ? "/?" + filters : "/";
  const details = createTorrentDetails(panel, "h1");
  const hash = params.get("id");
  if (!hash) { details.select(null); return; }
  try {
    const instance = params.get("client_name") || await activeInstance();
    details.select(hash, null, null, instance);
  } catch (error) {
    details.select(null);
    feedback(panel.querySelector("[data-read]"), error.message, true);
  }
})();
