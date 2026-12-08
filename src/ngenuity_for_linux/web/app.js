// The interface shell in the style of NGENUITY 3.x: sidebar (preset, devices,
// apps), home page, the keyboard page with the "notch" tab panel (Lights, Keys,
// Settings) and the live events.
import { h, fill, IconButton, toast, closePopover, closeDialogs, confirmDialog } from "./ui.js";
import { t, setLanguage, getLanguage, LANGUAGES } from "./i18n.js";
import { icon, loadIconPack, brandLogo } from "./icons.js";
import {
  ui,
  api,
  guarded,
  on,
  refresh,
  preset,
  presets,
  device,
  presetDot,
  replacePreset,
  uid,
  hasPendingSave,
  EventStream,
  signInFromAddress,
} from "./store.js";
import * as lights from "./lights.js";
import * as keys from "./keys.js";
import * as devset from "./devset.js";
import * as pages from "./pages.js";

const TABS = [
  { id: "lights", labelKey: "tabs.lights", icon: "lights", module: lights },
  { id: "keys", labelKey: "tabs.keys", icon: "keys", module: keys },
  { id: "settings", labelKey: "tabs.settings", icon: "deviceSettings", module: devset },
];
const tabLabel = (tab) => t(tab.labelKey);

const $ = (sel) => document.querySelector(sel);
const dom = {};
let route = { page: "home", tab: "lights" };
let view = null; // module that receives frames and key presses (a tab or the home page)
let focusTabAfterRender = null;

// ------------------------------------------------------------------- theme

const darkQuery = matchMedia("(prefers-color-scheme: dark)");

function applyTheme(pref) {
  const dark = pref === "auto" ? darkQuery.matches : pref !== "light";
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  document.documentElement.dataset.themePref = pref;
  localStorage.setItem("hx-theme", pref);
  applyWallpaper();
  renderWatermark();
}
darkQuery.addEventListener("change", () => {
  if (document.documentElement.dataset.themePref === "auto") applyTheme("auto");
});

// HyperX fonts (RBNo3.1) and Inter, imported from the user's installer. Without them, the system font.
async function registerFonts(assets) {
  const fonts = [];
  if (assets?.ng3?.fonts) {
    for (const [file, weight] of [
      ["Book", 400],
      ["Medium", 500],
      ["Bold", 700],
      ["Extrabold", 800],
      ["Black", 900],
    ]) {
      fonts.push(new FontFace("RBNo3.1", `url("/assets/ng3/Fonts/RBNo3.1-${file}.otf")`, { weight: String(weight) }));
    }
  } else if (assets?.font) {
    for (const [file, weight] of [
      ["Book", 400],
      ["Medium", 500],
      ["Bold", 700],
      ["Black", 900],
    ]) {
      fonts.push(new FontFace("RBNo3.1", `url("/assets/Fonts/RBNo3.1-${file}.ttf")`, { weight: String(weight) }));
    }
  }
  if (assets?.ng3?.inter) {
    for (const [file, weight] of [
      ["Light", 300],
      ["Regular", 400],
      ["Medium", 500],
      ["SemiBold", 600],
      ["Bold", 700],
    ]) {
      fonts.push(new FontFace("HX Inter", `url("/assets/ng3/Inter/Inter-${file}.ttf")`, { weight: String(weight) }));
    }
  }
  await Promise.all(
    fonts.map(async (font) => {
      try {
        document.fonts.add(await font.load());
      } catch {
        /* missing font: keep the system one */
      }
    }),
  );
}

function applyWallpaper() {
  const box = $("#wallpaper");
  if (!box || !ui.state) return;
  const wall = pages.currentWallpaper(ui.presetId);
  const img = box.querySelector(".wallpaper-img");
  const url = wall?.custom || (wall?.name ? `/assets/ng3/Wallpapers/${wall.name}.png` : null);
  img.style.setProperty("--wall", url ? `url("${url}")` : "none");
  box.classList.toggle("blur", Boolean(url) && wall.blur !== false);
  box.classList.toggle("dim", Boolean(url) && Boolean(wall.dim));
}

function renderWatermark() {
  const mark = $("#watermark");
  if (mark) mark.innerHTML = brandLogo(document.documentElement.dataset.theme);
}

// ------------------------------------------------------------------ routes

