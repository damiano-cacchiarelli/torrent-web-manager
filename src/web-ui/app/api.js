import { apiFeedback, msg, renderMessage } from "./i18n.js";

function serviceError(feedback, status) {
  const error = new Error(renderMessage(feedback));
  error.feedback = feedback;
  error.status = status;
  return error;
}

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
    throw serviceError(msg("api.unavailable"));
  }
  const result = await response.json().catch(error => {
    if (error.name === "AbortError") throw error;
    return null;
  });
  if (!response.ok || result == null) {
    throw serviceError(apiFeedback(result?.detail), response.status);
  }
  return result;
}

export async function activeInstance(signal) {
  const instance = await api("instance", {signal});
  if (!instance.name) throw serviceError(instance.detail ? apiFeedback(instance.detail) : msg("api.configure"));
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
