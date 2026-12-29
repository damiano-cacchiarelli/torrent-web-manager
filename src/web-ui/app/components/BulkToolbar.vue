<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from "vue";
import { isScopeSelected } from "../bulk-selection.js";
import { t } from "../i18n.js";
import AppIcon from "./AppIcon.vue";

const props = defineProps({
  visible: Array, matches: Array, selection: Array, hidden: Number, disabled: Boolean,
});
const emit = defineEmits(["toggle-scope", "start"]);
const actions = ["move", "stop", "remove"];
const count = computed(() => props.selection.length);
const selectedHashes = computed(() => new Set(props.selection.map(row => row.hash)));
const selectedText = computed(() => t(count.value === 1 ? "bulk.oneSelected" : "bulk.selected", { count: count.value }));
const hiddenText = computed(() => t(props.hidden === 1 ? "bulk.oneHidden" : "bulk.hidden", { count: props.hidden }));
const media = matchMedia("(max-width: 40rem)");
const phone = ref(media.matches);
const expanded = ref(false);
const bar = ref(null);
const trigger = ref(null);
const menu = ref(null);

// Keep the dropdown anchored as the toolbar sticks or the viewport changes.
function positionMenu() {
  if (!expanded.value || phone.value || !menu.value) return;
  const rect = trigger.value.getBoundingClientRect();
  const list = menu.value;
  const below = innerHeight - rect.bottom - 14;
  const above = rect.top - 14;
  const flip = below < list.scrollHeight + 2 && above > below;
  list.style.maxHeight = Math.max(0, flip ? above : below) + "px";
  list.style.top = (flip ? rect.top - list.offsetHeight - 6 : rect.bottom + 6) + "px";
  list.style.left = Math.max(8, rect.right - list.offsetWidth) + "px";
}

function resize() {
  phone.value = media.matches;
  if (phone.value && menu.value) {
    for (const key of ["top", "left", "maxHeight"]) menu.value.style[key] = "";
  }
  nextTick(positionMenu);
}

function close(restore = false) {
  expanded.value = false;
  if (restore) trigger.value?.focus({ preventScroll: true });
}

async function open(index = 0) {
  if (props.disabled) return;
  expanded.value = true;
  await nextTick();
  if (!phone.value && menu.value) {
    positionMenu();
    menu.value.querySelectorAll("button")[index].focus({ preventScroll: true });
  }
}

function outside(event) {
  if (!phone.value && !menu.value?.contains(event.target) && !trigger.value?.contains(event.target)) close();
}

function keydown(event) {
  if (event.key === "Escape" && !document.querySelector("dialog[open]")) {
    event.preventDefault();
    close(true);
    return;
  }
  if (phone.value || !menu.value?.contains(event.target)) return;
  if (event.key === "Tab") return close(true);
  const buttons = [...menu.value.querySelectorAll("button")];
  const index = buttons.indexOf(event.target);
  const next = {
    ArrowDown: (index + 1) % buttons.length, ArrowUp: (index + buttons.length - 1) % buttons.length,
    Home: 0, End: buttons.length - 1,
  }[event.key];
  if (next !== undefined) {
    event.preventDefault();
    buttons[next].focus();
  }
}

function choose(action) {
  close(action !== "view");
  emit("start", action);
}

watch(() => props.disabled, disabled => { if (disabled) close(); });
watch(expanded, (active, _, cleanup) => {
  if (!active) return;
  const controller = new AbortController();
  const options = { signal: controller.signal, capture: true };
  document.addEventListener("pointerdown", outside, options);
  document.addEventListener("focusin", outside, options);
  document.addEventListener("keydown", keydown, options);
  window.addEventListener("scroll", positionMenu, options);
  cleanup(() => controller.abort());
});

const observer = new ResizeObserver(() => {
  if (!bar.value) return;
  bar.value.closest(".transfer-list").style.setProperty("--bulk-height", bar.value.offsetHeight + "px");
  positionMenu();
});
onMounted(() => {
  observer.observe(bar.value);
  window.addEventListener("resize", resize);
});
onUnmounted(() => {
  observer.disconnect();
  window.removeEventListener("resize", resize);
});
</script>

<template>
  <div ref="bar" class="bulk-bar">
    <div class="bulk-scope">
      <button class="app-button" id="select-page" :disabled="!visible.length"
              :aria-pressed="isScopeSelected(visible, selectedHashes)" @click="emit('toggle-scope', visible)">
        <span>{{ t("bulk.page") }}</span><b>{{ visible.length }}</b>
      </button>
      <button class="app-button" id="select-all" :disabled="!matches.length" :title="t('bulk.matches')"
              :aria-pressed="isScopeSelected(matches, selectedHashes)" @click="emit('toggle-scope', matches)">
        <span>{{ t("bulk.all") }}</span><b>{{ matches.length }}</b>
      </button>
    </div>
    <div class="bulk-controls">
      <div role="status" aria-atomic="true">
        <button id="bulk-view" :disabled="!count" :title="t('bulk.view')"
                :aria-label="[t('bulk.view'), selectedText, hiddenText].join(' · ')" @click="choose('view')">
          <AppIcon name="eye" />
          <span class="bulk-count"><strong>{{ selectedText }}</strong><span class="result-count">{{ hiddenText }}</span></span>
        </button>
      </div>
      <button ref="trigger" class="app-button app-button-primary" id="bulk-actions" :disabled="disabled"
              :aria-expanded="expanded" aria-controls="bulk-commands" :aria-haspopup="phone ? undefined : 'menu'"
              @click="expanded ? close() : open()" @keydown.down.prevent="open()" @keydown.up.prevent="open(actions.length - 1)">
        {{ t("bulk.actions") }}<AppIcon name="down" />
      </button>
    </div>
    <div id="bulk-commands" ref="menu" v-show="expanded" :role="phone ? 'group' : 'menu'" aria-labelledby="bulk-actions">
      <div v-if="!phone" class="result-count">{{ selectedText }} · {{ hiddenText }}</div>
      <button v-for="action in actions" :key="action" :id="'bulk-' + action" :disabled="disabled"
              class="app-button" :role="phone ? undefined : 'menuitem'" :tabindex="phone ? 0 : -1" @click="choose(action)">
        <AppIcon :name="action === 'remove' ? 'trash' : action" />
        <span>{{ t("bulk." + action) }}<small>{{ t("bulk." + action + "Hint") }}</small></span>
      </button>
    </div>
  </div>
</template>
