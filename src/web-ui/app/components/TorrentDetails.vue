<script setup>
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, shallowRef, useId, watch } from "vue";
import { activeInstance, getTorrent, torrentAction } from "../api.js";
import { msg, t, torrentState } from "../i18n.js";
import { torrentStatusIcon } from "../torrent-status.js";
import AppIcon from "./AppIcon.vue";
import SaveLocationFields from "./SaveLocationFields.vue";
import StatusMessage from "./StatusMessage.vue";

const props = defineProps({
  hash: String,
  name: String,
  clientName: String,
  deferRead: Boolean,
  href: String,
  heading: { type: String, default: "h2" },
});
const emit = defineEmits(["transfer-change"]);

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
const locationFields = ref(null);
const refreshButton = ref(null);
const removeButton = ref(null);
const removeDialog = ref(null);
const removeHeading = ref(null);
const removeHeadingId = useId();
const removeDescriptionId = useId();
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
      rows.push({ kind: "folder", old_path: path });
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
      notice.value = { message: msg("details.locationUnconfirmed") };
      remember(key, null);
      return;
    } else {
      notice.value = { message: msg("details.waitLocation") };
      timer = setTimeout(load, 1200);
      return;
    }
  }
  if (data.state_group === "Checking") {
    check ||= { started: Date.now(), seen: false, external: true };
    if (active) check.seen = true;
    remember(key, check);
    notice.value = { message: active ? msg("details.checking", { percent: percent.value })
      : msg("details.checkPending", { state: msg("state." + data.state) }) };
  } else if (!check) {
    return;
  } else if (check.seen && ["Stopped", "Queued", "Seeding", "Downloading", "Error"].includes(data.state_group)) {
    let message = "details.checkUnknown";
    if (data.state === "error") message = "details.checkError";
    else if (data.state === "missingFiles") message = "details.checkMissing";
    else if (data.pieces_num > 0 && data.pieces_have != null && data.pieces_have >= 0) {
      message = data.pieces_have === data.pieces_num ? "details.checkComplete" : "details.checkIncomplete";
    }
    notice.value = { message: msg(message) };
    remember(key, null);
    return;
  } else if ((check.external && !check.seen) || Date.now() - check.started >= (check.seen ? 30 * 60 * 1000 : 15000)) {
    notice.value = { message: msg("details.checkUnconfirmed") };
    remember(key, null);
    return;
  } else {
    notice.value = { message: msg("details.waitCheck") };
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
    read.value = { message: msg(torrent.value ? "details.refreshing" : "details.loading") };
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
    read.value = { message: error.feedback ?? error.message, error: true };
    if (checks.has(selection.key)) notice.value = { message: msg("details.checkDisconnected") };
    if (error.status === 404) {
      remember(selection.key, null);
      if (error.feedback?.key === "api.notFound") {
        torrent.value = editor.value = null;
        return null;
      }
    }
  } finally {
    if (request.value === controller) request.value = null;
  }
}

watch([() => props.hash, () => props.clientName], ([hash, clientName]) => {
  stopReading();
  if (removeDialog.value?.open) removeDialog.value.close();
  const key = hash && clientName ? JSON.stringify(["torrent-check", clientName, hash]) : undefined;
  current.value = hash ? reactive({ hash, clientName, key }) : null;
  torrent.value = editor.value = null;
  fresh.value = false;
  notice.value = {};
  read.value = { message: msg(hash ? "details.loading" : "details.noSelection") };
  if (key) restoreCheck(key);
  // Avoid reading details for every intermediate match while typing in the dashboard.
  if (hash && props.deferRead && !checks.has(key)) timer = setTimeout(load, 250);
  else if (hash) load();
}, { immediate: true });

async function edit(change, opener) {
  editor.value = { ...change, opener };
  proposal.value = moving.value ? change.old_path : change.old_path.split("/").pop();
  changeError.value = {};
  await nextTick();
  if (moving.value) locationFields.value?.focus();
  else {
    input.value?.focus();
    input.value?.select();
  }
}

async function closeEditor() {
  const opener = editor.value?.opener;
  editor.value = null;
  await nextTick();
  if (opener?.isConnected && !opener.disabled) opener.focus();
  else refreshButton.value?.focus();
}

function restoreRemoveFocus() {
  if (document.activeElement !== document.body) return;
  if (removeButton.value && !removeButton.value.disabled) removeButton.value.focus();
  else refreshButton.value?.focus();
}

