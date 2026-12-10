<script setup>
import { onMounted, onUnmounted, reactive, ref } from "vue";
import AppHeader from "./components/AppHeader.vue";
import StatusMessage from "./components/StatusMessage.vue";
import TaskFields from "./components/TaskFields.vue";
import { api } from "./api.js";

function emptyDraft(category = "Files") {
  return { title: "", category, description: "", links: "" };
}

const createDraft = reactive(emptyDraft());
const editDraft = reactive(emptyDraft());
const tasks = ref([]);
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
  feedback.value = { message: progress };
  let result;
  try {
    result = await action?.();
    await load();
    message.value = { message: result || (tasks.value.length ? "" : "No media tasks yet.") };
  } catch (error) {
    if (error.name === "AbortError") return;
    if (action) {
      try { await load(); } catch { /* Keep the last saved list visible. */ }
    }
    const target = editDialog.value?.open ? feedback : message;
    target.value = { message: [result, error.message].filter(Boolean).join(" "), error: true };
  } finally {
    busy.value = false;
  }
}

function taskDetails(event, draft, feedback) {
  const title = draft.title.trim();
  if (!title) {
    feedback.value = { message: "Enter a task title.", error: true };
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
    return "Task added.";
  }, "Saving task.");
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
    return "Task updated.";
  }, "Saving task.", editMessage);
}

function complete(task) {
  void run(async () => {
    await api("tasks/" + task.id, { method: "PATCH", body: { completed: true } });
    return "Task completed.";
  }, "Saving task.");
}

function remove(task) {
  if (!confirm('Delete the media task "' + task.title + '" and its saved magnet links?')) return;
  void run(async () => {
    await api("tasks/" + task.id, { method: "DELETE" });
    return "Task deleted.";
  }, "Deleting task.");
}

function refresh() {
  return run(null, "Loading tasks.");
}
onMounted(refresh);
onUnmounted(() => {
  read?.abort();
  read = null;
});
</script>

<template>
  <AppHeader page="tasks" />
  <main class="app-width app-content detail-page">
    <div class="page-heading"><h1>Media tasks</h1><button id="refresh-tasks" class="app-button" type="button" :disabled="busy" @click="refresh">Refresh</button></div>
    <section class="task-panel">
      <form id="task-form" @submit.prevent="createTask">
        <fieldset class="task-form-fields" :disabled="busy">
          <TaskFields :draft="createDraft" message-id="task-message" />
          <button class="app-button app-button-primary" type="submit">Add task</button>
        </fieldset>
      </form>
      <StatusMessage id="task-message" v-bind="message" />
      <ul class="task-list" aria-label="Saved tasks">
        <li v-for="task in tasks" :key="task.id">
          <div class="task-copy">
            <strong>{{ task.title }}</strong>
            <span class="torrent-category">{{ task.category }} · {{ task.completed ? "Completed" : "To do" }}</span>
            <p v-if="task.description" class="task-description">{{ task.description }}</p>
            <ul v-if="task.magnet_links.length" class="task-magnets" aria-label="Magnet links">
              <li v-for="(link, index) in task.magnet_links" :key="index"><a :href="link">{{ link }}</a></li>
            </ul>
          </div>
          <div class="action-row">
            <button v-if="!task.completed" class="app-button" type="button" :disabled="busy" :aria-label="'Complete ' + task.title" @click="complete(task)">Complete</button>
            <button class="app-button" type="button" :disabled="busy" :aria-label="'Edit ' + task.title" @click="startEditing(task)">Edit</button>
            <button class="app-button" type="button" :disabled="busy" :aria-label="'Delete ' + task.title" @click="remove(task)">Delete</button>
          </div>
        </li>
      </ul>
    </section>
  </main>
  <dialog id="edit-task-dialog" ref="editDialog" aria-labelledby="edit-task-heading" @cancel="busy && $event.preventDefault()">
    <form id="edit-task-form" ref="editForm" @submit.prevent="saveEdit">
      <h2 id="edit-task-heading">Edit media task</h2>
      <fieldset class="task-form-fields" :disabled="busy">
        <TaskFields :draft="editDraft" message-id="edit-task-message" />
        <StatusMessage id="edit-task-message" v-bind="editMessage" />
        <div class="action-row">
          <button id="cancel-task-edit" class="app-button" type="button" @click="editDialog.close()">Cancel</button>
          <button class="app-button app-button-primary" type="submit">Save changes</button>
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
.task-form-fields > button { justify-self: start; }
</style>
