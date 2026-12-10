<script setup>
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, shallowRef, watch } from "vue";
import { activeInstance, getTorrent, torrentAction } from "../api.js";
import StatusMessage from "./StatusMessage.vue";

const props = defineProps({
  hash: String,
  name: String,
  clientName: String,
  href: String,
  heading: { type: String, default: "h2" },
});

const current = shallowRef(null);
const request = shallowRef(null);
const torrent = ref(null);
const editor = shallowRef(null);
const proposal = ref("");
const fresh = ref(false);
const read = ref({});
const notice = ref({});
const changeError = ref({});
const input = ref(null);
const refreshButton = ref(null);
const pending = reactive(new Set());
const checks = reactive(new Map());
let timer;
let suspended = false;

const actionBusy = computed(() => pending.has(current.value?.key));
const actionDisabled = computed(() => !fresh.value || actionBusy.value || !!editor.value
  || torrent.value?.state_group === "Checking" || checks.has(current.value?.key));
const moving = computed(() => editor.value?.kind === "location");
const percent = computed(() => Math.round((torrent.value?.progress || 0) * 100));
const files = computed(() => torrent.value?.files || []);
const fileRows = computed(() => {
  const rows = [];
  const folders = new Set();
  for (const file of files.value) {
    const parts = file.name.split("/");
    for (let depth = 1; depth < parts.length; depth++) {
      const path = parts.slice(0, depth).join("/");
      if (folders.has(path)) continue;
      folders.add(path);
      rows.push({ kind: "folder", old_path: path, progress: "Folder" });
    }
    rows.push({ kind: "file", old_path: file.name, file_index: file.index,
      progress: Math.round(file.progress * 100) + "%" });
  }
  return rows;
});

function remember(key, check) {
  if (check) checks.set(key, check);
  else checks.delete(key);
  try {
    if (check) sessionStorage.setItem(key, JSON.stringify(check));
    else sessionStorage.removeItem(key);
  } catch {
    // The current view can track the operation in memory.
  }
}

function restoreCheck(key) {
  if (checks.has(key)) return;
  try {
    const saved = JSON.parse(sessionStorage.getItem(key));
    if (saved?.started) checks.set(key, saved);
  } catch {
    // A new selection can still be read from qBittorrent.
  }
}

function stopReading() {
  clearTimeout(timer);
  request.value?.abort();
  request.value = null;
}

function normalizePath(path) {
  const windows = /^(?:[A-Za-z]:|[/\\]{2})/.test(path);
  return windows ? path.replaceAll("\\", "/").replace(/\/$/, "").toLowerCase() : path.replace(/\/$/, "");
}

function track(data, key) {
  let check = checks.get(key);
  const active = ["checkingDL", "checkingUP"].includes(data.state);
  if (check?.location) {
    if (normalizePath(data.save_path) === normalizePath(check.location) && data.state !== "moving") {
      if (data.state_group !== "Checking") {
        // The API revalidates the confirmed path before starting the check.
        void mutate("location", { location: data.save_path, current_path: data.save_path });
        return;
      }
      check = { started: Date.now(), seen: active };
      remember(key, check);
    } else if (Date.now() - check.started > 30 * 60 * 1000) {
      notice.value = { message: "Location still unconfirmed. Review the save path before retrying." };
      remember(key, null);
      return;
    } else {
      notice.value = { message: "Waiting for qBittorrent to confirm the new location." };
      timer = setTimeout(load, 1200);
      return;
    }
  }
  if (data.state_group === "Checking") {
    check ||= { started: Date.now(), seen: false, external: true };
    if (active) check.seen = true;
    remember(key, check);
    notice.value = { message: active ? "Checking torrent data · " + percent.value + "%" : "Check pending · " + data.state };
  } else if (!check) {
    return;
  } else if (check.seen && ["Stopped", "Queued", "Seeding", "Downloading", "Error"].includes(data.state_group)) {
    let message = "Check ended. The amount of verified data is unknown.";
    if (data.state === "error") message = "Check ended with a qBittorrent error. Review the torrent and its path.";
    else if (data.state === "missingFiles") message = "Check finished. Data is missing.";
    else if (data.pieces_num > 0 && data.pieces_have != null && data.pieces_have >= 0) {
      message = data.pieces_have === data.pieces_num ? "Check finished. All data is complete."
        : "Check finished. Data is incomplete.";
    }
    notice.value = { message };
    remember(key, null);
    return;
  } else if ((check.external && !check.seen) || Date.now() - check.started >= (check.seen ? 30 * 60 * 1000 : 15000)) {
    notice.value = { message: "Check outcome unconfirmed. Refresh to inspect the current client state." };
    remember(key, null);
    return;
  } else {
    notice.value = { message: "Recheck requested. Waiting for qBittorrent to report the check." };
  }
  timer = setTimeout(load, 1200);
}

