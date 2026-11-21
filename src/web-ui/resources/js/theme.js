(() => {
  const root = document.documentElement;
  const systemAppearance = window.matchMedia("(prefers-color-scheme: dark)");
  const storageKey = "torrent-web-manager.theme";
  const appearances = ["system", "light", "dark"];

  function readPreferences() {
    try {
      return JSON.parse(localStorage.getItem(storageKey));
    } catch {
      return null;
    }
  }

  let appearance;

  function applyTheme() {
    root.dataset.mode = appearance === "system"
      ? (systemAppearance.matches ? "dark" : "light")
      : appearance;
  }

  function restorePreferences() {
    const saved = readPreferences();
    appearance = appearances.includes(saved?.appearance) ? saved.appearance : "system";
    applyTheme();
  }

  restorePreferences();
  if (systemAppearance.addEventListener) systemAppearance.addEventListener("change", applyTheme);
  else systemAppearance.addListener(applyTheme);

  document.addEventListener("DOMContentLoaded", () => {
    const appearanceSelect = document.querySelector("[data-theme-appearance]");

    appearanceSelect.value = appearance;
    appearanceSelect.addEventListener("change", () => {
      appearance = appearanceSelect.value;
      applyTheme();

      try {
        localStorage.setItem(storageKey, JSON.stringify({ appearance }));
      } catch {
        // The selected theme still applies for this page when storage is unavailable.
      }
    });
    window.addEventListener("storage", (event) => {
      if (event.key === storageKey || event.key === null) {
        restorePreferences();
        appearanceSelect.value = appearance;
      }
    });
  });
})();
