<script setup>
import { onMounted, onUnmounted, ref, watch } from "vue";
import { api } from "../api.js";

defineProps({ page: String });

const storageKey = "torrent-web-manager.theme";
const repository = "https://github.com/damiano-cacchiarelli/torrent-web-manager";
const system = matchMedia("(prefers-color-scheme: dark)");
const modes = ["system", "light", "dark"];
const version = ref("");
const versionRequest = new AbortController();

function readAppearance() {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey))?.appearance;
    if (modes.includes(saved)) return saved;
  } catch {
    // Theme controls remain available when storage is disabled.
  }
  return "system";
}

const appearance = ref(readAppearance());

function applyTheme() {
  document.documentElement.dataset.mode = appearance.value === "system"
    ? (system.matches ? "dark" : "light")
    : appearance.value;
}

function saveAppearance(event) {
  appearance.value = event.target.value;
  try {
    localStorage.setItem(storageKey, JSON.stringify({ appearance: appearance.value }));
  } catch {
    // The preference still applies for this page.
  }
}

function restoreAppearance(event) {
  if (event.key === storageKey || event.key === null) appearance.value = readAppearance();
}

async function loadVersion() {
  try {
    const result = await api("version", { signal: versionRequest.signal });
    if (typeof result.version === "string" && !versionRequest.signal.aborted) {
      version.value = result.version.trim();
    }
  } catch {
    // Keep the GitHub link available when the version endpoint is offline.
  }
}

watch(appearance, applyTheme, { immediate: true });
onMounted(() => {
  system.addEventListener("change", applyTheme);
  window.addEventListener("storage", restoreAppearance);
  void loadVersion();
});
onUnmounted(() => {
  system.removeEventListener("change", applyTheme);
  window.removeEventListener("storage", restoreAppearance);
  versionRequest.abort();
});
</script>

<template>
  <header class="app-header">
    <div class="app-width app-header-content">
      <a class="app-brand" href="/"><span class="app-mark" aria-hidden="true">↓</span> Torrent Web Manager</a>
      <nav aria-label="Workspace">
        <a href="/" :aria-current="page === 'torrents' ? 'page' : undefined">Torrents</a>
        <a href="/tasks.html" :aria-current="page === 'tasks' ? 'page' : undefined">Media tasks</a>
      </nav>
      <label class="theme-control"><span aria-hidden="true">Appearance</span>
        <select aria-label="Appearance" data-theme-appearance :value="appearance" @change="saveAppearance">
          <option value="system">System</option><option value="light">Light</option><option value="dark">Dark</option>
        </select>
      </label>
      <a class="app-version" :href="repository" :aria-label="version ? 'Version ' + version + ' on GitHub' : undefined">
        {{ version || "GitHub" }}
      </a>
    </div>
  </header>
</template>
