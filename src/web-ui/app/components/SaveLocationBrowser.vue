<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, useId, watch } from "vue";
import { getLocationContents } from "../api.js";
import { language, msg, t } from "../i18n.js";
import AppIcon from "./AppIcon.vue";
import StatusMessage from "./StatusMessage.vue";

const props = defineProps({
  initialPath: { type: String, required: true },
  hash: { type: String, required: true },
  clientName: { type: String, required: true },
});
const emit = defineEmits(["close"]);
const dialog = ref(null);
const heading = ref(null);
const body = ref(null);
const nameInput = ref(null);
const newFolderButton = ref(null);
const path = ref(props.initialPath);
const listing = ref(null);
const failed = ref(false);
const pending = ref(true);
const newFolder = ref(false);
const name = ref("");
const nameError = ref(null);
const headingId = useId();
const errorId = useId();
const sizeNumber = computed(() => new Intl.NumberFormat(language.value, { maximumFractionDigits: 1 }));
const sizeUnits = ["B", "KB", "MB", "GB", "TB"];
const feedback = computed(() => {
  if (pending.value) return { message: msg("location.loading") };
  if (failed.value) return { message: msg("location.listFailed"), error: true };
  if (!listing.value.folders.length && !listing.value.files.length) return { message: msg("location.noEntries") };
  return {};
});
let request;
let selectedPath;
let createFolder = false;

function formatSize(bytes) {
  let unit = 0;
  while (bytes >= 1000 && unit < sizeUnits.length - 1) {
    bytes /= 1000;
    unit += 1;
  }
  return sizeNumber.value.format(bytes) + " " + sizeUnits[unit];
}

async function load(target) {
  request?.abort();
  const controller = new AbortController();
  request = controller;
  path.value = target;
  pending.value = true;
  failed.value = false;
  newFolder.value = false;
  try {
    const result = await getLocationContents(props.hash, props.clientName, target, true, controller.signal);
    if (controller.signal.aborted) return;
    listing.value = result;
    path.value = result.path;
    if (body.value) body.value.scrollTop = 0;
  } catch {
    if (!controller.signal.aborted) failed.value = true;
  } finally {
    if (!controller.signal.aborted) pending.value = false;
  }
}

function navigate(target) {
  heading.value.focus();
  void load(target);
}

async function editFolderName() {
  name.value = "";
  nameError.value = null;
  newFolder.value = true;
  await nextTick();
  nameInput.value?.focus();
}

async function cancelFolderName() {
  newFolder.value = false;
  await nextTick();
  newFolderButton.value?.focus();
}

function selectFolder(target, create = false) {
  selectedPath = target;
  createFolder = create;
  dialog.value.close();
}

function proposeFolder() {
  const directory = listing.value;
  const value = name.value.trim();
  const windowsReserved = /[<>:"\\|?*]|[. ]$|^(?:con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])(?:\.|$)/i;
  if (!value || value === "." || value === ".." || /[/\u0000-\u001f]/.test(value)
      || (directory.windows && windowsReserved.test(value))) {
    nameError.value = msg("location.invalidFolderName");
    nameInput.value?.focus();
    return;
  }
  const key = text => directory.windows ? text.toLowerCase() : text;
  if ([...directory.folders, ...directory.files].some(entry => key(entry.name) === key(value))) {
    nameError.value = msg("api.nameTaken");
    nameInput.value?.focus();
    return;
  }
  selectFolder(directory.path + (directory.path.endsWith("/") ? "" : "/") + value, true);
}

watch(name, () => { nameError.value = null; });

onMounted(() => {
  dialog.value.showModal();
  heading.value.focus();
  void load(props.initialPath);
});
onUnmounted(() => request?.abort());
</script>

<template>
  <Teleport to="body">
    <dialog ref="dialog" class="location-browser" :aria-labelledby="headingId"
            @close="emit('close', selectedPath, createFolder)">
      <div class="location-browser-header">
        <h2 :id="headingId" ref="heading" tabindex="-1">{{ t("location.browserTitle") }}</h2>
        <button class="app-button location-browser-close" type="button" :aria-label="t('common.close')"
                @click="dialog.close()"><AppIcon name="close" /></button>
      </div>
      <div ref="body" class="location-browser-body">
        <nav v-if="listing" class="location-breadcrumbs" :aria-label="t('location.folderPath')">
          <button v-for="parent in listing.parents" :key="parent.path" class="app-button" type="button"
                  @click="navigate(parent.path)">{{ parent.name }}</button>
          <code aria-current="location">{{ listing.path }}</code>
        </nav>
        <code v-else class="location-current">{{ path }}</code>
        <StatusMessage v-bind="feedback" />
        <div v-if="failed" class="action-row location-browser-recovery">
          <button class="app-button" type="button" @click="navigate(path)">{{ t("location.retry") }}</button>
          <button v-if="listing && path !== listing.path" class="app-button" type="button"
                  @click="navigate(listing.path)">{{ t("location.backToFolder") }}</button>
        </div>
        <template v-if="listing && !pending && !failed">
          <h3 v-if="listing.folders.length">{{ t("location.subfolders") }}</h3>
          <ul v-if="listing.folders.length" class="location-entries">
            <li v-for="folder in listing.folders" :key="folder.path">
              <button class="app-button location-entry" type="button" @click="navigate(folder.path)">
                <AppIcon name="folder" /><span>{{ folder.name }}</span><AppIcon name="right" />
              </button>
            </li>
          </ul>
          <h3 v-if="listing.files.length">{{ t("details.files") }}</h3>
          <ul v-if="listing.files.length" class="location-entries location-files">
            <li v-for="file in listing.files" :key="file.name" class="location-entry">
              <AppIcon name="file" /><span>{{ file.name }}</span>
              <span v-if="file.size != null" class="location-file-size">{{ formatSize(file.size) }}</span>
            </li>
          </ul>
        </template>
        <form v-if="newFolder" class="location-new-folder" novalidate @submit.prevent="proposeFolder">
          <label class="field">
            <span>{{ t("location.folderName") }}</span>
            <input ref="nameInput" v-model="name" required maxlength="255" :aria-describedby="errorId"
                   :aria-invalid="nameError ? 'true' : undefined" autocapitalize="off" spellcheck="false">
          </label>
          <p class="view-message">{{ t("location.createOnConfirm") }}</p>
          <StatusMessage :id="errorId" :message="nameError" :error="!!nameError" />
          <div class="action-row">
            <button class="app-button" type="button" @click="cancelFolderName">{{ t("common.cancel") }}</button>
            <button class="app-button app-button-primary" type="submit">{{ t("location.useNewFolder") }}</button>
          </div>
        </form>
      </div>
      <div v-if="!newFolder" class="action-row location-browser-actions">
        <button ref="newFolderButton" class="app-button" type="button" :disabled="pending || failed"
                @click="editFolderName"><AppIcon name="plus" />{{ t("location.newFolder") }}</button>
        <button class="app-button app-button-primary" type="button" :disabled="pending || failed"
                @click="selectFolder(listing.path)">{{ t("location.useFolder") }}</button>
      </div>
    </dialog>
  </Teleport>
</template>