function parseRoute() {
  const [page, tab] = location.hash.replace(/^#\/?/, "").split("/");
  if (page === "device") return { page, tab: TABS.some((item) => item.id === tab) ? tab : "lights" };
  if (page === "capture") return { page };
  return { page: "home" };
}

function go(path) {
  const target = `#/${path}`;
  if (location.hash === target) render();
  else location.hash = target;
}

// ----------------------------------------------------------------- sidebar

function sbItem({ label, ico, onClick, current = false, extra = null, cls = "", attrs = {} }) {
  return h(
    "button",
    {
      type: "button",
      class: `sb-item ${cls}`,
      "aria-current": current ? "page" : null,
      onclick: onClick,
      ...attrs,
    },
    ico ? h("span", { html: icon(ico) }) : null,
    h("span", { class: "sb-label", text: label }),
    extra,
  );
}

function renderSidebar() {
  const d = device();
  const p = preset();
  const onDevice = route.page === "device";
  const expanded = ui.deviceOpen !== false;
  const status = d.connected ? "on" : d.demo ? "demo" : "";
  const statusText = t(d.connected ? "device.connected" : d.demo ? "device.demo" : "device.disconnected");
  fill(
    dom.sidebar,
    h("div", { class: "sb-logo", "aria-hidden": "true", text: "NGENUITY" }),
    IconButton("close", t("sidebar.closeMenu"), closeSidebar, "ghost sb-close"),
    h(
      "div",
      { class: "sb-scroll" },
      h(
        "section",
        { class: "sb-section", "aria-labelledby": "sb-preset" },
        h("h2", { class: "sb-title", id: "sb-preset", text: t("sidebar.preset") }),
        h(
          "button",
          {
            type: "button",
            class: "sb-item",
            title: t("sidebar.presetHint"),
            onclick: () => {
              closeSidebar();
              pages.openPresets({ onWallpaper: applyWallpaper, onImport: () => $("#file-import").click() });
            },
          },
          h("span", { class: "sb-dot", style: `--dot:${presetDot(p)}` }),
          h("span", { class: "sb-label", text: p.name }),
        ),
      ),
      h(
        "section",
        { class: "sb-section", "aria-labelledby": "sb-devices" },
        h("h2", { class: "sb-title", id: "sb-devices", text: t("sidebar.devices") }),
        h(
          "ul",
          { class: "sb-list", role: "list" },
          h(
            "li",
            {},
            sbItem({
              label: "Alloy Origins",
              ico: "keyboard",
              current: onDevice && !expanded,
              extra: [
                h("span", { class: `sb-status ${status}`, title: statusText, "aria-label": statusText }),
                h("span", { class: "chev", html: icon("chevronDown") }),
              ],
              attrs: { "aria-expanded": String(expanded), title: t("sidebar.deviceStatus", { status: statusText }) },
              onClick: () => {
                ui.deviceOpen = !expanded;
                renderSidebar();
              },
            }),
          ),
          expanded
            ? TABS.map((tab) =>
                h(
                  "li",
                  { class: "sb-sub" },
                  sbItem({
                    label: tabLabel(tab),
                    ico: tab.icon,
                    current: onDevice && route.tab === tab.id,
                    onClick: () => {
                      closeSidebar();
                      go(`device/${tab.id}`);
                    },
                  }),
                ),
              )
            : null,
        ),
      ),
      h(
        "section",
        { class: "sb-section", "aria-labelledby": "sb-apps" },
        h("h2", { class: "sb-title", id: "sb-apps", text: t("sidebar.apps") }),
        h(
          "ul",
          { class: "sb-list", role: "list" },
          h(
            "li",
            {},
            sbItem({
              label: t("capture.title"),
              ico: "capture",
              current: route.page === "capture",
              onClick: () => {
                closeSidebar();
                go("capture");
              },
            }),
          ),
        ),
      ),
    ),
    h(
      "div",
      { class: "sb-bottom" },
      sbItem({
        label: t("sidebar.home"),
        ico: "home",
        current: route.page === "home",
        onClick: () => {
          closeSidebar();
          go("home");
        },
      }),
      sbItem({
        label: t("settings.title"),
        ico: "settings",
        onClick: () => {
          closeSidebar();
          pages.openSettings(applyTheme);
        },
      }),
    ),
  );
}

function openSidebar() {
  dom.sidebar.classList.add("open");
  // The scrim goes inside .shell, the stacking context of the sidebar, so it stays under the drawer.
  if (!$(".sb-scrim")) $(".shell").append(h("div", { class: "sb-scrim", onclick: closeSidebar }));
  dom.sidebar.querySelector(".sb-item")?.focus();
}
function closeSidebar() {
  dom.sidebar.classList.remove("open");
  $(".sb-scrim")?.remove();
}
document.addEventListener("hx-open-menu", openSidebar);
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && dom.sidebar?.classList.contains("open")) closeSidebar();
});

