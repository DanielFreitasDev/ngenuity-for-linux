// Home page, Video capture and the Settings and Presets windows.
import {
  h,
  fill,
  Button,
  IconButton,
  Select,
  Switch,
  TextInput,
  Stepper,
  Field,
  ListRow,
  windowDialog,
  confirmDialog,
  toast,
} from "./ui.js";
import { icon } from "./icons.js";
import { t, LANGUAGES, LANGUAGE_NAMES, formatNumber } from "./i18n.js";
import {
  ui,
  api,
  guarded,
  presets,
  preset,
  settings,
  device,
  presetDot,
  refresh,
  savePreset,
  replacePreset,
  wallpaperOf,
  setWallpaper,
  prefs,
  setPref,
} from "./store.js";
import { PhotoKeyboard, SchematicKeyboard } from "./keyboard.js";
import { recordCapture } from "./media.js";
import { presetMenu, exportPreset } from "./lights.js";

const REPOSITORY_URL = "https://github.com/DanielFreitasDev/ngenuity-for-linux";

let homeKeyboard = null;

export const paint = (frame) => homeKeyboard?.paint(frame);
export const press = (code) => homeKeyboard?.press(code);

// --------------------------------------------------------------- home page

function statusChip() {
  const d = device();
  const [cls, key] = d.connected
    ? ["on", "device.connected"]
    : d.demo
      ? ["demo", "device.demo"]
      : ["", "device.disconnected"];
  return h("span", { class: "status-chip" }, h("span", { class: `sb-status ${cls}` }), t(key));
}

export function homePage(go) {
  const d = device();
  const keys = ui.state.keys;
  const photo = ui.state.assets?.keyboard;
  homeKeyboard = photo
    ? PhotoKeyboard({ keys, photo, label: t("home.keyboardPreview") })
    : SchematicKeyboard({ keys, glow: true, interactive: false, label: t("home.keyboardPreview") });
  homeKeyboard.setBrightness(settings().brightness / 100);
  homeKeyboard.paint(ui.frame);
  const layout = { 104: "ANSI", 105: "ISO", 106: "ABNT2", 108: "JIS" }[d.layout] ?? "";
  const quick = [
    ["lights", "tabs.lights", "lights"],
    ["keys", "tabs.keys", "keys"],
    ["deviceSettings", "tabs.settings", "settings"],
  ];
  const card = h(
    "section",
    { class: "device-card", "aria-label": "Alloy Origins" },
    h(
      "div",
      { class: "card-top" },
      statusChip(),
      d.connected && d.info?.firmware ? h("span", { text: t("device.firmware", { version: d.info.firmware }) }) : null,
    ),
    // The keyboard picture is not inside the button (a button must not contain other content to
    // be read); a transparent button covers it instead.
    h(
      "div",
      { class: "card-kb" },
      homeKeyboard,
      h("button", {
        type: "button",
        class: "card-kb-open",
        "aria-label": t("home.openLights"),
        onclick: () => go("device/lights"),
      }),
    ),
    h(
      "div",
      { class: "card-info" },
      h("h1", { class: "card-name", text: "Alloy Origins" }),
      h("p", { class: "card-kind", text: layout ? t("home.kindWithLayout", { layout }) : t("home.kind") }),
      !d.connected && !d.demo ? h("p", { class: "box-hint", text: t("home.connectHint") }) : null,
      h(
        "div",
        { class: "card-actions" },
        quick.map(([ico, labelKey, path]) => IconButton(ico, t(labelKey), () => go(`device/${path}`))),
      ),
    ),
  );
  return h("div", { class: "home" }, card, lookInvite());
}

// ------------------------------------------------------ the original look

const originalLookInstalled = () => {
  const assets = ui.state.assets || {};
  return Boolean(assets.keyboard) && Boolean(assets.ng3?.fonts || assets.ng3?.icons);
};
const downloadMegabytes = () => formatNumber(Math.round((ui.state.assets_job?.total ?? 941_111_336) / 1e6));

