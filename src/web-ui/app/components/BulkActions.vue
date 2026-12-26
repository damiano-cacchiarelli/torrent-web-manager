<script setup>
import { computed, nextTick, onUnmounted, ref, watch } from "vue";
import { api } from "../api.js";
import { language, msg, t } from "../i18n.js";
import AppIcon from "./AppIcon.vue";
import SaveLocationFields from "./SaveLocationFields.vue";
import StatusMessage from "./StatusMessage.vue";

const props = defineProps({
  instance: String, selecting: Boolean, selection: Array, visible: Array, matches: Array,
});
const emit = defineEmits(["select", "clear", "refresh"]);
const panel = ref(null);
const bar = ref(null);
const view = ref("");
const path = ref("");
const group = ref(null);
const recent = ref([]);
const error = ref("");
const pending = ref(false);
const unconfirmed = ref(false);
const snapshot = ref([]);
const visibleHashes = computed(() => new Set(props.visible.map(row => row.hash)));
const hidden = computed(() => props.selection.filter(row => !visibleHashes.value.has(row.hash)).length);
const running = computed(() => ["running", "paused"].includes(group.value?.state));
const disabled = computed(() => !props.selection.length || pending.value || running.value);
const canCancel = computed(() => group.value?.items.some(item => ["queued", "retry_check"].includes(item.state)));
const count = computed(() => group.value?.items.length || 0);
const eligible = computed(() => group.value?.counts.queued || 0);
const removal = computed(() => view.value === "remove" && group.value?.action === "remove"
  && group.value.state === "preview");
const title = computed(() => {
  if (view.value === "progress") return t("bulk." + group.value.action);
  if (view.value === "remove") return t("bulk.confirmRemove", { count: snapshot.value.length });
  return t("bulk." + view.value);
});
const controller = new AbortController();
let timer;
let polling = false;
let opener;
const previewRequest = ref(null);

watch(bar, (element, _, cleanup) => {
  if (!element) return;
  const observer = new ResizeObserver(() => {
    const height = getComputedStyle(element).position === "fixed" ? element.offsetHeight : 0;
    document.documentElement.style.setProperty("--bulk-height", height + "px");
  });
  observer.observe(element);
  cleanup(() => {
    observer.disconnect();
    document.documentElement.style.removeProperty("--bulk-height");
  });
});

function request(suffix = "", method = "GET", body, signal = controller.signal) {
  return api("torrents/bulk" + suffix, {
    method, params: { client_name: props.instance }, body, signal,
  });
}

async function show(screen) {
  if (!panel.value.open) opener = document.activeElement;
  error.value = "";
  view.value = screen;
  await nextTick();
  if (!panel.value) return;
  if (!panel.value.open) panel.value.showModal();
  panel.value.querySelector(".bulk-body").scrollTop = 0;
  panel.value.querySelector(screen === "move" ? "input" : "footer button:not(:disabled)")?.focus();
}

function close() {
  if (pending.value && !previewRequest.value) return;
  previewRequest.value?.abort();
  unconfirmed.value = false;
  panel.value.close();
  view.value = "";
  if (opener?.isConnected) opener.focus();
  else document.querySelector("#bulk-operations")?.focus();
}

async function run(task) {
  if (pending.value) return;
  pending.value = true;
  error.value = "";
  try {
    await task();
  } catch (e) {
    if (e.name !== "AbortError") error.value = e.feedback ?? e.message;
  } finally {
    pending.value = false;
    await nextTick();
    if (panel.value?.open && (view.value === "remove" || document.activeElement === panel.value
        || !panel.value.contains(document.activeElement))) {
      panel.value.querySelector("footer button")?.focus();
    }
  }
}

function schedule() {
  clearTimeout(timer);
  if (running.value) timer = setTimeout(poll, 1200);
}
async function poll() {
  if (pending.value || polling) return schedule();
  polling = true;
  const id = group.value.id;
  try {
    const latest = await request("/" + id);
    if (!pending.value && group.value?.id === id && latest.attempt === group.value.attempt) {
      group.value = latest;
      if (view.value === "progress") error.value = "";
      if (!running.value) emit("refresh");
    }
  } catch (e) {
    if (view.value === "progress") error.value = e.feedback ?? e.message;
  } finally {
    polling = false;
    if (!controller.signal.aborted) schedule();
  }
}

function history() {
  recent.value = [];
  show("operations");
  run(async () => { recent.value = await request(); });
}
defineExpose({ history });

