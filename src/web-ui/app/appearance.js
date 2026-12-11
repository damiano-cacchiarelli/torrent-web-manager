import { ref, watch } from "vue";

const storageKey = "torrent-web-manager.theme";
const system = matchMedia("(prefers-color-scheme: dark)");
export const modes = ["system", "light", "dark"];

function readAppearance() {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey))?.appearance;
    if (modes.includes(saved)) return saved;
  } catch {
    // Theme controls remain available when storage is disabled.
  }
  return "system";
}

export const appearance = ref(readAppearance());

function applyTheme() {
  document.documentElement.dataset.mode = appearance.value === "system"
    ? (system.matches ? "dark" : "light")
    : appearance.value;
}

export function setAppearance(mode) {
  if (!modes.includes(mode)) return;
  appearance.value = mode;
  try {
    localStorage.setItem(storageKey, JSON.stringify({ appearance: mode }));
  } catch {
    // The preference still applies for this page.
  }
}

watch(appearance, applyTheme, { immediate: true, flush: "sync" });
system.addEventListener("change", applyTheme);
window.addEventListener("storage", event => {
  if (event.key === storageKey || event.key === null) appearance.value = readAppearance();
});
