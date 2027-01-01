<script setup>
import { ref } from "vue";
import { appearance, modes, setAppearance } from "./appearance.js";
import AppHeader from "./components/AppHeader.vue";
import CategorySettings from "./components/CategorySettings.vue";
import { language, languages, setLanguage, t } from "./i18n.js";
import { defaultOrder, findOrder, orderLabel, orders, saveOrder } from "./torrent-list.js";

const order = ref(defaultOrder());
const saveFailed = ref(false);

function changeOrder(event) {
  const choice = findOrder(event.target.value);
  try {
    saveOrder(choice);
    order.value = choice;
    saveFailed.value = false;
  } catch {
    event.target.value = order.value.id;
    saveFailed.value = true;
  }
}
</script>

<template>
  <AppHeader page="settings" />
  <main class="app-width app-content detail-page settings-page">
    <div class="page-heading"><h1>{{ t("nav.settings") }}</h1></div>
    <section class="task-panel" aria-labelledby="appearance-heading">
      <h2 id="appearance-heading">{{ t("header.appearance") }}</h2>
      <fieldset class="theme-options">
        <legend>{{ t("settings.chooseTheme") }}</legend>
        <label v-for="mode in modes" :key="mode">
          <input type="radio" name="theme" :value="mode" :checked="appearance === mode"
                 @change="setAppearance(mode)">
          <span><strong>{{ t("header.theme." + mode) }}</strong>
            <small v-if="mode === 'system'">{{ t("settings.systemTheme") }}</small>
          </span>
        </label>
      </fieldset>
    </section>
    <section class="task-panel" aria-labelledby="language-heading">
      <h2 id="language-heading"><label for="settings-language">{{ t("settings.language") }}</label></h2>
      <div class="field">
        <select id="settings-language" :value="language" @change="setLanguage($event.target.value)">
          <option v-for="option in languages" :key="option.code" :value="option.code" :lang="option.code">
            {{ option.label }}
          </option>
        </select>
      </div>
    </section>
    <section class="task-panel" aria-labelledby="order-heading">
      <h2 id="order-heading"><label for="settings-order">{{ t("settings.order") }}</label></h2>
      <div class="field">
        <select id="settings-order" :value="order.id" aria-describedby="order-help" @change="changeOrder">
          <option v-for="choice in orders" :key="choice.id" :value="choice.id">{{ orderLabel(choice) }}</option>
        </select>
        <span id="order-help">{{ t("settings.orderHelp") }}</span>
      </div>
      <p v-if="saveFailed" class="view-message" data-type="error" role="alert">{{ t("settings.orderError") }}</p>
    </section>
    <CategorySettings />
  </main>
</template>
