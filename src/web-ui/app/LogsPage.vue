<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from "vue";
import { api } from "./api.js";
import AppHeader from "./components/AppHeader.vue";
import AppIcon from "./components/AppIcon.vue";
import LogCopy from "./components/LogCopy.vue";
import StatusMessage from "./components/StatusMessage.vue";
import { language, t } from "./i18n.js";
import en from "./locales/en.json";

const fields = ["severity", "instance", "component", "operation", "outcome"];
const messageKeys = Object.keys(en).filter(key => key.startsWith("logs.message."));
const limit = 50;
const filters = ref({});
const expanded = ref(false);
const raw = ref(false);
const result = ref(null);
const status = ref(null);
const refreshed = ref("");
const loading = ref(false);
const failure = ref("");
const counts = ref(null);
let focusResults = false;
const filterCount = computed(() => [...fields, "start", "end"].filter(key => filters.value[key]).length);
const page = computed(() => Math.floor((result.value?.offset || 0) / limit) + 1);
const pages = computed(() => Math.max(1, Math.ceil((result.value?.total || 0) / limit)));
const invalid = computed(() => filters.value.end && filters.value.start >= filters.value.end);
const notice = computed(() => {
  if (invalid.value) return "logs.invalid";
  if (failure.value) return failure.value;
  if (loading.value) return "logs.loading";
  if (result.value?.total === 0) {
    return filterCount.value || filters.value.text || filters.value.operation_id ? "logs.none" : "logs.empty";
  }
  return "";
});

function choices(field) {
  const values = field === "severity" ? Object.keys(result.value?.counts || {}) : result.value?.options[field] || [];
  const selected = filters.value[field];
  return selected && !values.includes(selected) ? [selected, ...values] : values;
}

function mib(bytes) {
  return (bytes / 1048576).toLocaleString(language.value, { maximumFractionDigits: 2 });
}

function parameters(offset) {
  const params = { offset, limit };
  for (const [field, value] of Object.entries(filters.value)) {
    if (value) params[field] = field === "start" || field === "end" ? value + "Z" : value;
  }
  if (params.text && language.value !== "en") {
    const search = params.text.toLocaleLowerCase();
    params.text_outcomes = messageKeys.filter(key => t(key).toLocaleLowerCase().includes(search))
      .map(key => key.slice("logs.message.".length)).join(",");
  }
  return params;
}

let timer;
let request;
function cancel() {
  clearTimeout(timer);
  request?.abort();
}

async function load(offset = 0, focus = false) {
  cancel();
  if (invalid.value) return;
  request = new AbortController();
  const { signal } = request;
  loading.value = true;
  failure.value = "";
  try {
    const health = await api("logs/status", { signal });
    if (signal.aborted) return;
    status.value = health;
    const params = parameters(offset);
    let data = await api("logs", { params, signal });
    // Retention may have removed the requested page between reads.
    if (!signal.aborted && offset && data.total <= offset) {
      data = await api("logs", { params: { ...params, offset: 0 }, signal });
    }
    if (signal.aborted) return;
    result.value = data;
    refreshed.value = new Date().toISOString().slice(11, 19);
    if (focus) {
      await nextTick();
      counts.value?.focus();
    }
  } catch (error) {
    if (signal.aborted) return;
    if (error.status === 404) {
      status.value = result.value = null;
      failure.value = "logs.disabled";
    } else {
      failure.value = result.value ? "logs.stale" : "logs.failed";
    }
  } finally {
    if (!signal.aborted) loading.value = false;
  }
}

function related(id) {
  focusResults = true;
  filters.value = { operation_id: id };
}

watch([filters, language], () => {
  cancel();
  const focus = focusResults;
  focusResults = false;
  failure.value = "";
  loading.value = !invalid.value;
  if (!invalid.value) timer = setTimeout(() => load(0, focus), filters.value.text ? 350 : 0);
}, { deep: true });
onMounted(() => load());
onUnmounted(cancel);
</script>

