<script setup>
import { computed, nextTick, onUnmounted, ref, watch } from "vue";
import AppIcon from "./AppIcon.vue";
import StatusMessage from "./StatusMessage.vue";
import { t } from "../i18n.js";

const props = defineProps({
  events: { type: Array, required: true },
  page: Boolean,
});
const text = computed(() => props.events.map(event => JSON.stringify(event)).join("\n"));
const field = ref(null);
const manual = ref(false);
const copied = ref(false);
let timer;

function reset() {
  clearTimeout(timer);
  manual.value = copied.value = false;
}

watch(text, () => {
  reset();
  if (field.value) field.value.scrollTop = 0;
});
onUnmounted(reset);

async function selectText(value) {
  manual.value = true;
  await nextTick();
  if (!field.value || value !== text.value) return false;
  field.value.focus();
  field.value.select();
  return true;
}

async function copy(event) {
  const button = event.currentTarget;
  const value = text.value;
  reset();
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(value);
    } else {
      // Local HTTP deployments may only support copying an active selection.
      if (!await selectText(value) || !document.execCommand("copy")) return;
      manual.value = false;
      button.focus();
    }
    if (!button.isConnected || value !== text.value) return;
    copied.value = true;
    timer = setTimeout(reset, 2500);
  } catch {
    if (!button.isConnected || value !== text.value) return;
    await selectText(value);
  }
}
</script>

<template>
  <b v-if="page">JSONL · {{ t(events.length === 1 ? "logs.single" : "logs.events", { count: events.length }) }}</b>
  <button class="app-button" @click="copy">
    <AppIcon :name="copied ? 'check' : 'copy'" />{{ t(page ? "logs.copyPage" : "logs.copyEvent") }}
  </button>
  <StatusMessage :message="copied ? t('logs.copied') : manual ? t('logs.manual') : ''" :error="manual" />
  <textarea v-if="page || manual" ref="field" readonly spellcheck="false" :rows="page ? 16 : 6"
            :aria-label="t(page ? 'logs.rawPage' : 'logs.rawEvent')" :value="text"></textarea>
</template>

<style scoped>
.view-message { flex-basis: 100%; margin: 0; }
textarea:focus-visible { outline: 2px solid var(--app-accent); outline-offset: 3px; }
textarea {
  flex: 1 0 100%;
  min-width: 0;
  max-width: 100%;
  padding: .75rem;
  border: 1px solid var(--app-border);
  border-radius: .5rem;
  color: var(--app-text);
  background: var(--app-surface);
  font: .875rem/1.6 ui-monospace, monospace;
  overflow-wrap: anywhere;
  resize: vertical;
}
</style>