async function changeTransfer(action) {
  if (suspended || actionDisabled.value) return;
  const selection = current.value;
  const { hash, clientName, key } = selection;
  const name = torrent.value.name;
  const removing = action === "remove";
  stopReading();
  fresh.value = false;
  pending.add(key);
  if (removing) removeHeading.value.focus();
  notice.value = { message: msg(removing ? "details.requestRemove" : "details.requestStop") };
  let result, failure;
  try {
    result = await torrentAction(hash, clientName, action);
  } catch (error) {
    failure = error;
  } finally {
    pending.delete(key);
  }
  const confirmed = result?.outcome === "confirmed";
  if (confirmed) remember(key, null);
  if (suspended) return;
  const data = current.value === selection && !(removing && confirmed) ? await load() : undefined;
  if (suspended) return;
  const removed = removing && !failure && (confirmed || data === null);
  const stopped = data ? data.state_group === "Stopped" : confirmed;
  const outcome = removing ? (removed ? "details.removed" : "details.removeUnconfirmed")
    : (stopped ? "details.stopped" : "details.stopUnconfirmed");
  const feedback = failure ? { message: failure.feedback ?? failure.message, error: true }
    : { message: msg(outcome, { name }) };
  if (current.value === selection) {
    if (removed) torrent.value = null;
    notice.value = feedback;
    if (removing && removeDialog.value.open) removeDialog.value.close();
    if (!removing && document.activeElement === document.body) refreshButton.value?.focus();
  }
  emit("transfer-change", { hash, clientName, removed, feedback });
}

async function mutate(action, body) {
  const selection = current.value;
  const { key } = selection;
  if (suspended || pending.has(key)) return;
  stopReading();
  pending.add(key);
  const checking = action !== "rename";
  if (checking) remember(key, { started: Date.now(), seen: false });
  const messages = { location: "details.requestLocation", rename: "details.requestRename", recheck: "details.requestCheck" };
  notice.value = { message: msg(messages[action]) };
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
    const guidance = action === "location" && msg("details.locationRetry");
    feedback.value = { message: [failure.feedback ?? failure.message, guidance], error: true };
  } else if (result.outcome === "check_unconfirmed") {
    notice.value = { message: msg("details.locationCheckUnconfirmed"), error: true };
  } else if (action === "rename") {
    const changed = data?.files.some(file => file.name === result.path || file.name.startsWith(result.path + "/"));
    notice.value = { message: msg(changed ? "details.renameConfirmed" : "details.renameUnconfirmed") };
  } else if (action === "location" && result.outcome === "accepted" && checks.has(key)) {
    notice.value = { message: [msg("details.locationConfirmed"), notice.value.message] };
  }
}