<template>
  <AppHeader page="logs" />
  <main class="app-width app-content">
    <div class="page-heading">
      <h1>{{ t("nav.logs") }}</h1>
      <div class="row">
        <button class="app-button" :aria-pressed="raw" @click="raw = !raw">
          <AppIcon :name="raw ? 'check' : 'code'" />{{ t("logs.raw") }}
        </button>
        <button class="app-button app-button-primary" :disabled="loading || !!invalid"
                @click="load(failure ? 0 : (result?.offset || 0))">
          <AppIcon name="refresh" />{{ t("common.refresh") }}
        </button>
      </div>
    </div>
    <div v-if="status" class="row health" role="status">
      <strong v-if="!failure" :class="{ bad: status.health !== 'ok' }">{{ t(status.health === "ok" ? "logs.online" : "logs.degraded") }}</strong>
      <span>{{ t("logs.usage", { used: mib(status.bytes_used), max: mib(status.max_total_bytes) }) }}</span>
      <span>{{ t("logs.policy", { days: status.retention_days, size: mib(status.max_bytes) }) }}</span>
      <span v-if="status.dropped" class="bad">{{ t("logs.dropped", { count: status.dropped }) }}</span>
      <span v-if="status.queued">{{ t("logs.queued", { count: status.queued }) }}</span>
      <span v-if="refreshed">{{ t("dashboard.lastRefresh") }} · {{ refreshed }} UTC</span>
    </div>
    <section class="transfer-list" aria-labelledby="events-label">
      <div class="bar row search-bar">
        <label class="field search">{{ t("logs.search") }}
          <input v-model.trim="filters.text" type="search" maxlength="128" autocomplete="off">
        </label>
        <button class="app-button" :aria-expanded="expanded" aria-controls="log-filters" @click="expanded = !expanded">
          {{ t("dashboard.filters") }}{{ filterCount ? " (" + filterCount + ")" : "" }}
        </button>
        <button class="app-button" @click="filters = {}">{{ t("logs.reset") }}</button>
      </div>
      <div v-show="expanded" id="log-filters">
        <label v-for="field in ['start', 'end']" :key="field" class="field">{{ t("logs." + field) }}
          <input v-model="filters[field]" type="datetime-local" :aria-invalid="!!invalid" aria-describedby="logs-notice">
        </label>
        <label v-for="field in fields" :key="field" class="field">{{ t("logs." + field) }}
          <select :value="filters[field] || ''" @change="filters[field] = $event.target.value">
            <option value="">{{ t("logs.all") }}</option>
            <option v-for="value in choices(field)" :key="value" :value="value">{{ value }}</option>
          </select>
        </label>
      </div>
      <div v-if="filters.operation_id" class="bar">{{ t("logs.id") }} <code>{{ filters.operation_id }}</code></div>
      <StatusMessage id="logs-notice" :message="notice ? t(notice) : ''" :error="!!failure || !!invalid" />
      <div ref="counts" class="bar row spread" aria-live="polite" tabindex="-1" id="events-label">
        <template v-if="result">
          <b>{{ t(result.total === 1 ? "logs.single" : "logs.events", { count: result.total }) }}</b>
          <template v-for="(count, level) in result.counts" :key="level">
            <span v-if="count || ['INFO', 'WARNING', 'ERROR'].includes(level)" class="level" :class="level">
              {{ level }} {{ count }}
            </span>
          </template>
        </template>
      </div>
      <template v-if="result?.items.length">
        <div v-if="raw" class="bar row spread">
          <LogCopy :events="result.items" page />
        </div>
        <div v-show="!raw" class="event head" aria-hidden="true">
          <span>UTC</span><span>{{ t("logs.severity") }}</span>
          <span>{{ t("logs.event") }}</span><span>{{ t("logs.instance") }}</span>
        </div>
        <details v-for="(event, index) in result.items" v-show="!raw" :key="event.operation_id + event.timestamp + index">
          <summary class="event">
            <time :datetime="event.timestamp">{{ event.timestamp.slice(0, 19).replace("T", " ") }}</time>
            <span class="level" :class="event.severity">{{ event.severity }}</span>
            <strong>{{ t("logs.message." + event.outcome, {}, event.message) }}</strong>
            <span class="instance">{{ event.instance || "—" }}</span>
          </summary>
          <div class="row meta">
            <code>{{ event.component }} / {{ event.operation }} / {{ event.outcome }}</code>
            <code v-if="event.client_method">{{ event.client_method }}</code>
            <span v-if="event.duration_ms != null">{{ event.duration_ms }} ms</span>
            <span v-for="(count, key) in event.metrics" :key="key">{{ t("logs.metric." + key, { count }) }}</span>
            <span v-if="event.http_status">HTTP {{ event.http_status }}</span>
            <span v-if="event.dropped">{{ t("logs.dropped", { count: event.dropped }) }}</span>
            <code>{{ t("logs.id") }} {{ event.operation_id }}</code>
            <button v-if="!filters.operation_id" class="app-button" @click="related(event.operation_id)">
              {{ t("logs.related") }}
            </button>
            <LogCopy :events="[event]" />
          </div>
        </details>
        <nav class="row spread bar" :aria-label="t('logs.pagination')">
          <button class="app-button" :disabled="page === 1 || loading || !!invalid || !!failure"
                  @click="load(result.offset - limit, true)">{{ t("dashboard.previous") }}</button>
          <span>{{ t("dashboard.page", { page, total: pages }) }}</span>
          <button class="app-button" :disabled="page >= pages || loading || !!invalid || !!failure"
                  @click="load(result.offset + limit, true)">{{ t("dashboard.next") }}</button>
        </nav>
      </template>
    </section>
  </main>