// ----------------------------------------------------------- keyboard page

const NOTCH_H = 40;

// A single outline of the panel with the tabs' notch (continuous translucent background).
function dockPath(w, hgt, notchW) {
  const r = 6,
    n = NOTCH_H,
    a = 0.5;
  const left = w / 2 - notchW / 2,
    right = w / 2 + notchW / 2;
  return [
    `M ${a} ${n + r}`,
    `Q ${a} ${n} ${a + r} ${n}`,
    `L ${left} ${n}`,
    `C ${left + 8} ${n} ${left + 10} ${n - 2.5} ${left + 13} ${n - 7}`,
    `L ${left + 31} 6`,
    `Q ${left + 34} ${a} ${left + 41} ${a}`,
    `L ${right - 41} ${a}`,
    `Q ${right - 34} ${a} ${right - 31} 6`,
    `L ${right - 13} ${n - 7}`,
    `C ${right - 10} ${n - 2.5} ${right - 8} ${n} ${right} ${n}`,
    `L ${w - a - r} ${n}`,
    `Q ${w - a} ${n} ${w - a} ${n + r}`,
    `L ${w - a} ${hgt - a - r}`,
    `Q ${w - a} ${hgt - a} ${w - a - r} ${hgt - a}`,
    `L ${a + r} ${hgt - a}`,
    `Q ${a} ${hgt - a} ${a} ${hgt - a - r}`,
    "Z",
  ].join(" ");
}

function buildDock() {
  const surface = h("div", { class: "dock-surface", "aria-hidden": "true" });
  const outline = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  outline.setAttribute("class", "dock-outline");
  outline.setAttribute("aria-hidden", "true");
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  outline.append(path);
  const tabs = h("div", { class: "notch", role: "tablist", "aria-label": t("tabs.label") });
  const panel = h("section", { class: "panel", role: "tabpanel", id: "device-panel" });
  const dock = h("div", { class: "dock" }, surface, outline, tabs, panel);
  const notchW = TABS.length * 44 + 2 * 38;
  dock.style.setProperty("--notch-w", `${notchW}px`);
  new ResizeObserver(() => {
    const w = dock.offsetWidth,
      hgt = dock.offsetHeight;
    if (!w || !hgt) return;
    const d = dockPath(w, hgt, notchW);
    path.setAttribute("d", d);
    outline.setAttribute("viewBox", `0 0 ${w} ${hgt}`);
    surface.style.clipPath = `path("${d}")`;
  }).observe(dock);
  return { dock, tabs, panel };
}

function renderTabs() {
  fill(
    dom.tabs,
    TABS.map((tab, i) => {
      const selected = route.tab === tab.id;
      return h("button", {
        type: "button",
        class: "tab",
        role: "tab",
        id: `tab-${tab.id}`,
        "aria-selected": String(selected),
        "aria-controls": "device-panel",
        tabindex: selected ? "0" : "-1",
        title: tabLabel(tab),
        "aria-label": tabLabel(tab),
        html: icon(tab.icon),
        onclick: () => go(`device/${tab.id}`),
        onkeydown: (e) => {
          const delta = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
          if (!delta) return;
          e.preventDefault();
          const next = TABS[(i + delta + TABS.length) % TABS.length];
          focusTabAfterRender = next.id;
          go(`device/${next.id}`);
        },
      });
    }),
  );
  dom.panel.setAttribute("aria-labelledby", `tab-${route.tab}`);
  // Arrow keys move the focus to the new tab once the page has been redrawn (ARIA tabs pattern).
  if (focusTabAfterRender) {
    $(`#tab-${focusTabAfterRender}`)?.focus();
    focusTabAfterRender = null;
  }
}

function renderHead() {
  const tab = TABS.find((tab) => tab.id === route.tab).module;
  fill(dom.pill, tab.pill() || []);
  dom.hint.textContent = tab.hint();
}

function renderStage() {
  const tab = TABS.find((tab) => tab.id === route.tab).module;
  fill(dom.stage, tab.stage());
}

