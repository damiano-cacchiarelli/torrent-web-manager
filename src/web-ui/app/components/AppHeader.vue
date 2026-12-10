<script setup>
import { onMounted, onUnmounted, ref, watch, watchEffect } from "vue";
import { api } from "../api.js";
import { language, languages, setLanguage, t } from "../i18n.js";

const props = defineProps({ page: String, torrentsHref: { type: String, default: "/" } });
const pageTitles = { torrents: "nav.torrents", tasks: "nav.tasks", details: "details.title" };
watchEffect(() => { document.title = t(pageTitles[props.page]) + " – Torrent Web Manager"; });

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
      <nav :aria-label="t('header.workspace')">
        <a :href="torrentsHref" :aria-current="page === 'torrents' ? 'page' : undefined">{{ t("nav.torrents") }}</a>
        <a href="/tasks.html" :aria-current="page === 'tasks' ? 'page' : undefined">{{ t("nav.tasks") }}</a>
      </nav>
      <div class="header-preferences">
        <label class="header-control"><span aria-hidden="true">{{ t("header.language") }}</span>
          <select :aria-label="t('header.language')" data-language :value="language" @change="setLanguage($event.target.value)">
            <option v-for="option in languages" :key="option.code" :value="option.code" :lang="option.code">{{ option.label }}</option>
          </select>
        </label>
        <label class="header-control appearance-control"><span aria-hidden="true">{{ t("header.appearance") }}</span>
          <select :aria-label="t('header.appearance')" data-theme-appearance :value="appearance" @change="saveAppearance">
            <option v-for="mode in modes" :key="mode" :value="mode">{{ t("header.theme." + mode) }}</option>
          </select>
        </label>
      </div>
      <a class="app-version" :href="repository" :aria-label="version ? t('header.version', { version }) : undefined">
        {{ version || "GitHub" }}
      </a>
    </div>
  </header>
</template>
