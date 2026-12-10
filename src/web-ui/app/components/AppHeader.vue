<script setup>
import { onMounted, onUnmounted, ref, watch } from "vue";

defineProps({ page: String });

const storageKey = "torrent-web-manager.theme";
const system = matchMedia("(prefers-color-scheme: dark)");
const modes = ["system", "light", "dark"];

function readAppearance() {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey))?.appearance;
    if (modes.includes(saved)) return saved;
  } catch {
    // Theme controls remain available when storage is disabled.
  }
  return "system";
}

const appearance = ref(readAppearance());

function applyTheme() {
  document.documentElement.dataset.mode = appearance.value === "system"
    ? (system.matches ? "dark" : "light")
    : appearance.value;
}

function saveAppearance(event) {
  appearance.value = event.target.value;
  try {
    localStorage.setItem(storageKey, JSON.stringify({ appearance: appearance.value }));
  } catch {
    // The preference still applies for this page.
  }
}

function restoreAppearance(event) {
  if (event.key === storageKey || event.key === null) appearance.value = readAppearance();
}

watch(appearance, applyTheme, { immediate: true });
onMounted(() => {
  system.addEventListener("change", applyTheme);
  window.addEventListener("storage", restoreAppearance);
});
onUnmounted(() => {
  system.removeEventListener("change", applyTheme);
  window.removeEventListener("storage", restoreAppearance);
});
</script>

<template>
  <header class="app-header">
    <div class="app-width app-header-content">
      <a class="app-brand" href="/"><span class="app-mark" aria-hidden="true">↓</span> Torrent Web Manager</a>
      <nav aria-label="Workspace">
        <a href="/" :aria-current="page === 'torrents' ? 'page' : undefined">Torrents</a>
        <a href="/tasks.html" :aria-current="page === 'tasks' ? 'page' : undefined">Media tasks</a>
      </nav>
      <label class="theme-control"><span aria-hidden="true">Appearance</span>
        <select aria-label="Appearance" data-theme-appearance :value="appearance" @change="saveAppearance">
          <option value="system">System</option><option value="light">Light</option><option value="dark">Dark</option>
        </select>
      </label>
    </div>
  </header>
</template>