// Redraws the panel without losing the focus and scroll position of keyboard users.
function renderPanel(animate = false) {
  const tab = TABS.find((tab) => tab.id === route.tab).module;
  const active = document.activeElement;
  const focusKey = dom.panel.contains(active)
    ? `${active.tagName}|${active.getAttribute("aria-label") || active.textContent.trim().slice(0, 40)}`
    : null;
  const scrolls = [...dom.panel.querySelectorAll(".box, .panel-body")].map((el) => el.scrollTop);
  const { title, body, foot } = tab.panel();
  fill(
    dom.panel,
    h("header", { class: "panel-head" }, title, h("span", { class: "spacer" })),
    body,
    foot ? h("footer", { class: "panel-foot" }, foot) : null,
  );
  dom.panel.classList.toggle("panel-anim", animate);
  [...dom.panel.querySelectorAll(".box, .panel-body")].forEach((el, i) => {
    if (scrolls[i]) el.scrollTop = scrolls[i];
  });
  if (focusKey) {
    const match = [...dom.panel.querySelectorAll("button, input, [tabindex]")].find(
      (el) => `${el.tagName}|${el.getAttribute("aria-label") || el.textContent.trim().slice(0, 40)}` === focusKey,
    );
    match?.focus({ preventScroll: true });
  }
}

// On narrow screens the keyboard scrolls sideways; a scrolling region must then be reachable with
// the keyboard (WCAG 2.1.1), so it becomes a focusable, named region only while it scrolls.
function focusableWhenScrollable(element, label) {
  new ResizeObserver(() => {
    const scrolls = element.scrollWidth > element.clientWidth + 1;
    element.toggleAttribute("tabindex", scrolls);
    if (scrolls) {
      element.tabIndex = 0;
      element.setAttribute("role", "region");
      element.setAttribute("aria-label", label());
    } else {
      element.removeAttribute("role");
      element.removeAttribute("aria-label");
    }
  }).observe(element);
}

function renderDevicePage() {
  const tab = TABS.find((tab) => tab.id === route.tab);
  view = tab.module;
  dom.pill = h("div", { class: "head-pill" });
  dom.stage = h("div", { class: "kb-stage" });
  focusableWhenScrollable(dom.stage, () => t("keyboard.label"));
  dom.hint = h("p", { class: "kb-hint", "aria-live": "polite" });
  const built = buildDock();
  Object.assign(dom, built);
  fill(
    dom.main,
    h(
      "div",
      { class: "page device-page" },
      h(
        "header",
        { class: "page-head" },
        pages.menuButton(),
        h("h1", { class: "page-title", text: "Alloy Origins" }),
        dom.pill,
      ),
      dom.stage,
      dom.hint,
      built.dock,
    ),
  );
  renderTabs();
  renderHead();
  renderStage();
  renderPanel(true);
}

// ------------------------------------------------------------------ render

function render() {
  closePopover();
  route = parseRoute();
  renderSidebar();
  applyWallpaper();
  if (route.page === "device") {
    renderDevicePage();
  } else if (route.page === "capture") {
    view = null;
    fill(dom.main, pages.capturePage());
  } else {
    view = pages;
    fill(
      dom.main,
      h("div", { class: "page" }, h("header", { class: "page-head" }, pages.menuButton()), pages.homePage(go)),
    );
  }
  const page =
    route.page === "device"
      ? tabLabel(TABS.find((tab) => tab.id === route.tab))
      : t(route.page === "capture" ? "capture.title" : "sidebar.home");
  document.title = t("app.pageTitle", { page });
}

// Batches the redraw requests made in the same instant.
const pending = new Set();
let scheduled = false;
on("refresh", (part) => {
  pending.add(part);
  if (scheduled) return;
  scheduled = true;
  queueMicrotask(() => {
    scheduled = false;
    const parts = new Set(pending);
    pending.clear();
    if (parts.has("all")) {
      render();
      return;
    }
    if (parts.has("sidebar")) {
      renderSidebar();
      applyWallpaper();
    }
    if (route.page === "device") {
      if (parts.has("device")) {
        renderHead();
        renderStage();
        renderPanel(true);
        renderSidebar();
        applyWallpaper();
        return;
      }
      if (parts.has("keyboard")) renderStage();
      if (parts.has("head")) renderHead();
      if (parts.has("panel")) renderPanel();
    } else if (parts.has("panel") || parts.has("device")) {
      render();
    }
  });
});

// ------------------------------------------------------------------ events

