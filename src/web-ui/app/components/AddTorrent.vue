<script setup>
import { computed, reactive, ref } from "vue";
import { api } from "../api.js";
import { msg, t } from "../i18n.js";
import { magnetHashes } from "../magnet-hashes.js";
import AppIcon from "./AppIcon.vue";
import StatusMessage from "./StatusMessage.vue";

const props = defineProps({
  instance: String,
  refresh: { type: Function, required: true },
  torrentHref: { type: Function, required: true },
});

const LINK_LIMIT = 50;
const FILE_LIMIT = 10 * 1024 * 1024;
const hashPattern = /^(?:[a-f0-9]{40}|[a-f0-9]{64})$/i;
const opener = ref(null);
const dialog = ref(null);
const picker = ref(null);
const source = ref("");
const file = ref(null);
const category = ref("");
const categories = ref([]);
const categoriesInstance = ref(null);
const categoryLoading = ref(false);
const categoryError = ref(false);
const busy = ref(false);
const notice = ref({});
const results = ref([]);
const progress = ref(null);
let nextId = 0;
let categoryRequest;

const links = computed(() => source.value.split(/\r\n?|\n/).flatMap((raw, index) => {
  const link = raw.trim();
  return link ? [{ link, raw, line: index + 1 }] : [];
}));
const pendingResults = computed(() => results.value.filter(item => item.status === "uncertain"
  || item.status === "accepted" && item.hashes.length));
const newLinks = computed(() => {
  const pending = new Set(pendingResults.value.map(item => item.link));
  return links.value.filter(entry => !pending.has(entry.link));
});
const size = computed(() => newLinks.value.length + Number(Boolean(file.value)));
const checkable = computed(() => results.value.some(item =>
  item.status === "uncertain" || item.status === "accepted" && item.hashes.length));
const fileSize = computed(() => file.value && new Intl.NumberFormat(undefined, {
  style: "unit", unit: "kilobyte", maximumFractionDigits: 1,
}).format(file.value.size / 1000));

async function open() {
  const instance = props.instance;
  if (categoriesInstance.value !== instance) {
    results.value = [];
    source.value = "";
    file.value = null;
    category.value = "";
    categoriesInstance.value = instance;
  }
  dialog.value.showModal();
  categoryLoading.value = true;
  categoryError.value = false;
  categoryRequest?.abort();
  const controller = new AbortController();
  categoryRequest = controller;
  try {
    categories.value = await api("torrents/categories", {
      params: { client_name: instance }, signal: controller.signal,
      validate: value => Array.isArray(value) && value.every(name => typeof name === "string"),
    });
    if (!categories.value.includes(category.value)) category.value = "";
  } catch (error) {
    if (error.name === "AbortError") return;
    categories.value = [];
    category.value = "";
    categoryError.value = true;
  } finally {
    if (categoryRequest === controller) categoryLoading.value = false;
  }
}

function close() {
  categoryRequest?.abort();
  results.value = results.value.filter(item => item.status === "uncertain"
    || item.status === "accepted" && item.hashes.length);
  source.value = "";
  file.value = null;
  category.value = "";
  notice.value = {};
  opener.value?.focus();
}

function setFile(event) {
  const selected = event.target.files[0];
  if (selected) {
    file.value = selected;
    notice.value = {};
  }
  event.target.value = "";
}

function dropFile(event) {
  if (busy.value) return;
  if (event.dataTransfer.files.length !== 1) {
    notice.value = { message: msg("add.oneFile"), error: true };
    return;
  }
  file.value = event.dataTransfer.files[0];
  notice.value = {};
}

function formData(file, category) {
  const body = new FormData();
  body.append("file", file);
  if (category) body.append("category", category);
  return body;
}

function identity(hash) {
  return hash.toLowerCase().slice(0, 40);
}

function matchTorrent(item, torrents) {
  return torrents?.find(torrent =>
    [torrent.hash, torrent.infohash_v1, torrent.infohash_v2].some(hash =>
      hash && item.hashes.some(expected => identity(expected) === identity(hash))));
}

function feedback(item) {
  return item.error ?? msg("add." + item.status);
}

function removeConfirmedLinks(items) {
  const confirmed = new Set(items.filter(item => item.status === "visible" && item.link).map(item => item.link));
  if (confirmed.size) {
    source.value = source.value.split(/\r\n?|\n/).filter(line => !confirmed.has(line.trim())).join("\n");
  }
}

function summarize(items) {
  const item = items[0];
  notice.value = items.length === 1 ? {
    message: feedback(item), error: Boolean(item.error),
  } : {
    message: msg("add.processed", { count: items.length }),
  };
}

