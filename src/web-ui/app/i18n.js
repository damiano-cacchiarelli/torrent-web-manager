import { ref, watch } from "vue";
import en from "./locales/en.json";
import it from "./locales/it.json";

const storageKey = "torrent-web-manager.language";
const defaultLanguage = "en";
const dictionaries = { en, it };

function readLanguage() {
  try {
    const saved = localStorage.getItem(storageKey);
    if (Object.hasOwn(dictionaries, saved)) return saved;
  } catch {
    // The preference still works for the open page.
  }
  return defaultLanguage;
}

export const language = ref(readLanguage());
export const languages = Object.entries(dictionaries).map(([code, dictionary]) => ({
  code, label: dictionary["language.name"],
}));

export function setLanguage(code) {
  if (!Object.hasOwn(dictionaries, code)) return;
  language.value = code;
  try {
    localStorage.setItem(storageKey, code);
  } catch {
    // The preference still works for the open page.
  }
}

window.addEventListener("storage", event => {
  if (event.key === storageKey || event.key === null) language.value = readLanguage();
});
window.addEventListener("pageshow", event => {
  if (event.persisted) language.value = readLanguage();
});

watch(language, code => { document.documentElement.lang = code; }, { immediate: true });

export function t(key, values = {}, fallback = key) {
  const template = dictionaries[language.value][key] ?? en[key] ?? fallback;
  return template.replace(/\{(\w+)\}/g, (placeholder, name) =>
    Object.hasOwn(values, name) ? renderMessage(values[name]) : placeholder);
}

// Keep feedback translatable even if the user switches languages after it appears.
export function msg(key, values) {
  return { key, values };
}

export function renderMessage(message) {
  if (Array.isArray(message)) return message.filter(Boolean).map(renderMessage).join(" ");
  if (message?.key) return t(message.key, message.values);
  return String(message ?? "");
}

export function torrentState(state) {
  const rawState = state === "pausedUP" ? "stoppedUP" : state === "pausedDL" ? "stoppedDL" : state;
  return t("state." + rawState, {}, t("state.unknown"));
}

const apiKeys = new Map(Object.entries(en)
  .filter(([key, text]) => key.startsWith("api.") && !text.includes("{"))
  .map(([key, text]) => [text, key]));

export function apiFeedback(detail) {
  if (Array.isArray(detail)) {
    return detail.map(item => item.msg === "Value error, " + en["api.invalidMagnet"]
      ? msg("api.invalidMagnet") : msg("api.invalidInput", { field: (item.loc || []).slice(1).join(".") }));
  }
  if (apiKeys.has(detail)) return msg(apiKeys.get(detail));
  if (typeof detail !== "string" || !detail) return msg("api.unexpected");
  const variable = /^Set the environment variable (.+) and restart the service\.$/.exec(detail);
  if (variable) return msg("api.environmentVariable", { variable: variable[1] });
  const field = /^Invalid configuration\. Check (.+) and the example configuration\.$/.exec(detail);
  if (field) return msg("api.configurationField", { field: field[1] });
  return detail;
}
