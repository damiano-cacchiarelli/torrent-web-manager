<script setup>
import { computed, onMounted, onUnmounted, reactive, ref } from "vue";
import AppHeader from "./components/AppHeader.vue";
import AppIcon from "./components/AppIcon.vue";
import StatusMessage from "./components/StatusMessage.vue";
import TaskFields from "./components/TaskFields.vue";
import { api } from "./api.js";
import { msg, t } from "./i18n.js";

function emptyDraft(category = "Files") {
  return { title: "", category, description: "", links: "" };
}

const createDraft = reactive(emptyDraft());
const editDraft = reactive(emptyDraft());
const tasks = ref([]);
const remaining = computed(() => tasks.value.filter(task => !task.completed).length);
const busy = ref(false);
const message = ref({});
const editMessage = ref({});
const editDialog = ref(null);
const editForm = ref(null);
let creation;
let editingId;
let read;

async function load() {
  const controller = new AbortController();
  read = controller;
  try {
    const saved = await api("tasks", { signal: controller.signal });
    if (read === controller) tasks.value = saved;
  } finally {
    if (read === controller) read = null;
  }
}

async function run(action, progress, feedback = message) {
  if (busy.value) return;
  busy.value = true;
  feedback.value = { message: msg(progress) };
  let result;
  try {
    result = await action?.();
    await load();
    message.value = { message: result || (tasks.value.length ? "" : msg("tasks.empty")) };
  } catch (error) {
    if (error.name === "AbortError") return;
    if (action) {
      try { await load(); } catch { /* Keep the last saved list visible. */ }
    }
    const target = editDialog.value?.open ? feedback : message;
    target.value = { message: [result, error.feedback ?? error.message], error: true };
  } finally {
    busy.value = false;
  }
}

function taskDetails(event, draft, feedback) {
  const title = draft.title.trim();
  if (!title) {
    feedback.value = { message: msg("tasks.enterTitle"), error: true };
    event.currentTarget.elements.title.focus();
    return;
  }
  return {
    title,
    category: draft.category,
    description: draft.description,
    magnet_links: draft.links.split("\n").map(link => link.trim()).filter(Boolean),
  };
}

function requestId() {
  // getRandomValues is available when the manager runs over plain HTTP.
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 15) | 64;
  bytes[8] = (bytes[8] & 63) | 128;
  const hex = Array.from(bytes, byte => byte.toString(16).padStart(2, "0")).join("");
  return [hex.slice(0, 8), hex.slice(8, 12), hex.slice(12, 16), hex.slice(16, 20), hex.slice(20)].join("-");
}

function createTask(event) {
  if (busy.value) return;
  const details = taskDetails(event, createDraft, message);
  if (!details) return;
  const payload = JSON.stringify(details);
  if (creation?.payload !== payload) creation = { payload, id: requestId() };
  void run(async () => {
    await api("tasks", { method: "POST", body: { ...details, request_id: creation.id } });
    Object.assign(createDraft, emptyDraft(createDraft.category));
    creation = null;
    return msg("tasks.added");
  }, "tasks.saving");
}

function startEditing(task) {
  editingId = task.id;
  Object.assign(editDraft, {
    title: task.title, category: task.category, description: task.description, links: task.magnet_links.join("\n"),
  });
  editMessage.value = {};
  editDialog.value.showModal();
  editForm.value.elements.title.focus();
}

function saveEdit(event) {
  const details = taskDetails(event, editDraft, editMessage);
  if (!details) return;
  void run(async () => {
    await api("tasks/" + editingId, { method: "PUT", body: details });
    editDialog.value.close();
    return msg("tasks.updated");
  }, "tasks.saving", editMessage);
}

function complete(task) {
  void run(async () => {
    await api("tasks/" + task.id, { method: "PATCH", body: { completed: true } });
    return msg("tasks.completed");
  }, "tasks.saving");
}

function remove(task) {
  if (!confirm(t("tasks.confirmDelete", { title: task.title }))) return;
  void run(async () => {
    await api("tasks/" + task.id, { method: "DELETE" });
    return msg("tasks.deleted");
  }, "tasks.deleting");
}