async function load() {
  stopReading();
  const selection = current.value;
  if (!selection || suspended || pending.has(selection.key)) return;
  const controller = new AbortController();
  request.value = controller;
  if (!checks.has(selection.key)) {
    read.value = { message: torrent.value ? "Refreshing details." : "Loading details." };
  }
  try {
    if (!selection.clientName) {
      const name = await activeInstance(controller.signal);
      if (request.value !== controller) return;
      selection.clientName = name;
      selection.key = JSON.stringify(["torrent-check", name, selection.hash]);
      restoreCheck(selection.key);
    }
    if (pending.has(selection.key)) return;
    const data = await getTorrent(selection.hash, selection.clientName, controller.signal);
    if (request.value !== controller) return;
    torrent.value = data;
    fresh.value = true;
    read.value = {};
    track(data, selection.key);
    return data;
  } catch (error) {
    if (request.value !== controller || error.name === "AbortError") return;
    fresh.value = false;
    read.value = { message: error.message, error: true };
    if (checks.has(selection.key)) notice.value = { message: "Check outcome unconfirmed. Refresh to reconnect." };
    if (error.status === 404) remember(selection.key, null);
  } finally {
    if (request.value === controller) request.value = null;
  }
}

watch([() => props.hash, () => props.clientName], ([hash, clientName]) => {
  stopReading();
  const key = hash && clientName ? JSON.stringify(["torrent-check", clientName, hash]) : undefined;
  current.value = hash ? reactive({ hash, clientName, key }) : null;
  torrent.value = editor.value = null;
  fresh.value = false;
  notice.value = {};
  read.value = { message: hash ? "Loading details." : "No torrent selected." };
  if (key) restoreCheck(key);
  if (hash) load();
}, { immediate: true });

async function edit(change, opener) {
  editor.value = { ...change, opener };
  proposal.value = moving.value ? change.old_path : change.old_path.split("/").pop();
  changeError.value = {};
  await nextTick();
  input.value?.focus();
  if (!moving.value) input.value?.select();
}

async function closeEditor() {
  const opener = editor.value?.opener;
  editor.value = null;
  await nextTick();
  if (opener?.isConnected && !opener.disabled) opener.focus();
  else refreshButton.value?.focus();
}

async function mutate(action, body) {
  const selection = current.value;
  const { key } = selection;
  if (suspended || pending.has(key)) return;
  stopReading();
  pending.add(key);
  const checking = action !== "rename";
  if (checking) remember(key, { started: Date.now(), seen: false });
  const messages = { location: "Requesting location and check.", rename: "Requesting rename.", recheck: "Sending recheck request." };
  notice.value = { message: messages[action] };
  let result, failure;
  try {
    result = await torrentAction(selection.hash, selection.clientName, action, body);
    if (result.outcome === "location_pending") remember(key, { location: result.path, started: Date.now() });
  } catch (error) {
    failure = error;
    if (checking && error.status && error.status < 500) remember(key, null);
  } finally {
    pending.delete(key);
  }
  if (suspended || current.value?.key !== key) return;
  if (current.value !== selection) {
    await load();
    return;
  }
  if (!failure && editor.value) void closeEditor();
  const data = await load();
  if (suspended || current.value !== selection) return;
  if (failure) {
    const feedback = editor.value ? changeError : notice;
    const guidance = action === "location" ? " Review the reported save path before retrying." : "";
    feedback.value = { message: failure.message + guidance, error: true };
  } else if (result.outcome === "check_unconfirmed") {
    notice.value = { message: result.detail, error: true };
  } else if (action === "rename") {
    const changed = data?.files.some(file => file.name === result.path || file.name.startsWith(result.path + "/"));
    notice.value = { message: changed ? "Rename confirmed by qBittorrent." : "Rename requested. Refresh to confirm the new path." };
  } else if (action === "location" && result.outcome === "accepted" && checks.has(key)) {
    notice.value = { message: "Location confirmed. " + notice.value.message };
  }
}

