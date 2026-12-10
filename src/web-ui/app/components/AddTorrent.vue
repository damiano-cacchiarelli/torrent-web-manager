<script setup>
import { ref } from "vue";
import { api } from "../api.js";
import StatusMessage from "./StatusMessage.vue";

const props = defineProps({
  instance: String,
  refresh: { type: Function, required: true },
});

const opener = ref(null);
const dialog = ref(null);
const source = ref("");
const busy = ref(false);
const notice = ref({});

async function addTorrent() {
  if (busy.value || !props.instance) return;
  busy.value = true;
  notice.value = { message: "Submitting link." };
  try {
    const outcome = await api("torrents/add", {
      method: "POST",
      params: { client_name: props.instance },
      body: { magnet: source.value },
    });
    const latest = await props.refresh();
    const visible = outcome.hash && latest?.some(torrent => torrent.hash === outcome.hash);
    notice.value = { message: visible ? "Torrent added to the instance."
      : "Link accepted. Refresh the list to check when the torrent appears." };
    source.value = "";
  } catch (error) {
    const uncertain = !error.status || error.status >= 500;
    if (uncertain) await props.refresh();
    notice.value = {
      message: error.message + (uncertain ? " Check the list before submitting again." : ""),
      error: true,
    };
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <button ref="opener" class="app-button app-button-primary" id="open-add" type="button"
          :disabled="!instance" @click="dialog.showModal()">Add torrent</button>
  <Teleport to="body">
    <dialog ref="dialog" id="add-dialog" aria-labelledby="add-title"
            @close="opener?.focus()" @cancel="busy && $event.preventDefault()">
      <form id="add-form" @submit.prevent="addTorrent">
        <h2 id="add-title">Add torrent</h2>
        <label class="field">Magnet link or torrent URL
          <input v-model="source" name="source" type="text" required inputmode="url" spellcheck="false"
                 aria-describedby="add-feedback" :disabled="busy" autofocus>
        </label>
        <StatusMessage id="add-feedback" v-bind="notice" />
        <div class="action-row">
          <button class="app-button" id="close-add" type="button" :disabled="busy" @click="dialog.close()">Close</button>
          <button class="app-button app-button-primary" type="submit" :disabled="busy">Add</button>
        </div>
      </form>
    </dialog>
  </Teleport>
</template>
