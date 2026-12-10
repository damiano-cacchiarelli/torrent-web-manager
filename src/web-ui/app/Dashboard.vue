<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from "vue";
import { activeInstance, fetchTorrents } from "./api.js";
import { dashboardParams } from "./dashboard-query.js";
import AddTorrent from "./components/AddTorrent.vue";
import AppHeader from "./components/AppHeader.vue";
import StatusMessage from "./components/StatusMessage.vue";
import TorrentDetails from "./components/TorrentDetails.vue";

const groups = ["Error", "Checking", "Seeding", "Downloading", "Stopped", "Queued", "Moving", "Other"];
const quickViews = ["Error", "Checking", "Seeding"];
const params = dashboardParams();
const query = ref(params.get("q") || "");
const category = ref(params.get("category") || "");
const status = ref(groups.includes(params.get("status")) ? params.get("status") : "");
const selectedHash = ref(new URLSearchParams(location.search).get("id"));
const desktopQuery = matchMedia("(min-width: 690px)");
const desktop = ref(desktopQuery.matches);
const details = ref(null);
const instance = ref();
const configuredInstance = ref();
const torrents = ref(null);
const lastRefresh = ref(null);
const connection = ref({ message: "Connecting." });
const refreshing = ref(false);
const loadFailed = ref(false);
let request;

const categories = computed(() => {
  const names = new Set((torrents.value || []).map(torrent => torrent.category).filter(Boolean));
  if (category.value.startsWith("name:")) names.add(category.value.slice(5));
  return [...names].sort();
});
const visibleTorrents = computed(() => {
  const search = query.value.trim().toLocaleLowerCase();
  return (torrents.value || []).filter(torrent => torrent.name.toLocaleLowerCase().includes(search)
    && (!category.value || category.value === (torrent.category ? "name:" + torrent.category : "none"))
    && (!status.value || status.value === torrent.state_group));
});
const selected = computed(() => desktop.value
  ? visibleTorrents.value.find(torrent => torrent.hash === selectedHash.value) || visibleTorrents.value[0]
  : undefined);
const hasFilters = computed(() => Boolean(query.value || category.value || status.value));
const listNotice = computed(() => {
  if (torrents.value === null) return loadFailed.value ? "Could not load torrents." : "Loading torrents.";
  if (visibleTorrents.value.length) return "";
  return torrents.value.length ? "No torrents match these filters." : "No torrents to display.";
});
const count = computed(() => {
  const total = torrents.value?.length || 0;
  const visible = visibleTorrents.value.length;
  return (visible === total ? "" : visible + " of ") + total + (total === 1 ? " torrent" : " torrents");
});

function detailsHref(torrent) {
  const search = dashboardParams();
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

watch([query, category, status], ([name, group, state]) => {
  const url = new URL(location.href);
  for (const [key, value] of [["q", name], ["category", group], ["status", state]]) {
    if (value) url.searchParams.set(key, value);
    else url.searchParams.delete(key);
  }
  history.replaceState(null, "", url);
}, { flush: "sync" });

async function refresh() {
  request?.abort();
  const controller = new AbortController();
  request = controller;
  refreshing.value = true;
  connection.value = { message: torrents.value === null ? "Connecting." : "Refreshing " + instance.value + "." };
  try {
    const name = await activeInstance(controller.signal);
    if (request !== controller) return;
    configuredInstance.value = name;
    const latest = await fetchTorrents(name, controller.signal);
    if (request !== controller) return;
    const previousSelection = selected.value?.hash;
    instance.value = name;
    torrents.value = latest;
    lastRefresh.value = new Date();
    connection.value = { message: name + " · Connected" };
    await nextTick();
    if (request === controller && selected.value?.hash === previousSelection) details.value?.refreshIfIdle(name);
    return latest;
  } catch (error) {
    if (request !== controller) return;
    const name = configuredInstance.value;
    connection.value = { message: (name ? name + " · " : "") + error.message, error: true };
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
      <div><h1>Torrents</h1><StatusMessage class="instance-line" id="instance-status" v-bind="connection" /></div>
      <div class="action-row">
        <button class="app-button" id="refresh-list" type="button" :disabled="refreshing" @click="refresh">Refresh</button>
        <AddTorrent :instance="configuredInstance" :refresh="refresh" />
      </div>
    </div>
    <div class="workbench" :data-inspector-open="selected ? '' : undefined">
      <section class="transfer-list" aria-label="Torrent list">
        <div class="list-controls">
          <label class="field">Search by name<input v-model="query" id="search" type="search" autocomplete="off"></label>
          <div class="filter-fields">
            <label class="field"><span id="category-label">Category</span>
              <select v-model="category" id="category" aria-labelledby="category-label">
                <option value="">All categories</option><option value="none">Uncategorized</option>
                <option v-for="name in categories" :key="name" :value="'name:' + name">{{ name }}</option>
              </select>
            </label>
            <label class="field"><span id="status-label">Status</span>
              <select v-model="status" id="status" aria-labelledby="status-label">
                <option value="">All statuses</option>
                <option v-for="group in groups" :key="group">{{ group }}</option>
              </select>
            </label>
          </div>
          <div class="quick-views" aria-label="Status views" role="group">
            <button v-for="view in quickViews" :key="view" type="button" :data-view="view" :aria-pressed="status === view"
                    @click="status = status === view ? '' : view">{{ view === "Error" ? "Errors" : view }}</button>
            <button type="button" id="clear-filters" :disabled="!hasFilters" @click="clearFilters">Clear filters</button>
          </div>
        </div>
        <table class="torrent-table" id="torrent-table" aria-label="Torrents" :hidden="!visibleTorrents.length">
          <thead><tr><th scope="col">Name</th><th scope="col" class="torrent-table-desktop">Status</th><th scope="col">Progress</th></tr></thead>
          <tbody>
            <tr v-for="torrent in visibleTorrents" :key="torrent.hash" :data-hash="torrent.hash"
                :data-selected="selected?.hash === torrent.hash ? '' : undefined" @click="selectTorrent($event, torrent)">
              <td>
                <a class="torrent-link" :href="detailsHref(torrent)"
                   :aria-current="selected?.hash === torrent.hash ? 'true' : undefined">{{ torrent.name }}</a>
                <span v-if="torrent.category" class="torrent-category">{{ torrent.category }}</span>
              </td>
              <td class="torrent-table-desktop torrent-state">{{ torrent.state }}</td>
              <td>
                <div class="torrent-meter">
                  <progress max="100" :value="Math.round(torrent.progress * 100)" aria-label="Torrent progress"></progress>
                  <span>{{ Math.round(torrent.progress * 100) }}%</span>
                </div>
                <span class="torrent-table-mobile torrent-state">{{ torrent.state }}</span>
              </td>
            </tr>
          </tbody>
        </table>
        <StatusMessage class="list-message" data-list-message :message="listNotice" :error="loadFailed && torrents === null" />
        <footer v-if="lastRefresh" class="list-footer">
          <span data-torrent-count>{{ count }}</span>
          <span>Last refresh <time id="last-refresh" :datetime="lastRefresh.toISOString()">{{ lastRefresh.toLocaleTimeString() }}</time></span>
        </footer>
      </section>
      <aside class="workbench-inspector" aria-label="Torrent details" data-torrent-details :hidden="!selected">
        <TorrentDetails ref="details" :hash="selected?.hash" :name="selected?.name"
                        :href="selected ? detailsHref(selected) : undefined" :client-name="instance" />
      </aside>
    </div>
  </main>
</template>
