<script setup>
import { ref } from "vue";
import { api } from "../api.js";
import { msg, t } from "../i18n.js";
import AppIcon from "./AppIcon.vue";
import StatusMessage from "./StatusMessage.vue";

const props = defineProps({
  instance: String,
  refresh: { type: Function, required: true },
});

const opener = ref(null);
const dialog = ref(null);
const sourceInput = ref(null);
const source = ref("");
const busy = ref(false);
const notice = ref({});

async function addTorrent() {
  if (busy.value || !props.instance) return;
  if (!source.value.trim()) {
    notice.value = { message: msg("add.missing"), error: true };
    sourceInput.value.focus();
    return;
  }
  busy.value = true;
  notice.value = { message: msg("add.submitting") };
  try {
    const outcome = await api("torrents/add", {
      method: "POST",
      params: { client_name: props.instance },
      body: { magnet: source.value },
    });
    const latest = await props.refresh();
    const visible = outcome.hash && latest?.some(torrent => torrent.hash === outcome.hash);
    notice.value = { message: msg(visible ? "add.visible" : "add.accepted") };
    source.value = "";
  } catch (error) {
    const uncertain = !error.status || error.status >= 500;
    if (uncertain) await props.refresh();
    notice.value = {
      message: [error.feedback ?? error.message, uncertain && msg("add.retry")],
      error: true,
    };
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <button ref="opener" class="app-button app-button-primary" id="open-add" type="button"
          :disabled="!instance" @click="dialog.showModal()"><AppIcon name="plus" />{{ t("add.title") }}</button>
  <Teleport to="body">
    <dialog ref="dialog" id="add-dialog" aria-labelledby="add-title"
            @close="opener?.focus()" @cancel="busy && $event.preventDefault()">
      <form id="add-form" novalidate @submit.prevent="addTorrent">
        <h2 id="add-title">{{ t("add.title") }}</h2>
        <label class="field">{{ t("add.source") }}
          <input ref="sourceInput" v-model="source" name="source" type="text" required inputmode="url" spellcheck="false"
                 aria-describedby="add-feedback" :disabled="busy" autofocus>
        </label>
        <StatusMessage id="add-feedback" v-bind="notice" />
        <div class="action-row">
          <button class="app-button" id="close-add" type="button" :disabled="busy" @click="dialog.close()">{{ t("common.close") }}</button>
          <button class="app-button app-button-primary" type="submit" :disabled="busy">{{ t("common.add") }}</button>
        </div>
      </form>
    </dialog>
  </Teleport>
</template>