function submitChange() {
  if (!editor.value || !fresh.value || actionBusy.value) return;
  if (!proposal.value.trim()) {
    changeError.value = { message: msg(moving.value ? "details.missingTarget" : "details.missingName"), error: true };
    if (moving.value) locationFields.value?.focus();
    else input.value?.focus();
    return;
  }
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
  <header class="detail-heading">
    <div v-if="href || torrent?.name" class="detail-heading-label">
      <span>{{ t("details.title") }}</span>
      <a v-if="href" class="detail-page-link" :href="href">{{ t("details.openPage") }}<AppIcon name="open" /></a>
    </div>
    <component :is="heading">{{ torrent?.name || name || t("details.title") }}</component>
  </header>
  <StatusMessage data-read v-bind="read" />
  <div v-if="torrent" class="detail-summary">
    <div class="detail-state-row">
      <span class="torrent-state" :data-group="torrent.state_group"><AppIcon :name="torrentStatusIcon(torrent)" />
        <span>{{ torrentState(torrent.state) }}</span>
      </span>
      <strong>{{ percent }}%</strong>
    </div>
    <progress class="detail-progress" :data-group="torrent.state_group" max="100" :value="percent"
              :aria-label="t('common.progressLabel')"></progress>
    <dl class="torrent-info">
      <div><dt>{{ t("common.category") }}</dt><dd>{{ torrent.category || t("dashboard.uncategorized") }}</dd></div>
      <div class="torrent-info-path"><dt>{{ t("details.savePath") }}</dt><dd><code data-path>{{ torrent.save_path }}</code></dd></div>
    </dl>
  </div>
  <div v-if="hash" class="detail-actions">
    <button class="app-button" data-recheck type="button" :disabled="actionDisabled"
            @click="mutate('recheck')"><AppIcon name="check" />{{ t("details.recheck") }}</button>
    <button ref="refreshButton" class="app-button" data-refresh type="button" :disabled="!!request || actionBusy" @click="load">
      <AppIcon name="refresh" />{{ t("common.refresh") }}
    </button>
    <button class="app-button" data-location type="button" :disabled="actionDisabled || !torrent?.save_path"
            @click="edit({ kind: 'location', old_path: torrent.save_path }, $event.currentTarget)">{{ t("details.changeLocation") }}</button>
    <button class="app-button" type="button" :disabled="actionDisabled || torrent?.state_group === 'Stopped'"
            @click="changeTransfer('stop')"><AppIcon name="stop" />{{ t("details.stop") }}</button>
    <button ref="removeButton" class="app-button" type="button" aria-haspopup="dialog" :disabled="actionDisabled"
            @click="removeDialog.showModal()"><AppIcon name="trash" />{{ t("details.remove") }}</button>
  </div>
  <StatusMessage class="operation-message" data-operation v-bind="notice" />
  <Teleport to="body">
    <dialog ref="removeDialog" class="torrent-remove-dialog" :aria-labelledby="removeHeadingId"
            :aria-describedby="removeDescriptionId" @close="restoreRemoveFocus" @cancel="actionBusy && $event.preventDefault()">
      <form @submit.prevent="changeTransfer('remove')">
        <h2 :id="removeHeadingId" ref="removeHeading" tabindex="-1">{{ t("details.removeTitle") }}</h2>
        <p :id="removeDescriptionId" class="view-message">{{ t("details.removeDescription", { name: torrent?.name || name }) }}</p>
        <StatusMessage :message="actionBusy ? msg('details.requestRemove') : ''" />
        <div class="action-row">
          <button class="app-button" type="button" autofocus :disabled="actionBusy"
                  @click="removeDialog.close()">{{ t("common.cancel") }}</button>
          <button class="app-button app-button-danger" type="submit" :disabled="actionDisabled">
            <AppIcon name="trash" />{{ t("details.remove") }}
          </button>
        </div>
      </form>
    </dialog>
  </Teleport>
  <form v-if="editor" class="change-form" novalidate @submit.prevent="submitChange">
    <h3>{{ t(moving ? "details.changeLocation" : editor.kind === "folder" ? "details.renameFolder" : "details.renameFile") }}</h3>
    <p v-if="moving" class="view-message">
      {{ t("details.useHost") }}
      <template v-if="torrent.auto_tmm">{{ t("details.manualManagement") }}</template>
    </p>
    <div class="field"><span>{{ t(moving ? "details.currentSavePath" : "details.currentPath") }}</span><code>{{ editor.old_path }}</code></div>
    <SaveLocationFields v-if="moving" ref="locationFields" v-model="proposal" :hash="current.hash"
                        :client-name="current.clientName" :current-path="editor.old_path"
                        :disabled="actionBusy" error-id="change-error" />
    <label v-else class="field">
      <span>{{ t("details.proposedName") }}</span>
      <input ref="input" v-model="proposal" name="proposal" required aria-describedby="change-error" :disabled="actionBusy">
    </label>
    <StatusMessage id="change-error" v-bind="changeError" />
    <div class="action-row">
      <button class="app-button" data-cancel type="button" :disabled="actionBusy" @click="closeEditor">{{ t("common.cancel") }}</button>
      <button class="app-button app-button-primary" type="submit" :disabled="actionBusy || !fresh">
        {{ t(moving ? "details.useLocation" : "details.rename") }}
      </button>
    </div>
  </form>
  <section v-if="torrent" class="detail-files">
    <div class="files-heading"><h2>{{ t("details.files") }}</h2><span data-file-count>{{ files.length }}</span></div>
    <ul class="file-list">
      <li v-for="row in fileRows" :key="row.kind + ':' + row.old_path">
        <button class="path-button" type="button" :aria-label="t('details.renamePath', { action: msg(row.kind === 'folder' ? 'details.renameFolder' : 'details.renameFile'), path: row.old_path })"
                :disabled="actionDisabled" @click="edit(row, $event.currentTarget)">{{ row.old_path }}</button>
        <span>{{ row.kind === "folder" ? t("details.folder") : row.progress }}</span>
      </li>
    </ul>
    <p v-if="!files.length" class="view-message" data-empty-files>{{ t("details.emptyFiles") }}</p>
  </section>
</template>