// A first-run invitation on the home page, until the look is installed or the user says "not now".
function lookInvite() {
  if (originalLookInstalled() || prefs().lookInviteDismissed) return null;
  return h(
    "section",
    { class: "invite-card", "aria-labelledby": "invite-title" },
    h("span", { class: "invite-icon", html: icon("import") }),
    h(
      "div",
      { class: "invite-body" },
      h("h2", { class: "invite-title", id: "invite-title", text: t("home.inviteTitle") }),
      h("p", { class: "box-text", text: t("home.inviteText") }),
      h(
        "div",
        { class: "form-row" },
        Button(t("home.inviteButton"), {
          icon: "import",
          kind: "primary",
          onClick: () => document.dispatchEvent(new CustomEvent("ngl-open-settings", { detail: "assets" })),
        }),
        Button(t("home.inviteLater"), {
          onClick: () => {
            setPref("lookInviteDismissed", true);
            refresh("all");
          },
        }),
      ),
    ),
  );
}

// Settings › Visual assets: download the official installers and import the original look.
// The block redraws itself on each progress event (four a second), so the rest of the window, the
// keyboard focus and an open list stay where they are.
function lookDownload() {
  const holder = h("div", { tabindex: "-1" });
  const update = () => {
    if (!holder.isConnected) return document.removeEventListener("ngl-assets-changed", update);
    const hadFocus = holder.contains(document.activeElement);
    fill(holder, lookDownloadContent());
    if (hadFocus) (holder.querySelector("button") || holder).focus();
  };
  document.addEventListener("ngl-assets-changed", update);
  fill(holder, lookDownloadContent());
  return holder;
}

function lookDownloadContent() {
  const job = ui.state.assets_job;
  if (originalLookInstalled() && job?.state !== "running") return null;
  const running = job?.state === "running";
  const percent = running && job.total ? Math.floor((job.done / job.total) * 100) : 0;
  return h(
    "div",
    { class: "look-download" },
    h("p", { class: "box-text", text: t("settings.assetsDownloadText") }),
    running
      ? [
          h(
            "div",
            {
              class: "progress",
              role: "progressbar",
              "aria-label": t("settings.assetsDownload"),
              "aria-valuemin": "0",
              "aria-valuemax": "100",
              "aria-valuenow": String(percent),
            },
            h("i", { style: `--p:${percent}%` }),
          ),
          h("p", {
            class: "box-hint",
            role: "status",
            text: job.done >= job.total ? t("settings.assetsImporting") : t("settings.assetsDownloading", { percent }),
          }),
        ]
      : Button(t("settings.assetsDownloadButton", { size: downloadMegabytes() }), {
          icon: "import",
          kind: "primary",
          onClick: () => guarded(() => api("POST", "/api/assets/download", {})),
        }),
    job?.state === "error" ? h("p", { class: "box-hint look-error", role: "alert", text: job.error }) : null,
  );
}

// ----------------------------------------------------------- video capture

// What the user typed stays while the page is redrawn; the default name is
// chosen when the page is drawn, in the current language.
const captureForm = { name: null, seconds: 10 };

