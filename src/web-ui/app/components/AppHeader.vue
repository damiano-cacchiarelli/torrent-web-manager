<script setup>
import { nextTick, onMounted, onUnmounted, ref, watchEffect } from "vue";
import { api } from "../api.js";
import "../appearance.js";
import { language, languages, setLanguage, t } from "../i18n.js";

const props = defineProps({ page: String, torrentsHref: { type: String, default: "/" } });
const pageTitles = { torrents: "nav.torrents", tasks: "nav.tasks", details: "details.title", settings: "nav.settings" };
watchEffect(() => { document.title = t(pageTitles[props.page]) + " – Torrent Web Manager"; });

const destinations = [
  { page: "torrents", icon: "M4 5h16v14H4z M8 10h8 M8 14h8" },
  { page: "tasks", href: "/tasks.html", icon: "M4 5h16v14H4z M8 12l3 3 5-6" },
  { page: "settings", href: "/settings.html", icon: "M4 7h3m4 0h9M4 17h9m4 0h3M7 4v6m10 4v6" }
];
const repository = "https://github.com/damiano-cacchiarelli/torrent-web-manager";
const compactQuery = matchMedia("(max-width: 54rem)");
const compact = ref(compactQuery.matches);
const drawer = ref(null);
const nav = ref(null);
const opener = ref(null);
const version = ref("");
const versionRequest = new AbortController();

function current(destination) {
  if (props.page === destination.page) return "page";
  if (props.page === "details" && destination.page === "torrents") return "location";
  return undefined;
}

async function updateLayout(event) {
  const focused = nav.value?.contains(document.activeElement) || drawer.value?.open
    || document.activeElement === opener.value;
  if (!event.matches && drawer.value?.open) drawer.value.close();
  compact.value = event.matches;
  if (!focused) return;
  await nextTick();
  if (compact.value) opener.value?.focus();
  else nav.value?.querySelector("[aria-current]")?.focus();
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

onMounted(() => {
  compactQuery.addEventListener("change", updateLayout);
  void loadVersion();
});
onUnmounted(() => {
  compactQuery.removeEventListener("change", updateLayout);
  versionRequest.abort();
});
</script>

<template>
  <header class="app-sidebar">
    <div class="app-sidebar-header">
      <a class="app-brand" :href="torrentsHref">
        <span class="app-mark" aria-hidden="true">↓</span>
        <span>Torrent <small>Web Manager</small></span>
      </a>
      <button v-if="compact" ref="opener" class="app-menu-button" type="button" aria-haspopup="dialog"
              aria-controls="app-nav-dialog" @click="drawer.showModal()">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16" /></svg>
        {{ t("nav.menu") }}
      </button>
    </div>
    <div id="desktop-navigation"></div>
  </header>
  <div class="app-header">
    <div class="app-header-content">
      <div class="app-header-location">{{ t(pageTitles[page]) }}</div>
      <label class="header-control"><span>{{ t("header.language") }}</span>
        <select data-language :value="language" @change="setLanguage($event.target.value)">
          <option v-for="option in languages" :key="option.code" :value="option.code" :lang="option.code">{{ option.label }}</option>
        </select>
      </label>
      <a class="app-version" :href="repository" :aria-label="version ? t('header.version', { version }) : undefined">
        {{ version || "GitHub" }}
      </a>
    </div>
  </div>
  <dialog ref="drawer" id="app-nav-dialog" class="app-nav-drawer" aria-labelledby="app-nav-title"
          @close="compact && opener?.focus()">
    <header class="app-nav-heading">
      <h2 id="app-nav-title">{{ t("nav.menu") }}</h2>
      <button class="app-button" type="button" autofocus @click="drawer.close()">{{ t("common.close") }}</button>
    </header>
    <div id="mobile-navigation"></div>
  </dialog>
  <Teleport :to="compact ? '#mobile-navigation' : '#desktop-navigation'" defer>
    <nav ref="nav" class="app-nav" :aria-label="t('header.workspace')">
      <a v-for="destination in destinations" :key="destination.page"
         :href="destination.href || torrentsHref" :aria-current="current(destination)">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path :d="destination.icon" /></svg>
        {{ t(pageTitles[destination.page]) }}
      </a>
    </nav>
  </Teleport>
</template>