</template>

<style scoped>
.row { display: flex; align-items: center; gap: .6rem 1rem; flex-wrap: wrap; }
.spread { justify-content: space-between; }
.bar, #log-filters, .meta { padding: 1rem; }
.bar, .meta, summary, .health { font-size: .875rem; }
.bar, #log-filters, details { border-bottom: 1px solid var(--app-border); }
.bar, .meta, .health, .head { color: var(--app-muted); }
.bar { font-variant-numeric: tabular-nums; }
.bar b { color: var(--app-text); }
.health { margin: 0 0 1.25rem; }
.health strong { color: var(--app-success); }
.health .bad { color: var(--app-error); }
#log-filters { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(13rem, 100%), 1fr)); gap: 1rem; }
.search-bar { align-items: flex-end; }
.search { flex: 1 1 14rem; }
.search input { min-height: 2.75rem; }
.event {
  display: grid;
  grid-template-columns: 10rem 6rem 1fr minmax(6rem, 15%) 1rem;
  gap: .75rem;
  align-items: center;
  padding: .75rem 1rem;
  overflow-wrap: anywhere;
}
.head { background: var(--app-header); font-size: .75rem; font-weight: 600; }
summary { cursor: pointer; list-style: none; }
summary::-webkit-details-marker { display: none; }
summary:hover, details[open] { background: var(--app-hover); }
summary::after {
  content: "";
  width: .5rem;
  height: .5rem;
  border: solid currentColor;
  border-width: 0 2px 2px 0;
  transform: rotate(45deg);
}
details[open] summary::after { transform: rotate(225deg); }
time, code { font-size: .8125rem; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
.level {
  border-radius: .375rem;
  padding: .2rem .5rem;
  font-size: .75rem;
  font-weight: 700;
  color: var(--app-accent);
  background: var(--app-hover);
  justify-self: start;
}
.ERROR, .CRITICAL { color: var(--app-error); background: var(--app-error-bg); }
.WARNING { color: var(--app-warning); background: var(--app-warning-bg); }
.meta { padding-top: 0; overflow-wrap: anywhere; }
#logs-notice { margin-inline: 1rem; }
button:active { box-shadow: inset 0 0 0 1px currentColor; }
button[aria-pressed="true"] { background: var(--app-hover); color: var(--app-accent); border-color: currentColor; }
@media (max-width: 30rem) {
  .search { flex-basis: 100%; }
}
@media (max-width: 40rem) {
  #events-label { display: grid; grid-template-columns: repeat(3, auto); column-gap: .375rem; }
  #events-label b { grid-column: 1 / -1; }
  #events-label .level { padding-inline: .375rem; text-align: center; }
  #events-label :is(.DEBUG, .CRITICAL) { order: 1; }
}
@media (max-width: 47rem) {
  .event { grid-template-columns: 1fr auto 1rem; gap: .5rem; }
  .event strong { grid-area: 2/1/3/3; }
  .event .instance { grid-area: 3/1/4/3; font-size: .8125rem; }
  .head { display: none; }
}
</style>
