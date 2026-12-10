<script setup>
import AppHeader from "./components/AppHeader.vue";
import TorrentDetails from "./components/TorrentDetails.vue";
import { dashboardParams } from "./dashboard-query.js";

const params = new URLSearchParams(location.search);
const filters = dashboardParams().toString();
</script>

<template>
  <AppHeader />
  <main class="app-width app-content detail-page">
    <a :href="filters ? '/?' + filters : '/'" class="app-back">← Torrents</a>
    <div data-torrent-details>
      <TorrentDetails heading="h1" :hash="params.get('id') || undefined"
                      :client-name="params.get('client_name') || undefined" />
    </div>
  </main>
</template>
