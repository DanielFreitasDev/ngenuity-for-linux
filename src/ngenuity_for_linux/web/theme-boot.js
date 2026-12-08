// Applies the theme before the first paint (avoids flashing the wrong theme).
(() => {
  let pref = "dark";
  try {
    pref = localStorage.getItem("hx-theme") || "dark";
  } catch {
    /* no storage available */
  }
  const dark = pref === "auto" ? matchMedia("(prefers-color-scheme: dark)").matches : pref !== "light";
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  document.documentElement.dataset.themePref = pref;
})();
