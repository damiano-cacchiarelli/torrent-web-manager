<script setup>
defineProps({ name: { type: String, required: true } });

const paths = {
  filter: "M3 5h18l-7 8v5l-4 2v-7z",
  sort: "M7 20V4m-4 4 4-4 4 4m6-4v16m-4-4 4 4 4-4",
  play: "M6 4v16l13-8z",
  active: "M2 12h5l3-9 4 18 3-9h5",
  idle: "M3 12h18",
  wait: "M8 5v14m8-14v14",
  waitUp: "M9 5 4 10m5-5 5 5M9 5v14M18 5v14",
  waitDown: "M9 19 4 14m5 5 5-5M9 5v14M18 5v14",
  code: "m7 7-5 5 5 5m10-10 5 5-5 5M14 4l-4 16",
  copy: "M9 9h11v12H9zM15 6V3H4v12h2",
  download: "M12 3v12m-5-5 5 5 5-5M5 18v2h14v-2",
  upload: "M12 16V4m-5 5 5-5 5 5M5 18v2h14v-2",
  list: "M4 5h16v14H4z M8 10h8 M8 14h8",
  task: "M4 5h16v14H4z M8 12l3 3 5-6",
  logs: "M4 4h16v16H4z M8 8h8M8 12h8M8 16h4",
  settings: "M4 6h4m4 0h8M4 12h10m4 0h2M4 18h6m4 0h6M8 4v4m10 2v4m-8 2v4",
  menu: "M4 6h16M4 12h16M4 18h16",
  close: "m6 6 12 12M18 6 6 18",
  plus: "M12 5v14M5 12h14",
  refresh: "M20 5v5h-5m5 0A8 8 0 1 0 19 17",
  warning: "M10.3 5 3.6 17a1.7 1.7 0 0 0 1.5 2.5h13.8a1.7 1.7 0 0 0 1.5-2.5L13.7 5a2 2 0 0 0-3.4 0zM12 9v4m0 3h.01",
  search: "M16 10.5a5.5 5.5 0 1 1-11 0 5.5 5.5 0 0 1 11 0zm-1 4.5 4 4",
  file: "M6 3h8l4 4v14H6zM14 3v5h4M9 12h6m-6 4h6",
  folder: "M3 19V5h6l2 3h10v11z",
  left: "m14 6-6 6 6 6",
  right: "m10 6 6 6-6 6",
  down: "m6 9 6 6 6-6",
  eye: "M2 12Q12 -3 22 12Q12 27 2 12ZM15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0",
  open: "M13 5h6v6m0-6-8 8m7 0v6H5V6h6",
  check: "m6 12 4 4 8-8",
  stop: "M6 6h12v12H6z",
  clock: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0zM12 7v5l3 2",
  move: "M4 12h16M8 8l-4 4 4 4m8-8 4 4-4 4",
  help: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0zM9.5 9a2.5 2.5 0 1 1 3.75 2.17C12.4 11.65 12 12 12 13m0 3h.01",
  trash: "M4 7h16M9 7V4h6v3m3 0-1 13H7L6 7m4 4v5m4-5v5"
};
</script>

<template>
  <svg class="app-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
    <path :d="paths[name]" />
  </svg>
</template>