function submitChange() {
  if (!editor.value || !fresh.value || actionBusy.value) return;
  const { kind, old_path, file_index } = editor.value;
  if (moving.value) mutate("location", { current_path: old_path, location: proposal.value });
  else mutate("rename", { kind, old_path, file_index, new_name: proposal.value });
}

function pause() {
  suspended = true;
  stopReading();
}

function resume(event) {
  if (!event.persisted) return;
  suspended = false;
  if (current.value) load();
}

onMounted(() => {
  window.addEventListener("pagehide", pause);
  window.addEventListener("pageshow", resume);
});
onUnmounted(() => {
  pause();
  window.removeEventListener("pagehide", pause);
  window.removeEventListener("pageshow", resume);
});

function refreshIfIdle(clientName) {
  if (current.value?.clientName === clientName && !request.value && !actionBusy.value
      && !checks.has(current.value.key) && !editor.value) return load();
}

defineExpose({ refreshIfIdle });
</script>

<template>
  <header class="detail-heading"><component :is="heading">{{ torrent?.name || name || "Torrent details" }}</component></header>
  <StatusMessage data-read v-bind="read" />
  <div v-if="torrent" class="detail-summary">
    <dl class="torrent-info">
      <div><dt>Progress</dt><dd class="torrent-meter"><progress max="100" :value="percent" aria-label="Torrent progress"></progress><span>{{ percent }}%</span></dd></div>
      <div><dt>Status</dt><dd>{{ torrent.state }}</dd></div>
      <div class="torrent-info-path"><dt>Save path</dt><dd><code data-path>{{ torrent.save_path }}</code></dd></div>
    </dl>
  </div>
  <div v-if="hash" class="detail-actions">
    <button ref="refreshButton" class="app-button" data-refresh type="button" :disabled="!!request || actionBusy" @click="load">Refresh</button>
    <button class="app-button app-button-primary" data-recheck type="button" :disabled="actionDisabled"
            @click="mutate('recheck')">Recheck</button>
    <button class="app-button" data-location type="button" :disabled="actionDisabled"
            @click="edit({ kind: 'location', old_path: torrent.save_path }, $event.currentTarget)">Reuse existing data</button>
    <a v-if="href" class="detail-page-link" :href="href">Open page ↗</a>
  </div>
  <StatusMessage class="operation-message" data-operation v-bind="notice" />
  <form v-if="editor" class="change-form" @submit.prevent="submitChange">
    <h3>{{ moving ? "Reuse existing data" : "Rename " + editor.kind }}</h3>
    <p v-if="moving" class="view-message">
      Use a directory on the qBittorrent host. qBittorrent may move existing files there and create the directory.
      <template v-if="torrent.auto_tmm">Changing the location switches this torrent to manual management.</template>
    </p>
    <div class="field"><span>{{ moving ? "Current save path" : "Current path" }}</span><code>{{ editor.old_path }}</code></div>
    <label class="field">
      <span>{{ moving ? "Existing data directory" : "Proposed name" }}</span>
      <input ref="input" v-model="proposal" name="proposal" required aria-describedby="change-error" :disabled="actionBusy">
    </label>
    <StatusMessage id="change-error" v-bind="changeError" />
    <div class="action-row">
      <button class="app-button" data-cancel type="button" :disabled="actionBusy" @click="closeEditor">Cancel</button>
      <button class="app-button app-button-primary" type="submit" :disabled="actionBusy || !fresh">
        {{ moving ? "Use location and recheck" : "Rename" }}
      </button>
    </div>
  </form>
  <section v-if="torrent" class="detail-files">
    <div class="files-heading"><h2>Files</h2><span data-file-count>{{ files.length }}</span></div>
    <ul class="file-list">
      <li v-for="row in fileRows" :key="row.kind + ':' + row.old_path">
        <button class="path-button" type="button" :aria-label="'Rename ' + row.kind + ' ' + row.old_path"
                :disabled="actionDisabled" @click="edit(row, $event.currentTarget)">{{ row.old_path }}</button>
        <span>{{ row.progress }}</span>
      </li>
    </ul>
    <p v-if="!files.length" class="view-message" data-empty-files>No files to display.</p>
  </section>
</template>