function openGroup(id) {
  run(async () => {
    group.value = await request("/" + id);
    await show("progress");
    schedule();
  });
}

async function submit() {
  const id = group.value.id;
  try {
    group.value = await request("/" + id + "/submit", "POST");
  } catch (e) {
    // Keep the original ID even if the follow-up read also fails.
    unconfirmed.value = true;
    await reconcile();
    if (group.value.state === "preview") throw e;
    return;
  }
  follow();
}

async function reconcile() {
  group.value = await request("/" + group.value.id);
  unconfirmed.value = false;
  if (group.value.state !== "preview") follow();
}

function follow() {
  emit("clear", false);
  show("progress");
  schedule();
  if (!running.value) emit("refresh");
}

function preview(action) {
  run(async () => {
    previewRequest.value = new AbortController();
    try {
      group.value = await request("/preview", "POST", {
        action, location: action === "move" ? path.value : null, items: snapshot.value,
      }, previewRequest.value.signal);
      if (previewRequest.value.signal.aborted) return;
    } finally {
      previewRequest.value = null;
    }
    if (action === "move") await show("confirm");
    if (action === "stop") await submit();
  });
}

function start(action) {
  snapshot.value = props.selection.map(({ hash, name, save_path }) => ({ hash, name, source: save_path ?? null }));
  path.value = snapshot.value[0].source || "";
  show(action);
  if (action === "stop" || action === "remove") {
    group.value = null;
    preview(action);
  }
}

function command(action) {
  run(async () => {
    const { id, attempt } = group.value;
    group.value = await request("/" + id + "/" + action, "POST", { attempt });
    schedule();
    if (!running.value) emit("refresh");
  });
}

onUnmounted(() => {
  previewRequest.value?.abort();
  clearTimeout(timer);
  controller.abort();
});
</script>

