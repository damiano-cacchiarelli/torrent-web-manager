<script setup>
import { nextTick, onMounted, ref } from "vue";
import { activeInstance, api } from "../api.js";
import { msg, t } from "../i18n.js";
import AppIcon from "./AppIcon.vue";
import StatusMessage from "./StatusMessage.vue";

const instance = ref("");
const categories = ref([]);
const name = ref("");
const heading = ref(null);
const dialog = ref(null);
const removal = ref(null);
const busy = ref(true);
const loadError = ref(null);
const notice = ref({});
let opener;

async function loadCategories() {
  loadError.value = null;
  try {
    instance.value = await activeInstance();
    categories.value = await api("torrents/categories/details", {
      params: { client_name: instance.value },
      validate: rows => Array.isArray(rows) && rows.every(row => typeof row?.name === "string"
        && Number.isSafeInteger(row.count) && row.count >= 0 && typeof row.has_subcategories === "boolean"),
    });
  } catch (error) {
    loadError.value = error.feedback ?? error.message;
  }
}

async function refresh() {
  busy.value = true;
  await loadCategories();
  busy.value = false;
}

onMounted(refresh);

function openRemoval(category, event) {
  if (busy.value || loadError.value || category.has_subcategories) return;
  opener = event.currentTarget;
  // A tap can leave a text input focused. Let the native dialog record the button instead.
  opener.focus();
  removal.value = category;
  dialog.value.showModal();
}

function restoreFocus() {
  removal.value = null;
  (opener?.isConnected && !opener.disabled ? opener : heading.value)?.focus();
  opener = null;
}

async function changeCategory(remove = false) {
  if (busy.value || loadError.value || !instance.value) return;
  const selected = removal.value;
  const category = remove ? selected?.name : name.value.trim();
  if (!category || (remove && selected.has_subcategories)) return;
  busy.value = true;
  notice.value = { message: msg("categorySettings.saving") };
  try {
    await api(remove ? "torrents/categories/remove" : "torrents/categories", {
      method: "POST",
      params: { client_name: instance.value },
      body: remove ? { name: category, expected_count: selected.count } : { name: category },
      validate: result => result?.status === "ok" && result.outcome === "confirmed",
    });
    if (!remove) name.value = "";
    notice.value = { message: msg(remove ? "categorySettings.removed" : "categorySettings.created", { name: category }) };
  } catch (error) {
    notice.value = { message: error.feedback ?? error.message, error: true };
  } finally {
    await loadCategories();
    busy.value = false;
    if (remove) {
      await nextTick();
      dialog.value.close();
    }
  }
}
</script>

<template>
  <section class="task-panel" aria-labelledby="category-settings-heading" :aria-busy="busy">
    <h2 id="category-settings-heading" ref="heading" tabindex="-1">{{ t("categorySettings.title") }}</h2>
    <StatusMessage v-if="loadError" :message="loadError" error />
    <button v-if="loadError" class="app-button category-settings-refresh" type="button" :disabled="busy" @click="refresh">
      {{ t("common.refresh") }}
    </button>
    <p v-else-if="busy && !categories.length" class="muted" role="status">{{ t("add.categoryLoading") }}</p>
    <p v-else-if="!categories.length" class="muted">{{ t("categorySettings.empty") }}</p>
    <ul v-if="categories.length" class="category-settings-list">
      <li v-for="category in categories" :key="category.name">
        <div>
          <strong>{{ category.name }}</strong>
          <div class="muted">{{ t("categorySettings.count", { count: category.count }) }}</div>
          <div v-if="category.has_subcategories" class="muted">{{ t("api.categoryHasChildren") }}</div>
        </div>
        <button class="app-button category-settings-remove" type="button"
                :aria-label="t('categorySettings.removeName', { name: category.name })"
                :disabled="busy || Boolean(loadError) || category.has_subcategories"
                @click="openRemoval(category, $event)">
          <AppIcon name="trash" />
        </button>
      </li>
    </ul>
    <form class="category-settings-form" @submit.prevent="changeCategory()">
      <label class="field" for="category-name">
        {{ t("categorySettings.name") }}
        <input id="category-name" v-model="name" type="text" autocomplete="off" :readonly="busy">
      </label>
      <button class="app-button app-button-primary" :disabled="busy || Boolean(loadError) || !name.trim()">
        {{ t("categorySettings.add") }}
      </button>
    </form>
    <StatusMessage id="category-settings-feedback" v-bind="notice" />
  </section>
  <Teleport to="body">
    <dialog ref="dialog" class="torrent-remove-dialog" aria-labelledby="category-remove-title"
            aria-describedby="category-remove-description" @close="restoreFocus" @cancel="busy && $event.preventDefault()">
      <form @submit.prevent="changeCategory(true)">
        <h2 id="category-remove-title">{{ t("categorySettings.removeName", { name: removal?.name }) }}</h2>
        <p id="category-remove-description" class="view-message">
          {{ t(removal?.count ? "categorySettings.removeInUse" : "categorySettings.removeEmpty", { count: removal?.count }) }}
        </p>
        <p v-if="busy" class="view-message" role="status">{{ t("categorySettings.saving") }}</p>
        <div class="action-row">
          <button type="button" class="app-button" :disabled="busy" autofocus @click="dialog.close()">{{ t("common.cancel") }}</button>
          <button class="app-button app-button-danger" :disabled="busy">{{ t("categorySettings.remove") }}</button>
        </div>
      </form>
    </dialog>
  </Teleport>
</template>
