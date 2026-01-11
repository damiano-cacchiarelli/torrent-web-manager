const CLIENT_NAME = "QBIT_HOME";
const API_BASE = "/api";
const API_TORRENTS = `${API_BASE}/torrents`;

function version() {
  return $.get(`${API_BASE}/version`);
}

function fetchTorrents(clientName = CLIENT_NAME) {
  return $.get(`${API_TORRENTS}`, { client_name: clientName });
}

function getTorrent(hash, clientName = CLIENT_NAME) {
  return $.get(`${API_TORRENTS}/${hash}`, { client_name: clientName });
}

function recheckTorrent(hash, clientName = CLIENT_NAME) {
  return $.post(`${API_TORRENTS}/${hash}/recheck?client_name=${clientName}`);
}