<template>
  <template v-if="selecting">
    <div class="action-row bulk-scope">
      <button class="app-button" id="select-page" :disabled="!visible.length" @click="emit('select', visible)">
        {{ t("bulk.page", { count: visible.length }) }}
      </button>
      <button class="app-button" id="select-all" :disabled="!matches.length" @click="emit('select', matches)">
        {{ t("bulk.all", { count: matches.length }) }}
      </button>
    </div>
    <div class="action-row bulk-bar" ref="bar">
      <div class="action-row">
        <div class="bulk-count" role="status" aria-atomic="true">
          <strong>{{ t("bulk.selected", { count: selection.length }) }}</strong>
          <span class="result-count">{{ t("bulk.hidden", { count: hidden }) }}</span>
        </div>
        <button class="app-button" id="bulk-view" :disabled="!selection.length" @click="start('view')">{{ t("bulk.view") }}</button>
        <button class="app-button pager-button" :aria-label="t('bulk.exit')" @click="emit('clear')"><AppIcon name="close" /></button>
      </div>
      <div class="action-row bulk-buttons">
        <button class="app-button app-button-primary" id="bulk-move" :disabled="disabled" @click="start('move')">
          <AppIcon name="move" />{{ t("bulk.move") }}
        </button>
        <button class="app-button" id="bulk-stop" :disabled="disabled" @click="start('stop')">
          <AppIcon name="stop" />{{ t("bulk.stop") }}
        </button>
        <button class="app-button bulk-danger" id="bulk-remove" :disabled="disabled" @click="start('remove')">
          <AppIcon name="trash" />{{ t("bulk.remove") }}
        </button>
      </div>
    </div>
  </template>
  <div v-if="running" class="action-row bulk-scope">
    <span role="status">{{ t("bulk." + group.state) }} · {{ group.processed }}/{{ count }}</span>
    <button class="app-button" @click="show('progress')">{{ t("bulk.operations") }}</button>
  </div>
  <dialog ref="panel" class="bulk-dialog" aria-labelledby="bulk-title" @cancel.prevent="close">
    <h2 id="bulk-title">{{ title }}</h2>
    <div class="bulk-body">
      <template v-if="['view','remove','move','stop'].includes(view)">
        <p>{{ t("bulk.selected", { count: snapshot.length }) }} · {{ t("bulk.hidden", { count: hidden }) }}</p>
        <p v-if="view === 'remove'" class="bulk-notice">{{ t("bulk.keep") }}</p>
        <SaveLocationFields v-if="view === 'move'" v-model="path" :hash="snapshot[0].hash"
          :client-name="instance" :current-path="snapshot[0].source || ''" :disabled="pending" error-id="bulk-error" />
      </template>
      <StatusMessage id="bulk-error" :message="error" error />
      <p v-if="unconfirmed">{{ t("bulk.uncertain") }} · <code>{{ group.id }}</code></p>
      <StatusMessage v-if="pending" :message="msg('bulk.wait')" />
      <template v-if="view === 'operations'">
        <p v-if="!recent.length && !pending && !error">{{ t("bulk.empty") }}</p>
        <button v-for="job in recent" :key="job.id" class="app-button bulk-job" :disabled="pending" @click="openGroup(job.id)">
          {{ t("bulk." + job.action) }} · {{ t("bulk." + job.state) }} · {{ new Date(job.created * 1000).toLocaleString(language) }}
          <code>{{ job.id.slice(0,8) }}</code>
        </button>
      </template>
      <template v-else-if="removal || (group && ['progress','confirm'].includes(view))">
        <p v-if="group.location" class="bulk-notice">{{ t("details.target") }}<br><code>{{ group.location }}</code></p>
        <p v-if="view !== 'progress'">{{ t("bulk.summary", { eligible, excluded: count - eligible, hidden }) }}</p>
        <template v-else>
          <div role="status">{{ t("bulk." + group.state) }} · {{ group.processed }}/{{ count }}</div>
          <progress :max="count" :value="group.processed" :aria-label="t('common.progress')"></progress>
          <div class="action-row">
            <span v-for="(n, state) in group.counts" :key="state">{{ n }} {{ t("bulk." + state) }}</span>
          </div>
          <code>{{ group.id }}</code>
          <p v-if="running || group.counts.cancelled">{{ t("bulk.cancelInfo") }}</p>
          <button v-if="running && canCancel" class="app-button bulk-danger" :disabled="pending" @click="command('cancel')">
            {{ t("bulk.cancel") }}
          </button>
          <button v-if="!running && group.retryable" class="app-button" :disabled="pending" @click="command('retry')">
            {{ t("bulk.retry") }}
          </button>
        </template>
        <div v-for="item in group.items" :key="item.id" class="bulk-entry">
          <strong>{{ item.name }}</strong>
          <code>{{ view === "progress" ? item.id : item.source }}</code>
          <span v-if="removal && !visibleHashes.has(item.hash)" class="result-count">{{ t("bulk.offPage") }}</span>
          <span v-if="!removal || item.state !== 'queued'" :class="{ 'bulk-danger': view !== 'progress' ? item.state !== 'queued' :
                          ['failed','check_failed','uncertain','check_unconfirmed'].includes(item.state) }">
            {{ t("bulk." + (view === "progress" ? item.state : item.plan)) }}
          </span>
        </div>
      </template>
      <template v-else>
        <div v-for="item in snapshot" :key="item.hash" class="bulk-entry">
          <strong>{{ item.name }}</strong>
          <code>{{ item.source }}</code>
          <span v-if="!visibleHashes.has(item.hash)" class="result-count">{{ t("bulk.offPage") }}</span>
        </div>
      </template>
    </div>
    <footer class="action-row">
      <button v-if="view === 'confirm' && !unconfirmed" class="app-button" :disabled="pending" @click="show('move')">{{ t("bulk.back") }}</button>
      <button class="app-button" :disabled="pending && !previewRequest" @click="close">
        {{ t(unconfirmed || ["view","progress","operations","stop"].includes(view) ? "common.close" : "common.cancel") }}
      </button>
      <button v-if="view === 'view'" class="app-button" @click="close(); emit('clear')">{{ t("bulk.clear") }}</button>
      <button v-if="unconfirmed" class="app-button" :disabled="pending" @click="run(reconcile)">{{ t("common.refresh") }}</button>
      <button v-else-if="removal" class="app-button app-button-danger" :disabled="pending || !eligible" @click="run(submit)">
        {{ t("bulk.remove") }} ({{ eligible }})
      </button>
      <button v-if="view === 'move'" class="app-button app-button-primary" :disabled="pending || !path.trim()" @click="preview('move')">
        {{ t("bulk.preview") }}
      </button>
      <button v-if="view === 'confirm' && !unconfirmed" class="app-button app-button-primary" :disabled="pending || !eligible" @click="run(submit)">
        {{ t("bulk.submit") }} ({{ eligible }})
      </button>
    </footer>
  </dialog>
</template>