let eventStream = null;

function connectEvents() {
  const source = new EventStream("/api/events");
  eventStream = source;
  source.addEventListener("frame", (e) => {
    ui.frame = JSON.parse(e.data);
    view?.paint?.(ui.frame);
  });
  source.addEventListener("device", () => refreshFromServer());
  source.addEventListener("settings", async (e) => {
    const before = ui.state.settings;
    ui.state.settings = JSON.parse(e.data);
    const s = ui.state.settings;
    if (s.mode === "pc" && s.pc_preset && s.pc_preset !== before.pc_preset && !ui.lights.edit)
      ui.presetId = s.pc_preset;
    if (s.locale !== getLanguage()) {
      // New language: load its texts, then the server's texts (key names...) and redraw everything.
      // If its texts cannot be loaded now, the interface keeps the current language.
      if ((await guarded(() => setLanguage(s.locale).then(() => true))) !== true) return;
      translateDocument();
      await refreshFromServer();
      document.dispatchEvent(new Event("ngl-language-changed"));
      return;
    }
    refresh("sidebar");
    if (route.page === "device") {
      refresh("head");
      if (route.tab !== "keys") refresh("panel");
    }
  });
  source.addEventListener("presets", (e) => {
    if (hasPendingSave()) return; // do not overwrite what is being edited
    ui.state.presets = JSON.parse(e.data);
    if (!ui.state.presets.some((p) => p.id === ui.presetId))
      ui.presetId = ui.state.settings.pc_preset || ui.state.presets[0].id;
    lights.onPresetsChanged();
    document.dispatchEvent(new Event("ngl-presets-changed"));
    refresh("sidebar");
    if (route.page === "device" && !ui.lights.edit) refresh("panel");
  });
  source.addEventListener("captures", (e) => {
    ui.state.captures = JSON.parse(e.data);
    if (route.page === "capture" || ui.lights.view === "editor") refresh("panel");
  });
  source.addEventListener("job", (e) => onJob(JSON.parse(e.data)));
  source.addEventListener("assets", (e) => {
    ui.state.assets_job = JSON.parse(e.data);
    document.dispatchEvent(new Event("ngl-assets-changed"));
    if (ui.state.assets_job.state === "done") {
      toast(t("settings.assetsDone"), "success");
      // Fonts, icons and wallpapers are loaded when the page starts.
      setTimeout(() => location.reload(), 1500);
    }
  });
  source.addEventListener("toast", (e) => toast(JSON.parse(e.data), "success"));
  source.addEventListener("keyboard", (e) => onKeyboardNote(JSON.parse(e.data)));
  source.onerror = () => {
    dom.sidebar?.classList.add("offline");
  };
  source.onopen = () => {
    dom.sidebar?.classList.remove("offline");
  };
}

async function refreshFromServer() {
  const fresh = await guarded(() => api("GET", "/api/state"));
  if (!Array.isArray(fresh?.presets)) return;
  ui.state = fresh;
  if (!ui.state.presets.some((p) => p.id === ui.presetId))
    ui.presetId = ui.state.settings.pc_preset || ui.state.presets[0].id;
  refresh("all");
}

function onJob(job) {
  ui.state.job = job;
  if (job.state === "done") toast(t("toasts.profileSaved", { slot: job.slot + 1 }), "success");
  if (job.state === "error") toast(t("toasts.profileSaveFailed", { reason: job.error }), "error");
  if (route.page !== "device" || route.tab !== "settings") return;
  const bar = document.querySelector(".slot .progress > i");
  if (job.state === "running" && bar) {
    bar.style.setProperty("--p", `${job.progress * 100}%`);
    bar.parentElement.setAttribute("aria-valuenow", Math.round(job.progress * 100));
    bar.parentElement.nextElementSibling.textContent = devset.jobText(job);
  } else {
    refresh("panel");
  }
}

function onKeyboardNote(note) {
  if (note.type === "key" && note.pressed) {
    view?.press?.(note.key);
  } else if (note.type === "game_mode") {
    toast(t(note.enabled ? "toasts.gameModeOnByKeyboard" : "toasts.gameModeOffByKeyboard"));
  } else if (note.type === "brightness") {
    ui.state.settings.brightness = note.percent;
    if (route.page === "device" && route.tab === "lights") refresh("panel");
    lights.setBrightnessPreview(note.percent / 100);
  }
}

// ------------------------------------------------------------------ import

