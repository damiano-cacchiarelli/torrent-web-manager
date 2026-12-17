<script setup>
import { nextTick, ref, watch } from "vue";
import { getLocationContents } from "../api.js";
import { msg, t } from "../i18n.js";
import AppIcon from "./AppIcon.vue";
import SaveLocationBrowser from "./SaveLocationBrowser.vue";
import StatusMessage from "./StatusMessage.vue";

const props = defineProps({
  hash: { type: String, required: true },
  clientName: { type: String, required: true },
  currentPath: { type: String, required: true },
  disabled: Boolean,
  errorId: String,
});
const proposal = defineModel({ type: String, required: true });
const suggestions = ref(null);
const feedback = ref({});
const input = ref(null);
const browse = ref(null);
const browserPath = ref(null);
let proposedFolder;

watch(proposal, (path, previous, onCleanup) => {
  suggestions.value = null;
  feedback.value = {};
  if (!path.trim()) return;
  const controller = new AbortController();
  feedback.value = { message: msg("location.loading") };
  const timer = setTimeout(async () => {
    try {
      const contents = await getLocationContents(props.hash, props.clientName, path, false, controller.signal);
      if (controller.signal.aborted) return;
      suggestions.value = contents;
      feedback.value = { message: contents.folders.length ? "" : msg("location.noFolders") };
    } catch (error) {
      if (controller.signal.aborted) return;
      if (error.status === 404 && path === proposedFolder) {
        feedback.value = { message: msg("location.createOnConfirm") };
      } else feedback.value = {
        message: msg(error.status === 422 ? "api.absolutePath" : "location.listFailed"),
        error: true,
      };
    }
  }, previous === undefined ? 0 : 250);
  onCleanup(() => {
    clearTimeout(timer);
    controller.abort();
  });
}, { immediate: true, flush: "sync" });

function focus() {
  input.value?.focus();
}

async function suggest(event) {
  const selected = event.target.value;
  event.target.value = "";
  if (selected === "new") {
    const path = suggestions.value.path;
    proposal.value = path.endsWith("/") ? path : path + "/";
    await nextTick();
    focus();
    input.value?.setSelectionRange(proposal.value.length, proposal.value.length);
  } else if (selected) {
    proposal.value = selected;
    await nextTick();
    focus();
  }
}

async function closeBrowser(path, create) {
  proposedFolder = create ? path : undefined;
  if (path) proposal.value = path;
  browserPath.value = null;
  await nextTick();
  browse.value?.focus();
}

defineExpose({ focus });
</script>

<template>
  <div class="location-fields">
    <div class="location-input-row">
      <label class="field">
        <span>{{ t("details.target") }}</span>
        <input ref="input" v-model="proposal" name="proposal" required :aria-describedby="errorId"
               :disabled="disabled" autocapitalize="off" spellcheck="false">
      </label>
      <button ref="browse" class="app-button" type="button" aria-haspopup="dialog" :disabled="disabled"
              @click="browserPath = suggestions?.path || currentPath">
        <AppIcon name="folder" />{{ t("location.browse") }}
      </button>
    </div>
    <label class="field">
      <span>{{ t("location.subfolders") }}</span>
      <select :disabled="disabled || !suggestions" @change="suggest">
        <option value="" selected disabled>{{ t("location.chooseFolder") }}</option>
        <option v-for="folder in suggestions?.folders" :key="folder.path" :value="folder.path">{{ folder.name }}</option>
        <option v-if="suggestions && !suggestions.folders.length" value="new">{{ t("location.createOption") }}</option>
      </select>
    </label>
    <StatusMessage v-bind="feedback" />
    <SaveLocationBrowser v-if="browserPath" :initial-path="browserPath" :hash="hash" :client-name="clientName"
                         @close="closeBrowser" />
  </div>
</template>