export function capturePage() {
  const status = h("p", { class: "box-hint", role: "status" });
  const list = ui.state.captures.length
    ? h(
        "ul",
        { class: "item-list" },
        ui.state.captures.map((c) =>
          h(
            "li",
            { class: "item", style: "cursor:default" },
            h("span", { html: icon("capture") }),
            h(
              "span",
              { class: "item-label" },
              c.name,
              h("span", {
                class: "item-sub",
                text: ` · ${t("capture.length", { count: c.frames, seconds: Number((c.frames / 20).toFixed(1)) })}`,
              }),
            ),
            IconButton(
              "delete",
              t("capture.delete", { name: c.name }),
              async () => {
                const confirmed = await confirmDialog(
                  t("capture.deleteTitle"),
                  t("capture.deleteConfirm", { name: c.name }),
                  { confirm: t("common.delete"), danger: true },
                );
                if (!confirmed) return;
                await guarded(() => api("DELETE", `/api/captures/${c.id}`));
              },
              "ghost danger",
            ),
          ),
        ),
      )
    : h("div", { class: "empty", html: icon("capture") }, h("span", { text: t("capture.empty") }));
  const recordBox = h(
    "div",
    { class: "box" },
    h("div", { class: "box-title", text: t("capture.recordTitle") }),
    h("p", { class: "box-text", text: t("capture.recordText") }),
    Field(
      t("capture.name"),
      TextInput({
        value: captureForm.name ?? t("capture.defaultName"),
        label: t("capture.nameLabel"),
        maxlength: 80,
        onInput: (v) => {
          captureForm.name = v;
        },
      }),
    ),
    Field(
      t("capture.duration"),
      Stepper({
        value: captureForm.seconds,
        min: 1,
        max: 100,
        label: t("capture.durationLabel"),
        suffix: "s",
        onChange: (v) => {
          captureForm.seconds = v;
        },
      }),
    ),
    h(
      "div",
      { class: "form-row" },
      ui.capture
        ? Button(t("capture.stop"), { icon: "stop", kind: "danger", onClick: () => ui.capture?.stop() })
        : Button(t("capture.record"), {
            icon: "record",
            kind: "primary",
            onClick: () =>
              recordCapture({
                name: captureForm.name ?? t("capture.defaultName"),
                seconds: captureForm.seconds,
                onProgress: (n) => {
                  status.textContent = t("capture.recording", { count: n });
                },
              }),
          }),
    ),
    status,
  );
  return h(
    "div",
    { class: "page" },
    h("header", { class: "page-head" }, menuButton(), h("h1", { class: "page-title", text: t("capture.title") })),
    h(
      "div",
      { class: "app-page" },
      h(
        "section",
        { class: "panel" },
        h(
          "div",
          { class: "panel-body capture-grid" },
          recordBox,
          h("div", { class: "box" }, h("div", { class: "box-title", text: t("capture.saved") }), list),
        ),
      ),
    ),
  );
}

export function menuButton() {
  return IconButton(
    "menu",
    t("sidebar.openMenu"),
    () => document.dispatchEvent(new CustomEvent("hx-open-menu")),
    "ghost menu-btn",
  );
}

// ---------------------------------------------------------------- Settings

function settingRow(name, description, control) {
  return h(
    "div",
    { class: "set-row" },
    h(
      "div",
      {},
      h("div", { class: "set-name", text: name }),
      description ? h("div", { class: "set-desc", text: description }) : null,
    ),
    control,
  );
}

async function quitProgram() {
  const confirmed = await confirmDialog(t("quit.confirmTitle"), t("quit.confirmText"), {
    confirm: t("quit.button"),
    danger: true,
  });
  if (!confirmed) return;
  const ok = await guarded(() => api("POST", "/api/quit", {}));
  if (ok) document.dispatchEvent(new Event("ngl-closed"));
}

