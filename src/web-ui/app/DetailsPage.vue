<script setup>
import AppHeader from "./components/AppHeader.vue";
import TorrentDetails from "./components/TorrentDetails.vue";
import { dashboardParams } from "./dashboard-query.js";
import { t } from "./i18n.js";

const params = new URLSearchParams(location.search);
const listParams = dashboardParams().toString();
const torrentsHref = listParams ? "/?" + listParams : "/";

function updateTransfer({ removed }) {
  if (removed) location.replace(torrentsHref);
}
</script>

<template>
  <AppHeader page="details" :torrents-href="torrentsHref" />
  <main class="app-width app-content detail-page">
    <a :href="torrentsHref" class="app-back">{{ t("details.back") }}</a>
    <div data-torrent-details>
      <TorrentDetails heading="h1" :hash="params.get('id') || undefined"
                      :client-name="params.get('client_name') || undefined" @transfer-change="updateTransfer" />
    </div>
  </main>
</template>
