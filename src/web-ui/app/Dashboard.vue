<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from "vue";
import { activeInstance, fetchTorrents } from "./api.js";
import { dashboardKeys, dashboardParams } from "./dashboard-query.js";
import { language, msg, t, torrentState } from "./i18n.js";
import AddTorrent from "./components/AddTorrent.vue";
import AppHeader from "./components/AppHeader.vue";
import StatusMessage from "./components/StatusMessage.vue";
import TorrentDetails from "./components/TorrentDetails.vue";

const groups = ["Error", "Checking", "Seeding", "Downloading", "Stopped", "Queued", "Moving", "Other"];
const quickViews = [
  { value: "", label: "dashboard.allTorrents" },
  { value: "Downloading", label: "group.Downloading" },
  { value: "Seeding", label: "group.Seeding" },
  { value: "Error", label: "dashboard.errors" }
];
const pageSizes = [20, 50, 100];
const params = dashboardParams();
const query = ref(params.get("q") || "");
const category = ref(params.get("category") || "");
const status = ref(groups.includes(params.get("status")) ? params.get("status") : "");
const showFilters = ref(Boolean(category.value || status.value));
const requestedPage = Number(params.get("page"));
const page = ref(Number.isSafeInteger(requestedPage) && requestedPage > 0 ? requestedPage : 1);
const requestedSize = Number(params.get("size"));
const size = ref(pageSizes.includes(requestedSize) ? requestedSize : pageSizes[0]);
const selectedHash = ref(new URLSearchParams(location.search).get("id"));
const desktopQuery = matchMedia("(width > 64rem)");
const desktop = ref(desktopQuery.matches);
const details = ref(null);
const instance = ref();
const configuredInstance = ref();
const torrents = ref(null);
const lastRefresh = ref(null);
const connection = ref({ message: msg("dashboard.connecting") });
const refreshing = ref(false);
const loadFailed = ref(false);
let request;

const categories = computed(() => {
  const names = new Set((torrents.value || []).map(torrent => torrent.category).filter(Boolean));
  if (category.value.startsWith("name:")) names.add(category.value.slice(5));
  return [...names].sort();
});
const filteredTorrents = computed(() => {
  const search = query.value.trim().toLocaleLowerCase();
  return (torrents.value || []).filter(torrent => torrent.name.toLocaleLowerCase().includes(search)
    && (!category.value || category.value === (torrent.category ? "name:" + torrent.category : "none"))
    && (!status.value || status.value === torrent.state_group));
});
const totalPages = computed(() => Math.max(1, Math.ceil(filteredTorrents.value.length / size.value)));
const visibleTorrents = computed(() => {
  const start = (page.value - 1) * size.value;
  return filteredTorrents.value.slice(start, start + size.value);
});
const listParams = computed(() => {
  const search = new URLSearchParams();
  for (const [key, value] of [["q", query.value], ["category", category.value], ["status", status.value],
    ["page", page.value > 1 ? page.value : ""], ["size", size.value !== pageSizes[0] ? size.value : ""]]) {
    if (value) search.set(key, value);
  }
  return search;
});
const selected = computed(() => desktop.value
  ? visibleTorrents.value.find(torrent => torrent.hash === selectedHash.value) || visibleTorrents.value[0]
  : undefined);
const hasFilters = computed(() => Boolean(query.value || category.value || status.value));
const filterCount = computed(() => Number(Boolean(category.value)) + Number(Boolean(status.value)));
const statusCounts = computed(() => {
  const counts = {};
  for (const torrent of torrents.value || []) {
    counts[torrent.state_group] = (counts[torrent.state_group] || 0) + 1;
  }
  return counts;
});
const listNotice = computed(() => {
  if (torrents.value === null) return msg(loadFailed.value ? "dashboard.loadError" : "dashboard.loading");
  if (filteredTorrents.value.length) return "";
  return msg(torrents.value.length ? "dashboard.noMatches" : "dashboard.empty");
});
const count = computed(() => {
  const total = torrents.value?.length || 0;
  const visible = filteredTorrents.value.length;
  const label = t(total === 1 ? "dashboard.torrent" : "dashboard.torrents", { total });
  return visible === total ? label : t("dashboard.filteredCount", { visible, total: label });
});

