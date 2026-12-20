<script setup>
import { nextTick, ref } from "vue";
import { msg, t } from "../i18n.js";
import AppIcon from "./AppIcon.vue";
import SaveLocationBrowser from "./SaveLocationBrowser.vue";
import StatusMessage from "./StatusMessage.vue";

defineProps({
  hash: { type: String, required: true },
  clientName: { type: String, required: true },
  currentPath: { type: String, required: true },
  disabled: Boolean,
  errorId: String,
});
const proposal = defineModel({ type: String, required: true });
const input = ref(null);
const browse = ref(null);
const browserPath = ref(null);
const newFolderPath = ref(null);

function focus() {
  input.value?.focus();
}

async function closeBrowser(path, create) {
  if (path) {
    newFolderPath.value = create ? path : null;
    proposal.value = path;
  }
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
              @click="browserPath = proposal.trim() || currentPath">
        <AppIcon name="folder" />{{ t("location.browse") }}
      </button>
    </div>
    <StatusMessage :message="proposal.trim() === newFolderPath ? msg('location.createOnConfirm') : ''" />
    <SaveLocationBrowser v-if="browserPath" :initial-path="browserPath" :hash="hash" :client-name="clientName"
                         @close="closeBrowser" />
  </div>
</template>
