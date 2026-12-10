export async function api(path, {method = "GET", params = {}, body, signal} = {}) {
  const url = new URL("/api/" + path, location.origin);
  url.search = new URLSearchParams(params);
  let response;
  try {
    response = await fetch(url, {
      method, signal, cache: "no-store",
      headers: body ? {"Content-Type": "application/json"} : {},
      body: body ? JSON.stringify(body) : undefined
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error("Service unavailable. Refresh to check the current state.");
  }
  const result = await response.json().catch(error => {
    if (error.name === "AbortError") throw error;
    return null;
  });
  if (!response.ok || result == null) {
    const detail = result?.detail;
    const message = Array.isArray(detail) ? detail.map(item => item.msg).join(". ") : detail;
    const error = new Error(message || "Unexpected service response. Refresh and try again.");
    error.status = response.status;
    throw error;
  }
  return result;
}

export async function activeInstance(signal) {
  const instance = await api("instance", {signal});
  if (!instance.name) throw new Error(instance.detail || "Configure a qBittorrent instance.");
  return instance.name;
}

export function fetchTorrents(clientName, signal) {
  return api("torrents", {params: {client_name: clientName}, signal});
}

export function getTorrent(hash, clientName, signal) {
  return api("torrents/" + encodeURIComponent(hash), {params: {client_name: clientName}, signal});
}

export function torrentAction(hash, clientName, action, body) {
  return api("torrents/" + encodeURIComponent(hash) + "/" + action,
             {method: "POST", params: {client_name: clientName}, body});
}