export function openSettings(applyTheme, section = null) {
  const win = windowDialog({
    label: () => t("settings.title"),
    build: ({ render }) => {
      const pref = document.documentElement.dataset.themePref || "dark";
      const assets = ui.state.assets || {};
      const app = ui.state.app || {};
      const sections = { interface: null, assets: null, about: null };
      const scrollTo = (id) => sections[id]?.scrollIntoView({ behavior: "smooth", block: "start" });
      const nav = h(
        "nav",
        { class: "window-nav", "aria-label": t("settings.sections") },
        h("span", { class: "sb-title", text: t("settings.title") }),
        [
          ["interface", "settings.interface"],
          ["assets", "settings.assets"],
          ["about", "settings.about"],
        ].map(([id, labelKey], i) =>
          h(
            "button",
            {
              type: "button",
              class: `item${i === 0 ? " selected" : ""}`,
              onclick: (e) => {
                e.currentTarget.parentElement
                  .querySelectorAll(".item")
                  .forEach((b) => b.classList.toggle("selected", b === e.currentTarget));
                scrollTo(id);
              },
            },
            h("span", { class: "item-label", text: t(labelKey) }),
          ),
        ),
      );
      const ok = (yes) =>
        h(
          "span",
          { class: "status-chip" },
          h("span", { class: `sb-status ${yes ? "on" : ""}` }),
          t(yes ? "settings.imported" : "settings.notImported"),
        );
      const s = settings();
      sections.interface = h(
        "section",
        { class: "set-section" },
        h("span", { class: "sb-title", text: t("settings.interface") }),
        settingRow(
          t("settings.theme"),
          t("settings.themeDescription"),
          Select({
            label: t("settings.theme"),
            value: pref,
            options: [
              { value: "light", label: t("settings.themeLight") },
              { value: "dark", label: t("settings.themeDark") },
              { value: "auto", label: t("settings.themeSystem") },
            ],
            onChange: (v) => {
              applyTheme(v);
              render();
            },
          }),
        ),
        settingRow(
          t("settings.language"),
          t("settings.languageDescription"),
          Select({
            label: t("settings.language"),
            value: s.language || "system",
            options: [
              {
                value: "system",
                label: t("settings.languageSystem", { language: LANGUAGE_NAMES[s.system_locale] ?? "English" }),
              },
              ...LANGUAGES.map((lang) => ({ value: lang, label: LANGUAGE_NAMES[lang] })),
            ],
            // The server saves the choice and announces the new language; app.js then redraws everything.
            onChange: (v) => guarded(() => api("POST", "/api/options", { language: v })),
          }),
        ),
      );
      sections.assets = h(
        "section",
        { class: "set-section", dataset: { section: "assets" } },
        h("span", { class: "sb-title", text: t("settings.assets") }),
        settingRow("NGENUITY 3.x", t("settings.assetsNg3"), ok(Boolean(assets.ng3?.fonts || assets.ng3?.icons))),
        settingRow("NGENUITY 2.39", t("settings.assetsLegacy"), ok(Boolean(assets.keyboard))),
        lookDownload(),
      );
      sections.about = h(
        "section",
        { class: "set-section" },
        h("span", { class: "sb-title", text: t("settings.about") }),
        h(
          "div",
          { class: "about-card" },
          h(
            "div",
            { class: "about-logo" },
            h("img", { src: "favicon.svg", alt: "", width: 40, height: 40 }),
            h("span", { text: "NGENUITY for Linux" }),
          ),
          h("p", { class: "box-text", text: t("settings.aboutVersion", { version: app.version ?? "" }) }),
          h("p", { class: "box-text", text: t("settings.aboutText") }),
          h("p", { class: "box-hint", text: t("settings.aboutDisclaimer") }),
          h(
            "p",
            { class: "box-hint" },
            h("a", { href: REPOSITORY_URL, target: "_blank", rel: "noopener noreferrer", text: t("settings.source") }),
            " · GPL-3.0-or-later",
          ),
        ),
        settingRow(
          t("quit.title"),
          t("quit.description"),
          Button(t("quit.button"), { icon: "close", kind: "danger", onClick: quitProgram }),
        ),
      );
      return [
        nav,
        h(
          "div",
          { class: "window-main" },
          h("h2", { class: "window-title", text: t("settings.title") }),
          h("p", { class: "window-sub", text: t("settings.subtitle") }),
          sections.interface,
          sections.assets,
          sections.about,
        ),
      ];
    },
  });
  if (section) requestAnimationFrame(() => win.box?.querySelector(`[data-section="${section}"]`)?.scrollIntoView());
}

// ----------------------------------------------------------------- Presets

const MAX_UPLOAD = 5 * 1024 * 1024;

export function defaultWallpaper() {
  const list = ui.state.assets?.ng3?.wallpapers || [];
  const theme = document.documentElement.dataset.theme;
  const wanted = theme === "light" ? "light-01" : "dark-09";
  return list.includes(wanted) ? { name: wanted, blur: true, dim: false } : null;
}

export const currentWallpaper = (presetId) => wallpaperOf(presetId) || defaultWallpaper();