async function refreshResults(items) {
  const instance = items[0]?.instance;
  if (!instance) return;
  const latest = await props.refresh(instance);
  for (const item of items) {
    item.match = matchTorrent(item, latest) ?? item.match;
    if (item.match && item.status !== "duplicate") {
      item.status = "visible";
      item.error = null;
    }
    item.canResubmit = item.status === "uncertain" && Boolean(latest && item.hashes.length);
  }
  summarize(items);
}

async function checkAgain() {
  if (busy.value) return;
  const pending = results.value.filter(item => item.instance === props.instance &&
    (item.status === "uncertain" || item.status === "accepted" && item.hashes.length));
  busy.value = true;
  notice.value = { message: msg("add.checking") };
  try {
    await refreshResults(pending);
    removeConfirmedLinks(pending);
  } finally {
    busy.value = false;
  }
}

function validLink(item) {
  if (item.hashes.length) return !/\s|[\x00-\x1f]/.test(item.link);
  if (/\s|[\x00-\x1f]/.test(item.link) || !/^https?:\/\//i.test(item.link)) return false;
  try {
    return Boolean(new URL(item.link).hostname);
  } catch {
    return false;
  }
}

async function prepareFile(item) {
  const file = item.file;
  if (!file.name.toLowerCase().endsWith(".torrent") || !file.size) {
    item.error = msg("api.invalidTorrentFile");
  } else if (file.size > FILE_LIMIT) {
    item.error = msg("api.torrentFileTooLarge");
  } else {
    try {
      const result = await api("torrents/inspect-file", {
        method: "POST", body: formData(file),
        validate: value => Array.isArray(value?.hashes) && value.hashes.length > 0
          && value.hashes.every(hash => typeof hash === "string" && hashPattern.test(hash)),
      });
      item.hashes = result.hashes;
    } catch (error) {
      item.error = error.feedback ?? error.message;
    }
  }
  if (item.error) item.status = "invalid";
}

async function send(item) {
  item.status = "submitting";
  item.canResubmit = false;
  item.error = null;
  try {
    const result = await api(item.file ? "torrents/add-file" : "torrents/add", {
      method: "POST",
      params: { client_name: item.instance },
      body: item.file ? formData(item.file, item.category)
        : { magnet: item.link, ...(item.category ? { category: item.category } : {}) },
      validate: value => value?.status === "ok" && value.outcome === "accepted"
        && (value.hash === null || typeof value.hash === "string" && hashPattern.test(value.hash)),
    });
    if (result.hash) item.hashes.push(result.hash);
    item.status = "accepted";
  } catch (error) {
    if (error.status === 409 && error.feedback?.key === "api.duplicateTorrent") {
      item.status = "duplicate";
    } else if (error.unexpected || !error.status || error.status >= 500) {
      item.status = "uncertain";
      if (!error.unexpected && error.status >= 500) item.cause = error.feedback;
    } else {
      item.status = "rejected";
      item.error = error.feedback ?? error.message;
    }
  }
}

async function resubmit(item) {
  if (busy.value || !item.canResubmit || item.instance !== props.instance) return;
  busy.value = true;
  item.cause = null;
  notice.value = { message: msg("add.checking") };
  try {
    await refreshResults([item]);
    if (item.canResubmit && item.instance === props.instance) {
      await send(item);
      await refreshResults([item]);
      if (item.status === "rejected") {
        if (item.file && !file.value) file.value = item.file;
        if (item.link && !links.value.some(entry => entry.link === item.link)) {
          source.value = [source.value, item.raw].filter(Boolean).join("\n");
        }
      }
    }
    removeConfirmedLinks([item]);
  } finally {
    busy.value = false;
  }
}

async function submit() {
  if (busy.value || !props.instance || !size.value) return;
  if (newLinks.value.length > LINK_LIMIT) {
    notice.value = { message: msg("add.linkLimit", { count: LINK_LIMIT }), error: true };
    return;
  }
  const instance = props.instance;
  const selectedCategory = category.value;
  const draft = [...newLinks.value];
  if (file.value) draft.push({ file: file.value });
  const retained = pendingResults.value;
  const items = draft.map(input => reactive({
    ...input, id: ++nextId, instance, category: selectedCategory,
    hashes: input.link ? magnetHashes(input.link) : [], status: "queued",
  }));
  const seen = new Set(retained.flatMap(item => item.hashes.map(identity)));
  const seenLinks = new Set(retained.map(item => item.link).filter(Boolean));
  results.value = [...retained, ...items];
  busy.value = true;
  progress.value = { done: 0, total: items.length };
  notice.value = { message: msg("add.submitting") };
  try {
    for (const item of items) {
      if (item.file) {
        await prepareFile(item);
      } else if (!validLink(item)) {
        item.status = "invalid";
        item.error = msg("api.invalidLink");
      }
      if (item.status === "queued") {
        if (seenLinks.has(item.link) || item.hashes.some(hash => seen.has(identity(hash)))) {
          item.status = "repeated";
        } else if (item.instance !== props.instance) {
          item.status = "rejected";
          item.error = msg("add.instanceChanged");
        } else {
          if (item.link) seenLinks.add(item.link);
          item.hashes.forEach(hash => seen.add(identity(hash)));
          await send(item);
          item.hashes.forEach(hash => seen.add(identity(hash)));
        }
      }
      progress.value.done++;
    }
    const toCheck = results.value.filter(item => ["accepted", "duplicate", "uncertain"].includes(item.status));
    await refreshResults(toCheck);
    // Keep only the input needing correction. Pending writes stay in the results.
    const editable = items.filter(item => ["invalid", "rejected", "duplicate"].includes(item.status));
    const retainedLinks = new Set([...editable, ...retained, ...items.filter(item => item.status === "uncertain")]
      .filter(item => item.link && item.status !== "visible").map(item => item.link));
    source.value = links.value.filter(item => retainedLinks.has(item.link)).map(item => item.raw).join("\n");
    file.value = editable.find(item => item.file)?.file ?? null;
    summarize(items);
  } finally {
    busy.value = false;
    progress.value = null;
  }
}
</script>

<template>
  <button ref="opener" class="app-button app-button-primary" id="open-add" type="button"
          :disabled="!instance" @click="open"><AppIcon name="plus" />{{ t("add.title") }}</button>
  <Teleport to="body">
    <dialog ref="dialog" id="add-dialog" aria-labelledby="add-title"
            @close="close" @cancel="busy && $event.preventDefault()">
      <form id="add-form" novalidate @submit.prevent="submit">
        <h2 id="add-title">{{ t("add.title") }}</h2>
        <div class="field">
          <label for="add-source">{{ t("add.source") }}</label>
          <textarea id="add-source" v-model="source" name="source" rows="5" spellcheck="false"
                    aria-describedby="add-source-note" :readonly="busy" autofocus></textarea>
          <span id="add-source-note" class="muted">{{ t("add.onePerLine", { count: LINK_LIMIT }) }}</span>
        </div>
        <div class="add-file" @dragover.prevent @drop.prevent="dropFile">
          <input ref="picker" type="file" accept=".torrent,application/x-bittorrent" hidden @change="setFile">
          <button type="button" class="app-button" :disabled="busy" @click="picker.click()">
            {{ t(file ? "add.replaceFile" : "add.chooseFile") }}
          </button>
          <div v-if="file" class="add-file-name">
            <span>{{ file.name }} · {{ fileSize }}</span>
            <button type="button" class="app-button" :disabled="busy" @click="file = null">{{ t("add.removeFile") }}</button>
          </div>
        </div>
        <div class="field">
          <label for="add-category">{{ t("common.category") }}</label>
          <select id="add-category" v-model="category" :disabled="busy || categoryLoading"
                  aria-describedby="add-category-status">
            <option value="">{{ t("dashboard.uncategorized") }}</option>
            <option v-for="name in categories" :key="name" :value="name">{{ name }}</option>
          </select>
          <span id="add-category-status" class="muted" role="status">
            {{ categoryError ? t("add.categoryError") : categoryLoading ? t("add.categoryLoading") : "" }}
          </span>
        </div>
        <StatusMessage id="add-feedback" v-bind="notice" />
        <label v-if="progress && progress.total > 1" class="field">
          {{ t("add.progress", progress) }}
          <progress :value="progress.done" :max="progress.total"></progress>
        </label>
        <ul v-if="results.length" class="add-results">
          <li v-for="item in results" :key="item.id">
            <strong>{{ item.match?.name || item.file?.name || t("add.line", { number: item.line }) }}</strong>
            <span v-if="results.length > 1 || !notice.message">{{ t("add.state." + item.status) }}</span>
            <StatusMessage v-if="results.length > 1 && item.error" :message="item.error" error />
            <StatusMessage v-if="item.status === 'uncertain' && item.cause" :message="item.cause" />
            <div v-if="item.match || item.canResubmit" class="action-row">
              <a v-if="item.match" class="app-button" :href="torrentHref(item.match)">{{ t("add.openTorrent") }}</a>
              <button v-if="item.canResubmit" type="button" class="app-button" :disabled="busy"
                      @click="resubmit(item)">{{ t("add.resubmit") }}</button>
            </div>
          </li>
        </ul>
        <div class="action-row">
          <button class="app-button" id="close-add" type="button" :disabled="busy" @click="dialog.close()">{{ t("common.close") }}</button>
          <button v-if="checkable" class="app-button" type="button" :disabled="busy" @click="checkAgain">{{ t("add.checkAgain") }}</button>
          <button class="app-button app-button-primary" type="submit" :disabled="busy || !size">
            {{ size > 1 ? t("add.addCount", { count: size }) : t("common.add") }}
          </button>
        </div>
      </form>
    </dialog>
  </Teleport>
</template>
