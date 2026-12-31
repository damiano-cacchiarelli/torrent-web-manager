<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from "vue";
import { activeInstance, fetchTorrents } from "./api.js";
import { useBulkSelection } from "./bulk-selection.js";
import BulkActions from "./components/BulkActions.vue";
import { dashboardKeys, dashboardParams } from "./dashboard-query.js";
import { language, msg, t } from "./i18n.js";
import { compareTorrents, defaultOrder, findOrder, nameMatcher, orderLabel, sortMetadata } from "./torrent-list.js";
import { rowStatusLabel, statusByValue, statusOptions, torrentStatusIcon } from "./torrent-status.js";
import AddTorrent from "./components/AddTorrent.vue";
import AppHeader from "./components/AppHeader.vue";
import AppIcon from "./components/AppIcon.vue";
import StatusFilter from "./components/StatusFilter.vue";
import TorrentSort from "./components/TorrentSort.vue";
import StatusMessage from "./components/StatusMessage.vue";
import TorrentDetails from "./components/TorrentDetails.vue";

const quickViews = [
  { ...statusByValue.get(""), label: "dashboard.allTorrents" },
  ...["Downloading", "Seeding", "Error"].map(value => statusByValue.get(value)),
];
const pageSizes = [20, 50, 100];
const params = dashboardParams();
const query = ref(params.get("q") || "");
const searchInput = ref(null);
const preferredOrder = defaultOrder();
const order = ref(findOrder(params.get("sort")) ?? preferredOrder);
const category = ref(params.get("category") || "");
const status = ref(statusByValue.has(params.get("status")) ? params.get("status") : "");
const showFilters = ref(Boolean(category.value || status.value));
const requestedPage = Number(params.get("page"));
const page = ref(Number.isSafeInteger(requestedPage) && requestedPage > 0 ? requestedPage : 1);
const requestedSize = Number(params.get("size"));
const size = ref(pageSizes.includes(requestedSize) ? requestedSize : pageSizes[0]);
const selectedHash = ref(new URLSearchParams(location.search).get("id"));
const desktopQuery = matchMedia("(width > 64rem)");
const desktop = ref(desktopQuery.matches);
const details = ref(null);
const listHeading = ref(null);
const transferFeedback = ref({});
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
  const matchesName = nameMatcher(query.value);
  const { matches } = statusByValue.get(status.value);
  const result = (torrents.value || []).filter(torrent =>
    (!category.value || category.value === (torrent.category ? "name:" + torrent.category : "none"))
    && matches(torrent) && matchesName(torrent.name));
  return order.value.direction ? result.sort(compareTorrents(order.value)) : result;
});
const totalPages = computed(() => Math.max(1, Math.ceil(filteredTorrents.value.length / size.value)));
const visibleTorrents = computed(() => {
  const start = (page.value - 1) * size.value;
  return filteredTorrents.value.slice(start, start + size.value);
});
const listParams = computed(() => {
  const search = new URLSearchParams();
  for (const [key, value] of [["q", query.value], ["category", category.value], ["status", status.value],
    ["sort", order.value.direction || preferredOrder.direction ? order.value.id : ""],
    ["page", page.value > 1 ? page.value : ""], ["size", size.value !== pageSizes[0] ? size.value : ""]]) {
    if (value) search.set(key, value);
  }
  return search;
});
const bulk = ref(null);
const { selecting, hashes, selection, selectButton, clear, deselectAll, toggleScope, toggle } =
  useBulkSelection(configuredInstance, torrents, visibleTorrents);
const selected = computed(() => desktop.value && !selecting.value
  ? visibleTorrents.value.find(torrent => torrent.hash === selectedHash.value) || visibleTorrents.value[0]
  : undefined);