async function importPreset(e) {
  const file = e.target.files[0];
  e.target.value = "";
  if (!file) return;
  const data = await guarded(async () => JSON.parse(await file.text()));
  if (!data || typeof data !== "object") return;
  data.id = uid();
  (data.effects || []).forEach((fx) => {
    fx.id = uid();
  });
  // A preset shared by someone else can make keys open programs, files or websites (launcher):
  // show them and keep them only if the user trusts the file. Closing the dialog removes them.
  const launchers = Object.entries(data.assignments || {}).filter(([, a]) => a?.type === "open");
  if (launchers.length) {
    const list = launchers.map(([, a]) => `• ${String(a.target ?? "")}`).join("\n");
    const keep = await confirmDialog(t("presets.importLaunchersTitle"), t("presets.importLaunchersText", { list }), {
      confirm: t("presets.importLaunchersKeep"),
      cancel: t("presets.importLaunchersRemove"),
      danger: true,
      icon: "confirm",
    });
    if (!keep) for (const [code] of launchers) delete data.assignments[code];
  }
  const saved = await guarded(() => api("POST", "/api/presets", data));
  if (saved) {
    replacePreset(saved);
    ui.presetId = saved.id;
    refresh("all");
    toast(t("presets.imported"), "success");
  }
}

// -------------------------------------------------------------------- boot

// Texts of index.html that exist before the interface is drawn.
function translateDocument() {
  $("#skip-link").textContent = t("app.skipToContent");
  $("#sidebar").setAttribute("aria-label", t("sidebar.label"));
}

// A full-page message instead of the interface (not signed in, program closed...).
function showMessage(titleKey, textKey, { retry = false } = {}) {
  fill(dom.sidebar);
  fill(
    dom.main,
    h(
      "div",
      { class: "home" },
      h(
        "div",
        { class: "no-device" },
        h("h2", { text: t(titleKey) }),
        h("p", { class: "box-text", text: t(textKey) }),
        retry
          ? h("button", {
              type: "button",
              class: "btn primary",
              text: t("common.tryAgain"),
              onclick: () => location.reload(),
            })
          : null,
      ),
    ),
  );
  document.body.classList.add("ready");
}

// Language for pages shown before the server tells which one to use: the browser's.
const browserLanguage = () =>
  navigator.languages
    .map((tag) => LANGUAGES.find((lang) => lang === tag) ?? LANGUAGES.find((lang) => tag.startsWith(lang.slice(0, 2))))
    .find(Boolean) ?? "en";

// Without the session cookie the program shows how to open a signed-in window. The message is
// drawn again once the texts of the browser's language are loaded (the 401 can come first).
let signedOut = false;
const showSignIn = () => showMessage("signIn.title", "signIn.text", { retry: true });
on("unauthorized", () => {
  if (signedOut) return;
  signedOut = true;
  closeDialogs();
  showSignIn();
});

// The home page's invitation opens Settings at the section that downloads the original look.
document.addEventListener("ngl-open-settings", (e) => pages.openSettings(applyTheme, e.detail));

// The program was closed from Settings.
document.addEventListener("ngl-closed", () => {
  signedOut = true;
  eventStream?.close();
  closeDialogs();
  showMessage("quit.closedTitle", "quit.closedText");
});

async function boot() {
  dom.sidebar = $("#sidebar");
  dom.main = $("#main");
  await signInFromAddress();
  let state;
  try {
    state = await api("GET", "/api/state");
  } catch (error) {
    await setLanguage(browserLanguage()).catch(() => {});
    translateDocument();
    if (signedOut) return showSignIn();
    throw error;
  }
  ui.state = state;
  await setLanguage(ui.state.settings.locale);
  translateDocument();
  const s = ui.state.settings;
  ui.presetId = s.mode === "pc" && presets().some((p) => p.id === s.pc_preset) ? s.pc_preset : ui.state.presets[0].id;
  applyTheme(localStorage.getItem("hx-theme") || "dark");
  await Promise.all([registerFonts(ui.state.assets), loadIconPack(ui.state.assets)]);
  renderWatermark();
  $("#file-import").addEventListener("change", importPreset);
  addEventListener("hashchange", () => {
    closeDialogs();
    render();
  });
  render();
  document.body.classList.add("ready");
  connectEvents();
}

boot().catch((error) => {
  toast(error.message, "error");
  showMessage("errors.noConnectionTitle", "errors.noConnection", { retry: true });
});
