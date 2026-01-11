$(document).ready(function () {
  const params = new URLSearchParams(window.location.search);
  const hash = params.get("id");

  loadTorrent(hash);

  $("#btn-refresh").click(() => loadTorrent(hash));
  $("#btn-recheck").click(() => recheckTorrent(hash));
});

function loadTorrent(hash) {
  getTorrent(hash).done(renderTorrent);
}

function renderTorrent(t) {
  $("#torrent-name").text(t.name);
  $("#torrent-progress").text(Math.round(t.progress * 100) + "%");
  $("#torrent-state").text(t.state);
  $("#torrent-path").text(t.save_path);

  const list = $("#file-list");
  list.empty();

  t.files.forEach(f => {
    list.append(`
      <li class="list-group-item d-flex justify-content-between">
        <span class="text-break">${f.name}</span>
        <span>${Math.round(f.progress * 100)}%</span>
      </li>
    `);
  });
}