async function shrinkImage(file) {
  const bitmap = await createImageBitmap(file);
  const scale = Math.min(1, 1920 / bitmap.width);
  const canvas = h("canvas", { width: Math.round(bitmap.width * scale), height: Math.round(bitmap.height * scale) });
  canvas.getContext("2d").drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  bitmap.close();
  return canvas.toDataURL("image/jpeg", 0.85);
}

export function openPresets({ onWallpaper, onImport }) {
  let selectedId = ui.presetId;
  const win = windowDialog({
    label: () => t("presets.title"),
    refreshOn: ["ngl-presets-changed"],
    build: ({ render }) => {
      if (!presets().some((p) => p.id === selectedId)) selectedId = presets()[0].id;
      const p = presets().find((x) => x.id === selectedId);
      const wall = currentWallpaper(p.id) || { name: null, blur: true, dim: false };
      const saveWall = (next) => {
        setWallpaper(p.id, next);
        onWallpaper();
        render();
      };

      const nav = h(
        "nav",
        { class: "window-nav", "aria-label": t("presets.title") },
        h("span", { class: "sb-title", text: t("presets.title") }),
        h(
          "button",
          {
            type: "button",
            class: "item add-row",
            onclick: async () => {
              const saved = await guarded(() =>
                api("POST", "/api/presets", {
                  name: t("presets.newName", { number: presets().length + 1 }),
                  effects: structuredClone(preset().effects),
                }),
              );
              if (!saved) return;
              replacePreset(saved);
              selectedId = saved.id;
              refresh("all");
              render();
            },
          },
          h("span", { html: icon("add") }),
          h("span", { class: "item-label", text: t("presets.new") }),
        ),
        presets().map((x) =>
          ListRow({
            label: x.name,
            selected: x.id === selectedId,
            leading: h("span", { class: "color-dot", style: `--dot:${presetDot(x)}` }),
            onSelect: () => {
              selectedId = x.id;
              render();
            },
            onMore: (anchor) => presetMenu(anchor, x),
            moreLabel: t("presets.options", { name: x.name }),
          }),
        ),
        h(
          "div",
          { class: "push", style: "display:grid;gap:8px;padding-top:12px" },
          Button(t("presets.export"), { icon: "export", kind: "primary block", onClick: () => exportPreset(p.id) }),
          Button(t("presets.import"), { icon: "import", kind: "block", onClick: onImport }),
        ),
      );

      const nameInput = TextInput({
        value: p.name,
        label: t("presets.nameLabel"),
        maxlength: 80,
        onChange: async (v) => {
          const name = v.trim();
          if (!name || name === p.name) return;
          const target = presets().find((x) => x.id === p.id);
          target.name = name;
          await savePreset(target);
          refresh("all");
          render();
        },
      });

      const wallList = ui.state.assets?.ng3?.wallpapers || [];
      const fileInput = h("input", { type: "file", accept: "image/png,image/jpeg", hidden: true });
      const takeFile = async (file) => {
        if (!file) return;
        if (!/^image\/(png|jpeg)$/.test(file.type)) {
          toast(t("wallpaper.wrongType"), "error");
          return;
        }
        if (file.size > MAX_UPLOAD) {
          toast(t("wallpaper.tooBig", { max: 5 }), "error");
          return;
        }
        const dataUrl = await guarded(() => shrinkImage(file));
        if (dataUrl) saveWall({ ...wall, name: null, custom: dataUrl });
      };
      fileInput.addEventListener("change", () => {
        takeFile(fileInput.files[0]);
        fileInput.value = "";
      });
      const dropzone = h(
        "button",
        { type: "button", class: "dropzone", onclick: () => fileInput.click() },
        h("span", { html: icon("upload") }),
        h("strong", { text: t("wallpaper.upload") }),
        h("span", { class: "box-hint", text: t("wallpaper.uploadHint", { max: 5 }) }),
      );
      dropzone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropzone.classList.add("over");
      });
      dropzone.addEventListener("dragleave", () => dropzone.classList.remove("over"));
      dropzone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropzone.classList.remove("over");
        takeFile(e.dataTransfer.files[0]);
      });

      const wallBox = h(
        "div",
        { class: "box" },
        h("div", { class: "box-title", text: t("wallpaper.title") }),
        wallList.length
          ? h(
              "div",
              { class: "wall-grid", role: "group", "aria-label": t("wallpaper.group") },
              wallList.map((name) =>
                h("button", {
                  type: "button",
                  class: "wall-thumb",
                  "aria-pressed": String(wall.name === name && !wall.custom),
                  "aria-label": t("wallpaper.item", { name }),
                  style: `--t:url("/assets/ng3/Thumbnails/${name}.png")`,
                  onclick: () => saveWall({ ...wall, name, custom: null }),
                }),
              ),
            )
          : h("p", { class: "box-hint", text: t("wallpaper.importHint") }),
        h("div", { class: "or-sep", text: t("wallpaper.or") }),
        dropzone,
        fileInput,
        h(
          "div",
          { class: "toggles-row" },
          Switch({
            label: t("wallpaper.blur"),
            checked: wall.blur !== false,
            onChange: (v) => saveWall({ ...wall, blur: v }),
          }),
          Switch({
            label: t("wallpaper.dim"),
            checked: Boolean(wall.dim),
            onChange: (v) => saveWall({ ...wall, dim: v }),
          }),
        ),
      );

      const links = p.game_links || [];
      const linkInput = TextInput({
        label: t("gameLink.programName"),
        placeholder: t("gameLink.placeholder"),
        enterkeyhint: "done",
        onEnter: (v) => addLink(v),
      });
      const addLink = async (value) => {
        const name = String(value || "").trim();
        if (!name) return;
        const target = presets().find((x) => x.id === p.id);
        target.game_links = [...(target.game_links || []), name];
        await savePreset(target);
        render();
      };
      const removeLink = async (index) => {
        const target = presets().find((x) => x.id === p.id);
        target.game_links = target.game_links.filter((_, i) => i !== index);
        await savePreset(target);
        render();
      };
      const linkBox = h(
        "div",
        { class: "box" },
        h(
          "div",
          { class: "box-title" },
          h("span", { text: "Game Link" }),
          Switch({
            compact: true,
            label: t("gameLink.toggle"),
            checked: Boolean(settings().game_link_enabled),
            onChange: (v) => guarded(() => api("POST", "/api/options", { game_link_enabled: v })),
          }),
        ),
        h("p", { class: "box-text", text: t("gameLink.text") }),
        links.length
          ? h(
              "div",
              { class: "item-list" },
              links.map((name, i) =>
                h(
                  "div",
                  { class: "item", style: "cursor:default" },
                  h("span", { html: icon("link") }),
                  h("span", { class: "item-label", text: name }),
                  IconButton("close", t("gameLink.remove", { name }), () => removeLink(i), "ghost danger"),
                ),
              ),
            )
          : h(
              "div",
              { class: "empty-card" },
              h("strong", { text: t("gameLink.empty") }),
              h("span", { class: "box-hint", text: t("gameLink.emptyHint") }),
            ),
        h(
          "div",
          { class: "form-row" },
          h("div", { class: "grow" }, linkInput),
          Button(t("common.add"), { icon: "add", kind: "primary", onClick: () => addLink(linkInput.value) }),
        ),
      );

      return [
        nav,
        h(
          "div",
          { class: "window-main" },
          h("h2", { class: "window-title", text: t("presets.title") }),
          h("p", { class: "window-sub", text: t("presets.subtitle") }),
          h(
            "div",
            { class: "box", style: "margin-bottom:10px" },
            h("div", { class: "name-row" }, h("span", { class: "sb-dot", style: `--dot:${presetDot(p)}` }), nameInput),
          ),
          h("div", { class: "profiles-grid" }, wallBox, linkBox),
        ),
      ];
    },
  });
  return win;
}