const hasFilters = computed(() => Boolean(query.value || category.value || status.value));
const filterCount = computed(() => Number(Boolean(category.value)) + Number(Boolean(status.value)));
const statusCounts = computed(() => {
  const counts = Object.fromEntries(statusOptions.map(option => [option.value, 0]));
  for (const torrent of torrents.value || []) {
    for (const option of statusOptions) {
      if (option.matches(torrent)) counts[option.value]++;
    }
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
  if (selecting.value) {
    toggle(torrent.hash, event.shiftKey);
    return;
  }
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

function rowMetadata(torrent) {
  const extra = sortMetadata(torrent, order.value.field.key);
  const category = torrent.category || (extra || order.value.field.key === "category" ? t("dashboard.uncategorized") : "");
  return extra ? category + " · " + extra : category;
}

function clearSearch() {
  query.value = "";
  searchInput.value.focus();
}

async function toggleSelection() {
  if (selecting.value) return clear();
  selecting.value = true;
  await nextTick();
  listHeading.value?.closest("header").scrollIntoView();
  document.querySelector(".bulk-bar button:enabled")?.focus({ preventScroll: true });
}

watch([query, category, status, size, order], () => { page.value = 1; }, { flush: "sync" });
watch(listParams, search => {
  const url = new URL(location.href);
  for (const key of dashboardKeys) url.searchParams.delete(key);
  for (const [key, value] of search) url.searchParams.set(key, value);
  history.replaceState(null, "", url);
});

async function refresh(expectedInstance) {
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
    if (instance.value && instance.value !== name) {
      torrents.value = null;
      lastRefresh.value = null;
      selectedHash.value = null;
    }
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
    if (!expectedInstance || name === expectedInstance) return latest;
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

async function updateTransfer({ hash, clientName, removed, feedback }) {
  if (clientName !== instance.value) return;
  const restoreFocus = removed && selected.value?.hash === hash;
  if (removed) {
    transferFeedback.value = feedback;
    torrents.value = torrents.value.filter(torrent => torrent.hash !== hash);
    page.value = Math.min(page.value, totalPages.value);
    if (selectedHash.value === hash) {
      selectedHash.value = null;
      const url = new URL(location.href);
      url.searchParams.delete("id");
      history.replaceState(null, "", url);
    }
  }
  const updating = refresh(clientName);
  if (restoreFocus) {
    await nextTick();
    listHeading.value?.focus();
  }
  await updating;
  if (!removed && instance.value === clientName) {
    transferFeedback.value = selected.value?.hash !== hash ? feedback : {};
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
    <div class="page-heading dashboard-heading">
      <div>
        <h1>{{ t("nav.torrents") }}</h1>
        <div class="dashboard-meta">
          <StatusMessage class="instance-line" id="instance-status" v-bind="connection" />
          <p v-if="lastRefresh" class="instance-line">{{ t("dashboard.lastRefresh") }}
            <time id="last-refresh" :datetime="lastRefresh.toISOString()">{{ lastRefresh.toLocaleTimeString(language) }}</time>
          </p>
        </div>
      </div>
      <div class="action-row">
        <button class="app-button phone-icon" id="refresh-list" type="button" :disabled="refreshing" @click="refresh()">
          <AppIcon name="refresh" /><span>{{ t("common.refresh") }}</span>
        </button>
        <button v-if="configuredInstance" class="app-button phone-icon" id="bulk-operations" type="button" @click="bulk.history()">
          <AppIcon name="clock" /><span>{{ t("bulk.operations") }}</span>
        </button>
        <AddTorrent :instance="configuredInstance" :refresh="refresh" :torrent-href="detailsHref" />
      </div>
    </div>
    <div v-if="torrents" class="quick-views" :aria-label="t('dashboard.views')" role="group">
      <button v-for="view in quickViews" :key="view.value" type="button" :data-view="view.value" :data-group="view.value"
              :aria-label="t(view.label)" :aria-describedby="'count-' + (view.value || 'All')" :aria-pressed="status === view.value"
              @click="status = status === view.value ? '' : view.value">
        <span class="quick-view-label"><span class="status-icon"><AppIcon :name="view.icon" /></span>{{ t(view.label) }}</span>
        <strong :id="'count-' + (view.value || 'All')">{{ statusCounts[view.value] }}</strong>
      </button>
    </div>
    <div class="workbench" :data-inspector-open="selected ? '' : undefined">
      <section class="transfer-list" :aria-label="t('dashboard.list')">
        <header class="list-heading">
          <div class="list-summary">
            <h2 ref="listHeading" tabindex="-1">{{ t("dashboard.list") }}</h2>
            <p v-if="lastRefresh" data-torrent-count class="result-count" role="status">{{ count }}</p>
          </div>
          <button v-if="torrents?.length || selecting" ref="selectButton" id="bulk-select" type="button"
                  class="app-button phone-icon" @click="toggleSelection">
            <AppIcon :name="selecting ? 'close' : 'task'" />
            <span>{{ t(selecting ? "bulk.exit" : "bulk.select") }}</span>
          </button>
        </header>
        <StatusMessage class="list-message" v-bind="transferFeedback" />
        <div class="list-controls">
          <div class="filter-search">
            <div class="field">
              <label for="search">{{ t("dashboard.search") }}</label>
              <span class="search-field">
                <AppIcon name="search" />
                <input ref="searchInput" v-model="query" id="search" type="search" autocomplete="off" :placeholder="t('dashboard.searchExample')">
                <button v-if="query" type="button" id="clear-search" :aria-label="t('dashboard.clearSearch')" @click="clearSearch">
                  <AppIcon name="close" />
                </button>
              </span>
            </div>
            <button type="button" id="toggle-filters" class="app-button phone-icon" :aria-expanded="showFilters"
                    aria-controls="torrent-filters" @click="showFilters = !showFilters">
              <AppIcon name="filter" /><span>{{ t("dashboard.filters") }}</span>
              <b v-if="filterCount">{{ filterCount }}</b>
            </button>
            <TorrentSort v-model="order" />
          </div>
          <p v-if="order.direction" class="sort-summary" role="status">{{ orderLabel(order) }}</p>
          <div id="torrent-filters" class="filter-fields" :hidden="!showFilters">
            <label class="field"><span id="category-label">{{ t("common.category") }}</span>
              <select v-model="category" id="category" aria-labelledby="category-label">
                <option value="">{{ t("dashboard.allCategories") }}</option><option value="none">{{ t("dashboard.uncategorized") }}</option>
                <option v-for="name in categories" :key="name" :value="'name:' + name">{{ name }}</option>
              </select>
            </label>
            <StatusFilter v-model="status" :counts="statusCounts" />
            <div class="action-row">
              <button type="button" class="app-button" id="clear-filters" :disabled="!hasFilters"
                      @click="clearFilters">{{ t("dashboard.clear") }}</button>
            </div>
          </div>
        </div>
        <BulkActions v-if="configuredInstance" :key="configuredInstance" ref="bulk" :instance="configuredInstance"
                     :selecting="selecting" :selection="selection" :visible="visibleTorrents" :matches="filteredTorrents"
                     @toggle-scope="toggleScope" @deselect-all="deselectAll" @clear="clear" @refresh="refresh()" />
        <!-- Keep table semantics when narrow screens display the rows as grids. -->
        <table class="torrent-table" id="torrent-table" role="table" :aria-label="t('nav.torrents')" :hidden="!visibleTorrents.length">
          <thead role="rowgroup">
            <tr role="row">
              <th role="columnheader" scope="col">{{ t("dashboard.name") }}</th>
              <th role="columnheader" scope="col">{{ t("common.status") }}</th>
              <th role="columnheader" scope="col">{{ t("common.progress") }}</th>
            </tr>
          </thead>
          <tbody role="rowgroup">
            <tr v-for="torrent in visibleTorrents" :key="torrent.hash" role="row" :data-hash="torrent.hash"
                :data-selected="(selecting ? hashes.has(torrent.hash) : selected?.hash === torrent.hash) ? '' : undefined"
                @click="selectTorrent($event, torrent)">
              <td class="torrent-name-cell" role="cell">
                <component :is="selecting ? 'span' : 'a'" class="torrent-link" :href="selecting ? undefined : detailsHref(torrent)"
                   :aria-label="torrent.name" :aria-describedby="'category-' + torrent.hash"
                   :aria-current="selected?.hash === torrent.hash ? 'true' : undefined">
                  <input v-if="selecting" type="checkbox" :aria-label="torrent.name" :checked="hashes.has(torrent.hash)">
                  <span v-else class="torrent-file-icon"><AppIcon name="file" /></span>
                  <span class="torrent-label">
                    <span class="torrent-name">
                      <template v-for="(part, index) in torrent.name.split(/(?<=[._])/u)" :key="index">{{ part }}<wbr></template>
                    </span>
                    <span :id="'category-' + torrent.hash" class="torrent-category">{{ rowMetadata(torrent) }}</span>
                  </span>
                </component>
              </td>
              <td class="torrent-status-cell" role="cell">
                <span class="torrent-state" :data-group="torrent.state_group"><AppIcon :name="torrentStatusIcon(torrent)" />
                  <span>{{ t(rowStatusLabel(torrent)) }}</span>
                </span>
              </td>
              <td class="torrent-progress-cell" role="cell">
                <div class="torrent-meter">
                  <progress :data-group="torrent.state_group" max="100" :value="Math.round(torrent.progress * 100)"
                            :aria-label="t('common.progressLabel')"></progress>
                  <span>{{ Math.round(torrent.progress * 100) }}%</span>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
        <StatusMessage class="list-message" data-list-message :message="listNotice" :error="loadFailed && torrents === null" />
        <p v-if="query && torrents?.length && !filteredTorrents.length" class="list-message">{{ t("dashboard.searchHint") }}</p>
        <div v-if="lastRefresh" class="list-pagination">
          <label class="field">
            {{ t("dashboard.pageSize") }}
            <select v-model="size" id="page-size">
              <option v-for="option in pageSizes" :key="option" :value="option">{{ option }}</option>
            </select>
          </label>
          <nav v-if="filteredTorrents.length" class="action-row" :aria-label="t('dashboard.pagination')">
            <button class="app-button pager-button" type="button" :aria-label="t('dashboard.previous')"
                    :disabled="page === 1" @click="page--"><AppIcon name="left" /></button>
            <span role="status">{{ t("dashboard.page", { page, total: totalPages }) }}</span>
            <button class="app-button pager-button" type="button" :aria-label="t('dashboard.next')"
                    :disabled="page === totalPages" @click="page++"><AppIcon name="right" /></button>
          </nav>
        </div>
      </section>
      <aside class="workbench-inspector" :aria-label="t('details.title')" data-torrent-details :hidden="!selected">
        <TorrentDetails ref="details" :hash="selected?.hash" :name="selected?.name"
                          :defer-read="Boolean(query) && selected?.hash !== selectedHash"
                        :href="selected ? detailsHref(selected) : undefined" :client-name="instance"
                        @transfer-change="updateTransfer" />
      </aside>
    </div>
  </main>
</template>
