$(document).ready(function () {
  printVersion();
  loadTorrents();
});

function printVersion() {
  version()
    .done((res) => {
      console.log("Version:", `${res?.app_name} - ${res?.version}`);
    })
    .fail(() => alert("Failed to load torrents"));
}

function loadTorrents() {
  fetchTorrents()
    .done(renderTorrents)
    .fail(() => alert("Failed to load torrents"));
}

function renderTorrents(torrents) {
  const tableBody = $("#torrent-table tbody");
  tableBody.empty();

  torrents.forEach((t) => {

    let row = $("<tr>").attr("onclick", `redirectToPage('torrent-details.html?id=${t.hash}')`);

    $("<td>").text(t.name).appendTo(row);
    $("<td>").attr('class', 'text-center').text(`${Math.round(t.progress * 100)}%`).appendTo(row);
    $("<td>").attr('class', 'text-center').text(t.state).appendTo(row);
    $("<td>").attr('class', 'text-center').text(t.category || "-").appendTo(row);

    row.appendTo(tableBody);
  });
}
