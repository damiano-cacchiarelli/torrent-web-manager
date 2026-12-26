import { computed, nextTick, onMounted, onUnmounted, ref, watch } from "vue";

export function useBulkSelection(instance, torrents, visible) {
  const selecting = ref(false);
  const hashes = ref(new Set());
  const selection = computed(() => (torrents.value || []).filter(row => hashes.value.has(row.hash)));
  const selectButton = ref(null);
  let anchor, hold, suppressTap = false;

  function clear(focus = true) {
    cancelHold();
    hashes.value.clear();
    selecting.value = false;
    anchor = null;
    if (focus) nextTick(() => selectButton.value?.focus());
  }

  watch(instance, () => clear(false), { flush: "sync" });
  watch(torrents, rows => {
    if (!rows || !hashes.value.size) return;
    hashes.value = new Set(selection.value.map(row => row.hash));
    if (!hashes.value.size) clear(false);
  }, { flush: "sync" });
  watch(visible, () => { anchor = null; cancelHold(); });

  function selectRows(rows) {
    for (const row of rows) hashes.value.add(row.hash);
    anchor = null;
  }

  function toggle(hash, range) {
    const start = visible.value.findIndex(row => row.hash === anchor);
    const end = visible.value.findIndex(row => row.hash === hash);
    if (end < 0) return;
    const rows = range && start >= 0 ? visible.value.slice(Math.min(start, end), Math.max(start, end) + 1)
      : [visible.value[end]];
    const add = !hashes.value.has(hash);
    for (const row of rows) {
      if (add) hashes.value.add(row.hash);
      else hashes.value.delete(row.hash);
    }
    anchor = hash;
    if (!hashes.value.size) clear();
  }

  function cancelHold() {
    clearTimeout(hold?.timer);
    hold = null;
  }

  function pointerDown(event) {
    cancelHold();
    suppressTap = false;
    const row = event.target.closest("#torrent-table tbody tr");
    if (!row || selecting.value || event.pointerType !== "touch" || !event.isPrimary) return;
    hold = { x: event.clientX, y: event.clientY, timer: setTimeout(async () => {
      cancelHold();
      const top = row.getBoundingClientRect().top;
      selecting.value = suppressTap = true;
      toggle(row.dataset.hash, false);
      await nextTick();
      window.scrollBy(0, row.getBoundingClientRect().top - top);
      const bar = document.querySelector(".bulk-bar");
      if (bar && getComputedStyle(bar).position === "fixed" &&
          row.getBoundingClientRect().bottom > bar.getBoundingClientRect().top) row.scrollIntoView({ block: "center" });
    }, 500) };
  }

  // Entering selection can put a different control under the finger on release.
  function captureTap(event) {
    if (!suppressTap || !event.detail) return;
    suppressTap = false;
    event.preventDefault();
    event.stopPropagation();
  }
  function contextMenu(event) {
    if (hold || suppressTap) event.preventDefault();
  }
  function pointerMove(event) {
    if (hold && Math.hypot(event.clientX - hold.x, event.clientY - hold.y) > 8) cancelHold();
  }
  function escape(event) {
    if (event.key === "Escape" && selecting.value && !document.querySelector("dialog[open]")) clear();
  }
  const listeners = { pointerdown: pointerDown, pointermove: pointerMove, pointercancel: cancelHold,
    pointerup: cancelHold, scroll: cancelHold, blur: cancelHold, click: captureTap, keydown: escape,
    contextmenu: contextMenu, pagehide: () => clear(false) };
  onMounted(() => {
    for (const [type, handler] of Object.entries(listeners)) window.addEventListener(type, handler, true);
  });
  onUnmounted(() => {
    cancelHold();
    for (const [type, handler] of Object.entries(listeners)) window.removeEventListener(type, handler, true);
  });
  return { selecting, hashes, selection, selectButton, clear, selectRows, toggle };
}
