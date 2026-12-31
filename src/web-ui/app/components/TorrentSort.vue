<script setup>
import { nextTick, ref } from "vue";
import { t } from "../i18n.js";
import { findOrder, orderLabel, sortFields } from "../torrent-list.js";
import AppIcon from "./AppIcon.vue";

const order = defineModel({ type: Object, required: true });
const trigger = ref(null);
const dialog = ref(null);
const draft = ref(null);

async function open() {
  draft.value = order.value;
  await nextTick();
  dialog.value.showModal();
  dialog.value.querySelector("input:checked").focus();
}

function choose(field) {
  if (field.key === order.value.field.key) draft.value = order.value;
  else if (!field.asc) draft.value = findOrder("client");
  else draft.value = findOrder(field.key + (field.descending ? "-desc" : "-asc"));
}

function apply() {
  order.value = draft.value;
  dialog.value.close();
}
</script>

<template>
  <button type="button" ref="trigger" class="app-button phone-icon" id="sort-torrents"
          :class="{ 'sort-active': order.direction }" aria-haspopup="dialog" aria-controls="sort-dialog"
          :aria-label="t('sort.button') + ', ' + orderLabel(order)" @click="open">
    <AppIcon name="sort" /><span>{{ t("sort.button") }}</span>
  </button>
  <dialog ref="dialog" id="sort-dialog" aria-labelledby="sort-title" @close="trigger.focus()">
    <form v-if="draft" @submit.prevent="apply">
      <h2 id="sort-title">{{ t("sort.title") }}</h2>
      <fieldset class="theme-options">
        <legend>{{ t("sort.by") }}</legend>
        <label v-for="field in sortFields" :key="field.key">
          <input type="radio" name="sort-field" :value="field.key" :checked="draft.field.key === field.key"
                 @change="choose(field)">
          {{ t(field.label) }}
        </label>
      </fieldset>
      <fieldset v-if="draft.direction" class="theme-options sort-directions">
        <legend>{{ t("sort.direction") }}</legend>
        <label v-for="direction in ['asc', 'desc']" :key="direction">
          <input type="radio" name="sort-direction" :value="direction" :checked="draft.direction === direction"
                 @change="draft = findOrder(draft.field.key + '-' + direction)">
          {{ t(draft.field[direction]) }}
        </label>
      </fieldset>
      <div class="action-row">
        <button type="button" class="app-button" @click="dialog.close()">{{ t("common.cancel") }}</button>
        <button type="submit" class="app-button app-button-primary">{{ t("sort.apply") }}</button>
      </div>
    </form>
  </dialog>
</template>
