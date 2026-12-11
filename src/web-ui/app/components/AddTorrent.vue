<script setup>
import { ref } from "vue";
import { api } from "../api.js";
import { msg, t } from "../i18n.js";
import { magnetHashes } from "../magnet-hashes.js";
import AppIcon from "./AppIcon.vue";
import StatusMessage from "./StatusMessage.vue";

const props = defineProps({
  instance: String,
  refresh: { type: Function, required: true },
  torrentHref: { type: Function, required: true },
});

const opener = ref(null);
const dialog = ref(null);
const sourceInput = ref(null);
const source = ref("");
const busy = ref(false);
const notice = ref({});
const verification = ref(null);
const matchedTorrent = ref(null);
const canResubmit = ref(false);

function sourceChanged(event) {
  if (event.target.value.trim() === verification.value?.link) return;
  verification.value = null;
  matchedTorrent.value = null;
  canResubmit.value = false;
  notice.value = {};
}

async function checkResult(submission) {
  const latest = await props.refresh(submission.instance);
  const match = latest?.find(torrent =>
    [torrent.hash, torrent.infohash_v1, torrent.infohash_v2].some(hash =>
      hash && submission.hashes.includes(hash.toLowerCase())));
  matchedTorrent.value = match || null;
  if (match || submission.outcome === "duplicate") {
    verification.value = null;
    notice.value = { message: msg(submission.outcome === "duplicate" ? "api.duplicateTorrent" : "add.visible") };
    if (submission.outcome !== "duplicate") source.value = "";
    return;
  }
  const accepted = submission.outcome === "accepted";
  const needsCheck = !accepted || submission.hashes.length > 0;
  verification.value = needsCheck ? submission : null;
  canResubmit.value = !accepted && Boolean(latest);
  notice.value = { message: msg(accepted ? "add.accepted" : "add.uncertain") };
  if (!needsCheck) source.value = "";
}

async function submit({ resubmit = false } = {}) {
  if (busy.value || !props.instance) return;
  const link = source.value.trim();
  if (!link) {
    notice.value = { message: msg("add.missing"), error: true };
    sourceInput.value.focus();
    return;
  }
  busy.value = true;
  canResubmit.value = false;
  matchedTorrent.value = null;
  try {
    if (verification.value && !resubmit) {
      notice.value = { message: msg("add.checking") };
      await checkResult(verification.value);
      return;
    }

    verification.value = null;
    const submission = { link, instance: props.instance, hashes: magnetHashes(link), outcome: "accepted" };
    notice.value = { message: msg("add.submitting") };
    try {
      const result = await api("torrents/add", {
        method: "POST",
        params: { client_name: submission.instance },
        body: { magnet: link },
        validate: value => value?.status === "ok" && value.outcome === "accepted"
          && (value.hash === null || typeof value.hash === "string" && /^(?:[a-f0-9]{40}|[a-f0-9]{64})$/i.test(value.hash)),
      });
      if (result.hash) submission.hashes.push(result.hash.toLowerCase());
    } catch (error) {
      if (error.status === 409 && error.feedback?.key === "api.duplicateTorrent") {
        submission.outcome = "duplicate";
      } else if (error.unexpected || !error.status || error.status >= 500) {
        submission.outcome = "uncertain";
      } else {
        notice.value = { message: error.feedback ?? error.message, error: true };
        return;
      }
    }
    notice.value = { message: msg("add.checking") };
    await checkResult(submission);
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
      <form id="add-form" novalidate @submit.prevent="submit()">
        <h2 id="add-title">{{ t("add.title") }}</h2>
        <label class="field">{{ t("add.source") }}
          <input ref="sourceInput" v-model="source" name="source" type="text" required inputmode="url" spellcheck="false"
                 aria-describedby="add-feedback" :readonly="busy" @input="sourceChanged" autofocus>
        </label>
        <StatusMessage id="add-feedback" v-bind="notice" />
        <div class="action-row">
          <button class="app-button" id="close-add" type="button" :disabled="busy" @click="dialog.close()">{{ t("common.close") }}</button>
          <a v-if="matchedTorrent" class="app-button" :href="torrentHref(matchedTorrent)">{{ t("add.openTorrent") }}</a>
          <button v-if="canResubmit" class="app-button" type="button" @click="submit({ resubmit: true })">{{ t("add.resubmit") }}</button>
          <button class="app-button app-button-primary" type="submit" :disabled="busy">{{ t(verification ? "add.checkAgain" : "common.add") }}</button>
        </div>
      </form>
    </dialog>
  </Teleport>
</template>
