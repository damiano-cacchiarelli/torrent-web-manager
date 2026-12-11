<script setup>
import { appearance, modes, setAppearance } from "./appearance.js";
import AppHeader from "./components/AppHeader.vue";
import { t } from "./i18n.js";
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
  </main>
</template>