function detailsHref(torrent) {
  const search = new URLSearchParams(listParams.value);
  search.set("id", torrent.hash);
  search.set("client_name", instance.value);
  return "/torrent-details.html?" + search;
}

function selectTorrent(event, torrent) {
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
  if (desktop.value) {
    event.preventDefault();
    selectedHash.value = torrent.hash;
    const url = new URL(location.href);
    url.searchParams.set("id", torrent.hash);
    history.replaceState(null, "", url);
  } else if (!event.target.closest("a")) {
    location.assign(detailsHref(torrent));
  }
}

function clearFilters() {
  query.value = "";
  category.value = "";
  status.value = "";
}

watch([query, category, status, size], () => { page.value = 1; }, { flush: "sync" });
watch(listParams, search => {
  const url = new URL(location.href);
  for (const key of dashboardKeys) url.searchParams.delete(key);
  for (const [key, value] of search) url.searchParams.set(key, value);
  history.replaceState(null, "", url);
});

async function refresh() {
  request?.abort();
  const controller = new AbortController();
  request = controller;
  refreshing.value = true;
  connection.value = { message: torrents.value === null ? msg("dashboard.connecting")
    : msg("dashboard.refreshing", { instance: instance.value }) };
  try {
    const name = await activeInstance(controller.signal);
    if (request !== controller) return;
    configuredInstance.value = name;
    const latest = await fetchTorrents(name, controller.signal);
    if (request !== controller) return;
    const previousSelection = selected.value?.hash;
    instance.value = name;
    torrents.value = latest;
    page.value = Math.min(page.value, totalPages.value);
    lastRefresh.value = new Date();
    connection.value = { message: msg("dashboard.connected", { instance: name }) };
    await nextTick();
    if (request === controller && selected.value?.hash === previousSelection) details.value?.refreshIfIdle(name);
    return latest;
  } catch (error) {
    if (request !== controller) return;
    const name = configuredInstance.value;
    const feedback = error.feedback ?? error.message;
    connection.value = { message: name ? msg("dashboard.instanceError", { instance: name, error: feedback }) : feedback,
      error: true };
    loadFailed.value = true;
  } finally {
    if (request === controller) {
      request = null;
      refreshing.value = false;
    }
  }
}

function updateDesktop(event) {
  desktop.value = event.matches;
}

onMounted(() => {
  desktopQuery.addEventListener("change", updateDesktop);
  refresh();
});
onUnmounted(() => {
  desktopQuery.removeEventListener("change", updateDesktop);
  request?.abort();
  request = null;
});
</script>

