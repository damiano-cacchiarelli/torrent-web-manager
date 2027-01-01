import { apiFeedback, msg, renderMessage } from "./i18n.js";

function serviceError(feedback, status) {
  const error = new Error(renderMessage(feedback));
  error.feedback = feedback;
  error.status = status;
  return error;
}

export async function api(path, {method = "GET", params = {}, body, signal, validate} = {}) {
  const url = new URL("/api/" + path, location.origin);
  url.search = new URLSearchParams(params);
  const multipart = body instanceof FormData;
  let response;
  try {
    response = await fetch(url, {
      method, signal, cache: "no-store",
      headers: body && !multipart ? {"Content-Type": "application/json"} : {},
      body: multipart ? body : body ? JSON.stringify(body) : undefined
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw serviceError(msg("api.unavailable"));
  }
  const result = await response.json().catch(error => {
    if (error.name === "AbortError") throw error;
    return null;
  });
  const detail = result?.detail;
  const hasErrorDetail = (typeof detail === "string" && detail.length > 0) || Array.isArray(detail);
  const unexpected = validate && (response.ok ? !validate(result) : !hasErrorDetail);
  if (unexpected || !response.ok || result == null) {
    const error = serviceError(apiFeedback(detail), response.status);
    if (unexpected) {
      error.unexpected = true;
      const contentType = response.headers.get("content-type")?.split(";", 1)[0].trim();
      console.warn("Unexpected API response", {
        method, path, status: response.status,
        contentType: /^[\w.+-]+\/[\w.+-]+$/.test(contentType || "") ? contentType : null,
        response: result == null ? "missing JSON" : "unrecognized JSON",
      });
    }
    throw error;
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

export function getLocationContents(hash, clientName, path, includeFiles, signal) {
  return api("torrents/" + encodeURIComponent(hash) + "/location/contents", {
    params: { client_name: clientName, path, include_files: includeFiles },
    signal,
    validate: result => typeof result?.path === "string" && Array.isArray(result.parents)
      && Array.isArray(result.folders) && Array.isArray(result.files),
  });
}

export function torrentAction(hash, clientName, action, body) {
  return api("torrents/" + encodeURIComponent(hash) + "/" + action,
             {method: "POST", params: {client_name: clientName}, body});
}
