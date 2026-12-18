<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref } from "vue";
import { t } from "../i18n.js";
import { statusByValue, statusOptions } from "../torrent-status.js";
import AppIcon from "./AppIcon.vue";

const model = defineModel({ type: String, required: true });
const selected = computed(() => statusByValue.get(model.value));
const root = ref(null);
const trigger = ref(null);
const listbox = ref(null);
const expanded = ref(false);
const activeIndex = ref(0);
let typed = "";
let lastTyped = 0;

function open() {
  activeIndex.value = statusOptions.indexOf(selected.value);
  expanded.value = true;
  trigger.value.focus({ preventScroll: true });
  revealActive();
}

function close() {
  expanded.value = false;
  typed = "";
}

function choose(index) {
  model.value = statusOptions[index].value;
  close();
  trigger.value.focus({ preventScroll: true });
}

async function revealActive() {
  await nextTick();
  if (expanded.value) listbox.value.children[activeIndex.value]?.scrollIntoView({ block: "nearest" });
}

function dismissOutside(event) {
  if (expanded.value && !root.value.contains(event.target)) close();
}

function navigate(event) {
  if (event.ctrlKey || event.metaKey || event.altKey) return;
  const { key } = event;
  if (key === "Tab") {
    if (expanded.value) choose(activeIndex.value);
    return;
  }
  if (key === "Escape") {
    if (expanded.value) {
      event.preventDefault();
      event.stopPropagation();
      close();
    }
    return;
  }
  if (key === "Enter" || key === " ") {
    event.preventDefault();
    if (expanded.value) choose(activeIndex.value);
    else open();
    return;
  }
  if (["ArrowDown", "ArrowUp", "Home", "End"].includes(key)) {
    event.preventDefault();
    const alreadyOpen = expanded.value;
    if (!alreadyOpen) open();
    if (key === "Home") activeIndex.value = 0;
    else if (key === "End") activeIndex.value = statusOptions.length - 1;
    else if (alreadyOpen) {
      const step = key === "ArrowDown" ? 1 : -1;
      activeIndex.value = Math.max(0, Math.min(statusOptions.length - 1, activeIndex.value + step));
    }
    revealActive();
    return;
  }
  if (key.length === 1) {
    event.preventDefault();
    if (!expanded.value) open();
    const now = performance.now();
    typed = (now - lastTyped < 600 ? typed : "") + key.toLocaleLowerCase();
    lastTyped = now;
    const match = statusOptions.findIndex(option => t(option.label).toLocaleLowerCase().startsWith(typed));
    if (match >= 0) {
      activeIndex.value = match;
      revealActive();
    }
  }
}

onMounted(() => document.addEventListener("pointerdown", dismissOutside));
onUnmounted(() => document.removeEventListener("pointerdown", dismissOutside));
</script>

<template>
  <div ref="root" class="field status-filter">
    <label id="status-label" for="status">{{ t("common.status") }}</label>
    <button id="status" ref="trigger" class="status-trigger" type="button" role="combobox"
            aria-labelledby="status-label" aria-describedby="status-value" aria-controls="status-options"
            :aria-expanded="expanded" :aria-activedescendant="expanded ? 'status-option-' + activeIndex : undefined"
            @click="expanded ? close() : open()" @keydown="navigate" @blur="close">
      <AppIcon :name="selected.icon" />
      <span id="status-value">{{ t(selected.label) }}</span>
      <AppIcon class="status-chevron" name="right" />
    </button>
    <ul v-show="expanded" id="status-options" ref="listbox" class="status-options" role="listbox"
        aria-labelledby="status-label">
      <li v-for="(option, index) in statusOptions" :id="'status-option-' + index" :key="option.value"
          role="option" :aria-selected="option.value === model" :data-active="index === activeIndex ? '' : undefined"
          @mousedown.prevent @click="choose(index)">
        <AppIcon :name="option.icon" />
        <span>{{ t(option.label) }}</span>
      </li>
    </ul>
  </div>
</template>