<template>
  <AppHeader page="torrents" />
  <main class="app-width app-content">
    <div class="page-heading">
      <div>
        <h1>{{ t("nav.torrents") }}</h1>
        <StatusMessage class="instance-line" id="instance-status" v-bind="connection" />
        <p v-if="lastRefresh" class="instance-line">{{ t("dashboard.lastRefresh") }}
          <time id="last-refresh" :datetime="lastRefresh.toISOString()">{{ lastRefresh.toLocaleTimeString(language) }}</time>
        </p>
      </div>
      <div class="action-row">
        <button class="app-button" id="refresh-list" type="button" :disabled="refreshing" @click="refresh">{{ t("common.refresh") }}</button>
        <AddTorrent :instance="configuredInstance" :refresh="refresh" />
      </div>
    </div>
    <div v-if="torrents" class="quick-views" :aria-label="t('dashboard.views')" role="group">
      <button v-for="view in quickViews" :key="view.value" type="button" :data-view="view.value"
              :aria-label="t(view.label)" :aria-pressed="status === view.value"
              @click="status = status === view.value ? '' : view.value">
        <span>{{ t(view.label) }}</span>
        <strong aria-hidden="true">{{ view.value ? statusCounts[view.value] || 0 : torrents.length }}</strong>
      </button>
    </div>
    <div class="workbench" :data-inspector-open="selected ? '' : undefined">
      <section class="transfer-list" :aria-label="t('dashboard.list')">
        <header class="list-heading">
          <h2>{{ t("dashboard.list") }}</h2>
          <p v-if="lastRefresh" data-torrent-count class="result-count" role="status">{{ count }}</p>
        </header>
        <div class="list-controls">
          <div class="filter-search">
            <label class="field">{{ t("dashboard.search") }}<input v-model="query" id="search" type="search" autocomplete="off"></label>
            <button type="button" id="toggle-filters" class="app-button" :aria-expanded="showFilters"
                    aria-controls="torrent-filters" @click="showFilters = !showFilters">
              {{ t("dashboard.filters") }}<template v-if="filterCount"> ({{ filterCount }})</template>
            </button>
          </div>
          <div id="torrent-filters" class="filter-fields" :hidden="!showFilters">
            <label class="field"><span id="category-label">{{ t("common.category") }}</span>
              <select v-model="category" id="category" aria-labelledby="category-label">
                <option value="">{{ t("dashboard.allCategories") }}</option><option value="none">{{ t("dashboard.uncategorized") }}</option>
                <option v-for="name in categories" :key="name" :value="'name:' + name">{{ name }}</option>
              </select>
            </label>
            <label class="field"><span id="status-label">{{ t("common.status") }}</span>
              <select v-model="status" id="status" aria-labelledby="status-label">
                <option value="">{{ t("dashboard.allStatuses") }}</option>
                <option v-for="group in groups" :key="group" :value="group">{{ t("group." + group) }}</option>
              </select>
            </label>
            <div class="action-row">
              <button type="button" class="app-button" data-view="Checking" :aria-pressed="status === 'Checking'"
                      @click="status = status === 'Checking' ? '' : 'Checking'">{{ t("group.Checking") }}</button>
              <button type="button" class="app-button" id="clear-filters" :disabled="!hasFilters"
                      @click="clearFilters">{{ t("dashboard.clear") }}</button>
            </div>
          </div>
        </div>
        <table class="torrent-table" id="torrent-table" :aria-label="t('nav.torrents')" :hidden="!visibleTorrents.length">
          <thead><tr><th scope="col">{{ t("dashboard.name") }}</th><th scope="col">{{ t("common.status") }}</th><th scope="col">{{ t("common.progress") }}</th></tr></thead>
          <tbody>
            <tr v-for="torrent in visibleTorrents" :key="torrent.hash" :data-hash="torrent.hash"
                :data-selected="selected?.hash === torrent.hash ? '' : undefined" @click="selectTorrent($event, torrent)">
              <td>
                <a class="torrent-link" :href="detailsHref(torrent)"
                   :aria-current="selected?.hash === torrent.hash ? 'true' : undefined">{{ torrent.name }}</a>
                <span v-if="torrent.category" class="torrent-category">{{ torrent.category }}</span>
              </td>
              <td><span class="torrent-state" :data-group="torrent.state_group">{{ torrentState(torrent.state) }}</span></td>
              <td>
                <div class="torrent-meter">
                  <progress max="100" :value="Math.round(torrent.progress * 100)" :aria-label="t('common.progressLabel')"></progress>
                  <span>{{ Math.round(torrent.progress * 100) }}%</span>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
        <StatusMessage class="list-message" data-list-message :message="listNotice" :error="loadFailed && torrents === null" />
        <div v-if="lastRefresh" class="list-pagination">
          <label class="field">
            {{ t("dashboard.pageSize") }}
            <select v-model="size" id="page-size">
              <option v-for="option in pageSizes" :key="option" :value="option">{{ option }}</option>
            </select>
          </label>
          <nav v-if="filteredTorrents.length" class="action-row" :aria-label="t('dashboard.pagination')">
            <button class="app-button" type="button" :disabled="page === 1" @click="page--">{{ t("dashboard.previous") }}</button>
            <span role="status">{{ t("dashboard.page", { page, total: totalPages }) }}</span>
            <button class="app-button" type="button" :disabled="page === totalPages" @click="page++">{{ t("dashboard.next") }}</button>
          </nav>
        </div>
      </section>
      <aside class="workbench-inspector" :aria-label="t('details.title')" data-torrent-details :hidden="!selected">
        <TorrentDetails ref="details" :hash="selected?.hash" :name="selected?.name"
                        :href="selected ? detailsHref(selected) : undefined" :client-name="instance" />
      </aside>
    </div>
  </main>
</template>