function refresh() {
  return run(null, "tasks.loading");
}
onMounted(refresh);
onUnmounted(() => {
  read?.abort();
  read = null;
});
</script>

<template>
  <AppHeader page="tasks" />
  <main class="app-width app-content detail-page tasks-page">
    <div class="page-heading">
      <h1>{{ t("nav.tasks") }}</h1>
      <button id="refresh-tasks" class="app-button" type="button" :disabled="busy" @click="refresh">
        <AppIcon name="refresh" />{{ t("common.refresh") }}
      </button>
    </div>
    <section class="task-panel" aria-labelledby="task-list-heading">
      <header class="list-heading">
        <h2 id="task-list-heading">{{ t("tasks.saved") }}</h2>
        <p v-if="tasks.length" class="result-count">{{ t("tasks.remaining", { remaining, total: tasks.length }) }}</p>
      </header>
      <form id="task-form" novalidate @submit.prevent="createTask">
        <fieldset class="task-form-fields" :disabled="busy">
          <TaskFields :draft="createDraft" message-id="task-message" collapsible>
            <button class="app-button app-button-primary task-create-button" type="submit">
              <AppIcon name="plus" />{{ t("tasks.add") }}
            </button>
          </TaskFields>
        </fieldset>
      </form>
      <StatusMessage id="task-message" v-bind="message" />
      <ul class="task-list" :aria-label="t('tasks.saved')">
        <li v-for="task in tasks" :key="task.id" :data-completed="task.completed ? '' : undefined">
          <button v-if="!task.completed" class="task-check" type="button" :disabled="busy"
                  :aria-label="t('tasks.completeTitle', { title: task.title })" @click="complete(task)">
            <span class="task-check-mark" aria-hidden="true"></span>
          </button>
          <span v-else class="task-check" aria-hidden="true"><span class="task-check-mark"><AppIcon name="check" /></span></span>
          <div class="task-copy">
            <strong>{{ task.title }}</strong>
            <span class="torrent-category">{{ t("category." + task.category, {}, task.category) }} · {{ t(task.completed ? "tasks.done" : "tasks.todo") }}</span>
            <p v-if="task.description" class="task-description">{{ task.description }}</p>
            <ul v-if="task.magnet_links.length" class="task-magnets" :aria-label="t('tasks.magnets')">
              <li v-for="(link, index) in task.magnet_links" :key="index"><a :href="link">{{ link }}</a></li>
            </ul>
          </div>
          <div class="action-row">
            <button class="app-button" type="button" :disabled="busy" :aria-label="t('tasks.editTitle', { title: task.title })" @click="startEditing(task)">{{ t("tasks.edit") }}</button>
            <button class="app-button" type="button" :disabled="busy" :aria-label="t('tasks.deleteTitle', { title: task.title })" @click="remove(task)">{{ t("tasks.delete") }}</button>
          </div>
        </li>
      </ul>
    </section>
  </main>
  <dialog id="edit-task-dialog" ref="editDialog" aria-labelledby="edit-task-heading" @cancel="busy && $event.preventDefault()">
    <form id="edit-task-form" ref="editForm" novalidate @submit.prevent="saveEdit">
      <h2 id="edit-task-heading">{{ t("tasks.editHeading") }}</h2>
      <fieldset class="task-form-fields" :disabled="busy">
        <TaskFields :draft="editDraft" message-id="edit-task-message" />
        <StatusMessage id="edit-task-message" v-bind="editMessage" />
        <div class="action-row">
          <button id="cancel-task-edit" class="app-button" type="button" @click="editDialog.close()">{{ t("common.cancel") }}</button>
          <button class="app-button app-button-primary" type="submit">{{ t("tasks.save") }}</button>
        </div>
      </fieldset>
    </form>
  </dialog>
</template>

<style scoped>
.task-form-fields {
  display: grid;
  gap: 0.75rem;
  min-width: 0;
  margin: 0;
  padding: 0;
  border: 0;
}
</style>
