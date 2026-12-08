// Lights tab, as in NGENUITY 3.x:
// - presets: grid of presets + brightness (vertical column) + on/off switch;
// - editor: EFFECTS (layers) | COLOR | parameters, with Cancel and Save;
// - effect library: pick a new effect, with a live preview.
// Changes are saved right away (the keyboard and the screen show the result);
// "Cancel" puts the preset back in the state it had before the edit.
import {
  h,
  Button,
  Switch,
  Slider,
  ParamSlider,
  Select,
  Checkbox,
  Segmented,
  AngleDial,
  DirectionPicker,
  ColorItemEditor,
  ColorSwatch,
  ListRow,
  confirmDialog,
  promptDialog,
  toast,
  menu,
} from "./ui.js";
import { icon, effectIcon } from "./icons.js";
import {
  ui,
  api,
  guarded,
  preset,
  presets,
  catalogOf,
  settings,
  device,
  isPcMode,
  scheduleSave,
  savePreset,
  applyPreset,
  presetDot,
  refresh,
  uid,
  replacePreset,
  prefs,
  setPref,
} from "./store.js";
import { PhotoKeyboard, SchematicKeyboard } from "./keyboard.js";
import { startMirror, stopMirror } from "./media.js";
import { t } from "./i18n.js";

// Effect types that have a name in the catalogs (`effects.<type>`).
const EFFECT_TYPES = new Set([
  "solid",
  "paint",
  "breathing",
  "confetti",
  "cycle",
  "wave",
  "swipe",
  "twilight",
  "sun",
  "hourglass",
  "stacking",
  "blocks",
  "playback",
  "fade",
  "explosion",
  "implosion",
  "blaze",
  "fireworks",
  "matrix",
]);
export const effectName = (type) => (EFFECT_TYPES.has(type) ? t(`effects.${type}`) : (catalogOf(type)?.name ?? type));

// [family id, label key]
const FAMILIES = [
  ["looped", "lights.familyLooped"],
  ["triggered", "lights.familyTriggered"],
  ["matrix", "lights.familyMatrix"],
];

// Key selection shortcuts: `label` is a catalog key, `text` is shown as is (key legends).
const GROUPS = [
  { label: "lights.groupAll", kind: "all" },
  { text: "WASD", kind: (k) => [26, 4, 22, 7].includes(k.keyCode) },
  { text: "QWER", kind: (k) => [20, 26, 8, 21].includes(k.keyCode) },
  { label: "lights.groupLetters", kind: (k) => (k.keyCode >= 4 && k.keyCode <= 29) || k.keyCode === 51 },
  { label: "lights.groupNumbers", kind: (k) => k.keyCode >= 30 && k.keyCode <= 39 },
  { label: "lights.groupArrows", kind: (k) => [79, 80, 81, 82].includes(k.keyCode) },
  { label: "lights.groupFunction", kind: (k) => k.keyCode >= 58 && k.keyCode <= 69 },
  { label: "lights.groupNumpad", kind: (k) => k.keyCode >= 83 && k.keyCode <= 99 },
];

const state = ui.lights;
let keyboard = null;

const layer = () => preset().effects.find((e) => e.id === state.layerId) || null;
// Controls keep only the layer id and look the object up when the change happens:
// after saving, the preset may have been replaced by the server's copy.
const withLayer = (id, change) => {
  const fx = preset().effects.find((e) => e.id === id);
  if (fx) change(fx);
  return fx;
};
const keyId = (k) => `${k.column},${k.row}`;

// --------------------------------------------------------------- actions

export async function startEdit(id) {
  if (state.view !== "presets" && state.edit) await saveEdit(false);
  if (id !== ui.presetId || !isPcMode() || settings().pc_preset !== id) await applyPreset(id);
  ui.presetId = id;
  state.edit = { original: structuredClone(preset()) };
  state.layerId = preset().effects[0]?.id ?? null;
  state.view = "editor";
  refresh("device");
}

async function cancelEdit() {
  const original = state.edit?.original;
  state.edit = null;
  state.view = "presets";
  if (ui.mirror) stopMirror();
  if (original) {
    replacePreset(original);
    await savePreset(original);
  }
  refresh("device");
}

async function saveEdit(notify = true) {
  if (ui.saveTimer) await savePreset();
  state.edit = null;
  state.view = "presets";
  if (notify) toast(t("lights.presetSaved"), "success");
  refresh("device");
}

function openLibrary() {
  state.library = { base: structuredClone(preset().effects), pickId: null };
  state.pick = null;
  state.view = "library";
  refresh("device");
}

function pickEffect(type) {
  const config = structuredClone(catalogOf(type).default_config);
  config.id = state.library.pickId ?? uid();
  state.library.pickId = config.id;
  state.pick = type;
  // the first layer is on top (NGENUITY EffectEngine): the chosen one shows up right away
  preset().effects = [config, ...structuredClone(state.library.base)];
  scheduleSave();
  refresh("panel");
}

function closeLibrary(keep) {
  if (keep && state.pick) {
    state.layerId = state.library.pickId;
  } else {
    preset().effects = structuredClone(state.library.base);
    scheduleSave();
  }
  state.library = null;
  state.pick = null;
  state.view = "editor";
  refresh("device");
}

async function newPreset() {
  const name = await promptDialog(
    t("presets.new"),
    t("lights.nameLabel"),
    t("presets.newName", { number: presets().length + 1 }),
  );
  if (!name) return;
  const saved = await guarded(() => api("POST", "/api/presets", { name, effects: [] }));
  if (!saved) return;
  replacePreset(saved);
  await startEdit(saved.id);
  openLibrary();
}

export async function duplicatePreset(id) {
  const saved = await guarded(() => api("POST", `/api/presets/${id}/duplicate`, {}));
  if (saved) {
    replacePreset(saved);
    ui.presetId = saved.id;
    toast(t("lights.presetDuplicated"), "success");
    refresh("all");
  }
}

export async function renamePreset(id) {
  const target = presets().find((p) => p.id === id);
  const name = await promptDialog(t("lights.renameTitle"), t("lights.nameLabel"), target.name);
  if (!name) return;
  target.name = name;
  await savePreset(target);
  refresh("all");
}

export async function deletePreset(id) {
  const target = presets().find((p) => p.id === id);
  if (
    !(await confirmDialog(t("lights.deleteTitle"), t("lights.deleteConfirm", { name: target.name }), {
      confirm: t("common.delete"),
      danger: true,
    }))
  )
    return;
  const ok = await guarded(() => api("DELETE", `/api/presets/${id}`));
  if (!ok) return;
  const fresh = await guarded(() => api("GET", "/api/state"));
  if (fresh) Object.assign(ui.state, { presets: fresh.presets, settings: fresh.settings });
  if (ui.presetId === id) ui.presetId = ui.state.settings.pc_preset || ui.state.presets[0].id;
  refresh("all");
}

export function exportPreset(id) {
  const target = presets().find((p) => p.id === id);
  const blob = new Blob([JSON.stringify(target, null, 1)], { type: "application/json" });
  const link = h("a", { href: URL.createObjectURL(blob), download: `${target.name}.hxpreset.json` });
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

export function presetMenu(anchor, p) {
  menu(anchor, [
    { label: t("lights.edit"), icon: "edit", onClick: () => startEdit(p.id) },
    { label: t("lights.rename"), icon: "edit", onClick: () => renamePreset(p.id) },
    { label: t("lights.duplicate"), icon: "duplicate", onClick: () => duplicatePreset(p.id) },
    { label: t("presets.export"), icon: "export", onClick: () => exportPreset(p.id) },
    "-",
    {
      label: t("common.delete"),
      icon: "delete",
      kind: "danger",
      disabled: presets().length < 2,
      onClick: () => deletePreset(p.id),
    },
  ]);
}

function setBrightness(percent) {
  settings().brightness = percent;
  keyboard?.setBrightness(percent / 100);
  return guarded(() => api("POST", "/api/brightness", { percent }));
}

// ------------------------------------------------------------ key selection

function isSelected(key) {
  const fx = layer();
  if (!fx) return false;
  if (fx.type === "paint") return Boolean(fx.key_colors?.[keyId(key)]);
  return !fx.keys || fx.keys.some(([x, y]) => x === key.column && y === key.row);
}

function toggleKey(key, mode) {
  const fx = layer();
  if (!fx || !key) return mode;
  if (fx.type === "paint") {
    fx.key_colors = fx.key_colors || {};
    const id = keyId(key);
    const paint = mode ?? fx.key_colors[id] !== ui.brush;
    if (paint) fx.key_colors[id] = ui.brush;
    else delete fx.key_colors[id];
    scheduleSave();
    updateMarks();
    return paint;
  }
  const all = ui.state.keys;
  const set = new Set((fx.keys ?? all.map((k) => [k.column, k.row])).map(([x, y]) => `${x},${y}`));
  const add = mode ?? !set.has(keyId(key));
  if (add) set.add(keyId(key));
  else set.delete(keyId(key));
  fx.keys = set.size === all.length ? null : all.filter((k) => set.has(keyId(k))).map((k) => [k.column, k.row]);
  scheduleSave();
  updateMarks();
  refresh("head");
  return add;
}

function bulkSelect(kind) {
  const fx = layer();
  if (!fx || fx.type === "paint") return;
  const all = ui.state.keys;
  const current = new Set((fx.keys ?? all.map((k) => [k.column, k.row])).map(([x, y]) => `${x},${y}`));
  let pick;
  if (kind === "all") pick = () => true;
  else if (kind === "none") pick = () => false;
  else if (kind === "invert") pick = (k) => !current.has(keyId(k));
  else pick = (k) => kind(k) || (fx.keys !== null && current.has(keyId(k)));
  const chosen = all.filter(pick);
  fx.keys = chosen.length === all.length ? null : chosen.map((k) => [k.column, k.row]);
  scheduleSave();
  updateMarks();
  refresh("head");
}

export function updateMarks() {
  keyboard?.setSelection(isSelected, state.view === "editor" && Boolean(layer()));
}

// ------------------------------------------------------------------ header

function modePill() {
  const connected = device().connected;
  const mode = settings().mode;
  return Segmented({
    label: t("lights.keyboardMode"),
    className: "pill-group",
    itemClass: "pill",
    value: mode === "pc" ? "pc" : String(mode),
    options: [
      { value: "pc", label: t("lights.modeLive"), dot: mode === "pc", title: t("lights.modeLiveHint") },
      ...[0, 1, 2].map((n) => ({
        value: String(n),
        label: t("lights.profile", { number: n + 1 }),
        disabled: !connected,
        title: connected ? t("lights.profileHint", { number: n + 1 }) : t("lights.profileConnect"),
      })),
    ],
    onChange: async (v) => {
      if (v === "pc") await applyPreset(ui.presetId);
      else await guarded(() => api("POST", `/api/mode/slot/${v}`, {}));
      refresh("device");
    },
  });
}

function selectionPill() {
  const fx = layer();
  if (!fx) return null;
  if (fx.type === "paint") {
    return h(
      "div",
      { class: "pill-group", role: "toolbar", "aria-label": t("lights.brush") },
      h("span", { class: "pill-count", text: t("lights.brush") }),
      ColorSwatch({
        value: ui.brush,
        label: t("lights.brushColor"),
        onChange: (c) => {
          ui.brush = c;
        },
      }),
      h("span", { class: "pill-count", text: t("lights.paintHintShort") }),
    );
  }
  const count = fx.keys ? fx.keys.length : ui.state.keys.length;
  const btn = (label, kind, extra = {}) =>
    h("button", { type: "button", class: "pill", onclick: () => bulkSelect(kind), ...extra }, label);
  return h(
    "div",
    { class: "pill-group", role: "toolbar", "aria-label": t("lights.selectKeys") },
    h(
      "button",
      { type: "button", class: "pill", title: t("lights.clearTitle"), onclick: () => bulkSelect("none") },
      h("span", { html: icon("selection") }),
      t("lights.clear"),
    ),
    h("span", { class: "pill-sep" }),
    GROUPS.map((group) => btn(group.label ? t(group.label) : group.text, group.kind)),
    h("span", { class: "pill-sep" }),
    btn(t("lights.invert"), "invert"),
    h("span", { class: "pill-count", text: t("lights.keyCount", { count }) }),
  );
}

export function pill() {
  if (state.view === "editor") return selectionPill();
  if (state.view === "library") return null;
  return modePill();
}

// ---------------------------------------------------------------- keyboard

export function stage() {
  const keys = ui.state.keys;
  const photo = ui.state.assets?.keyboard;
  const editing = state.view === "editor";
  keyboard = photo
    ? PhotoKeyboard({
        keys,
        photo,
        label: t("lights.keyboardEditLabel"),
        interactive: editing,
        onToggle: toggleKey,
      })
    : SchematicKeyboard({
        keys,
        glow: true,
        label: t("lights.keyboardLabel"),
        onSelect: (k) => editing && toggleKey(k, null),
      });
  keyboard.setBrightness(settings().brightness / 100);
  keyboard.paint(ui.frame);
  updateMarks();
  return keyboard;
}

export const paint = (frame) => keyboard?.paint(frame);
export const press = (code) => keyboard?.press(code);
export const setBrightnessPreview = (v) => keyboard?.setBrightness(v);

export function hint() {
  if (state.view === "editor" && layer()) {
    return layer().type === "paint" ? t("lights.paintHint") : t("lights.selectHint");
  }
  if (state.view === "library") return t("lights.libraryHint");
  const mode = settings().mode;
  if (mode !== "pc") {
    return settings().slots[String(mode)]
      ? t("lights.onboardHint", { number: Number(mode) + 1 })
      : t("lights.onboardExternalHint", { number: Number(mode) + 1 });
  }
  return "";
}

// ------------------------------------------------------------------- panel

export function panel() {
  if (state.view === "editor" && state.edit) return editorPanel();
  if (state.view === "library" && state.library) return libraryPanel();
  state.view = "presets";
  return presetsPanel();
}

function presetsPanel() {
  const s = settings();
  const value = h("span", { class: "bright-value", text: String(s.brightness) });
  const lightsOn = s.brightness > 0;
  const toggle = Switch({
    compact: true,
    label: t("lights.lightsOn"),
    checked: lightsOn,
    onChange: async (on) => {
      if (on) await setBrightness(prefs().lastBrightness || 100);
      else {
        setPref("lastBrightness", s.brightness || 100);
        await setBrightness(0);
      }
      refresh("panel");
    },
  });
  const bright = h(
    "div",
    { class: "box brightness-col", role: "group", "aria-label": t("lights.brightness") },
    value,
    h("span", { html: icon("brightMax") }),
    Slider({
      label: t("lights.keyboardBrightness"),
      vertical: true,
      value: s.brightness,
      format: (v) => `${v}%`,
      onInput: (v) => {
        value.textContent = String(v);
        keyboard?.setBrightness(v / 100);
      },
      onChange: async (v) => {
        await setBrightness(v);
        if (v > 0 !== lightsOn) refresh("panel");
      },
    }),
    h("span", { class: "min-dot", "aria-hidden": "true" }),
  );

  const current = ui.presetId;
  const items = presets().map((p) =>
    ListRow({
      label: p.name,
      selected: p.id === current,
      leading: h("span", { class: "color-dot", style: `--dot:${presetDot(p)}` }),
      onSelect: () => choosePreset(p.id),
      onDoubleClick: () => startEdit(p.id),
      onMore: (anchor) => presetMenu(anchor, p),
      moreLabel: t("presets.options", { name: p.name }),
    }),
  );
  const box = h(
    "div",
    { class: "box presets-box" },
    h("h3", { class: "box-title", id: "presets-title" }, t("presets.title")),
    h("div", { class: "item-grid", role: "group", "aria-labelledby": "presets-title" }, items),
    h("button", {
      type: "button",
      class: "fab",
      title: t("presets.new"),
      "aria-label": t("presets.new"),
      html: icon("add"),
      onclick: newPreset,
    }),
  );
  return {
    title: [h("h2", { class: "panel-title", text: t("tabs.lights") }), toggle],
    body: h("div", { class: "panel-body grid-lights" }, bright, box),
  };
}

async function choosePreset(id) {
  const ok = await applyPreset(id);
  if (ok) refresh("device");
}

function editorPanel() {
  const p = preset();
  const effects = p.effects;
  if (!layer()) state.layerId = effects[0]?.id ?? null;
  const fx = layer();

  const list = effects.map((e, index) =>
    h(
      "li",
      {},
      ListRow({
        label: effectName(e.type),
        selected: e.id === state.layerId,
        dim: e.enabled === false,
        leading: h("span", { html: effectIcon(e.type) }),
        trailing: e.enabled === false ? h("span", { html: icon("eyeOff"), title: t("lights.hidden") }) : null,
        onSelect: () => {
          state.layerId = e.id;
          refresh("panel");
          refresh("head");
          updateMarks();
        },
        moreLabel: t("presets.options", { name: effectName(e.type) }),
        onMore: (more) => {
          menu(more, [
            {
              label: e.enabled === false ? t("lights.show") : t("lights.hide"),
              icon: e.enabled === false ? "eye" : "eyeOff",
              onClick: () => {
                withLayer(e.id, (cur) => {
                  cur.enabled = cur.enabled === false;
                });
                scheduleSave();
                refresh("panel");
              },
            },
            { label: t("lights.moveUp"), icon: "up", disabled: index === 0, onClick: () => moveLayer(index, -1) },
            {
              label: t("lights.moveDown"),
              icon: "down",
              disabled: index === effects.length - 1,
              onClick: () => moveLayer(index, 1),
            },
            "-",
            { label: t("common.delete"), icon: "delete", kind: "danger", onClick: () => removeLayer(index) },
          ]);
        },
      }),
    ),
  );
  const effectsBox = h(
    "div",
    { class: "box" },
    h("div", { class: "box-title" }, t("lights.effects")),
    h(
      "button",
      { type: "button", class: "item add-row", onclick: openLibrary },
      h("span", { html: icon("add") }),
      h("span", { class: "item-label", text: t("lights.addEffect") }),
    ),
    effects.length
      ? h("ul", { class: "item-list", "aria-label": t("lights.layers") }, list)
      : h("p", { class: "box-hint", text: t("lights.noEffects") }),
  );

  return {
    title: h("h2", { class: "panel-title plain", text: p.name }),
    body: h("div", { class: "panel-body grid-editor" }, effectsBox, colorBox(fx), paramsBox(fx)),
    foot: [
      Button(t("common.cancel"), { icon: "cancel", onClick: cancelEdit }),
      Button(t("common.save"), { icon: "confirm", kind: "primary", onClick: () => saveEdit(true) }),
    ],
  };
}

function moveLayer(index, delta) {
  const effects = preset().effects;
  const target = index + delta;
  if (target < 0 || target >= effects.length) return;
  const [item] = effects.splice(index, 1);
  effects.splice(target, 0, item);
  scheduleSave();
  refresh("panel");
}

async function removeLayer(index) {
  const fx = preset().effects[index];
  if (
    !(await confirmDialog(
      t("lights.deleteEffectTitle"),
      t("lights.deleteEffectConfirm", { name: effectName(fx.type) }),
      {
        confirm: t("common.delete"),
        danger: true,
      },
    ))
  )
    return;
  preset().effects.splice(index, 1);
  if (fx.id === state.layerId) state.layerId = preset().effects[0]?.id ?? null;
  if (ui.mirror?.effectId === fx.id) stopMirror();
  scheduleSave();
  refresh("panel");
  refresh("head");
  updateMarks();
}

function colorBox(fx) {
  const box = h("div", { class: "box" }, h("div", { class: "box-title" }, t("lights.color")));
  if (!fx) {
    box.append(h("div", { class: "empty", html: icon("lights") }, h("span", { text: t("lights.addEffectForColors") })));
    return box;
  }
  const info = catalogOf(fx.type);
  const colorParam = info.params.find((p) => p.kind === "color" || p.kind === "colorlist");
  if (colorParam) {
    box.append(
      ColorItemEditor({
        value: fx[colorParam.name] ?? colorParam.default,
        allowedTypes: colorParam.allowed_types,
        allowRandom: colorParam.allow_random !== false,
        onChange: (v) => {
          withLayer(fx.id, (cur) => {
            cur[colorParam.name] = v;
          });
          scheduleSave();
          refreshDots();
        },
      }),
    );
  }
  if (fx.type === "paint") box.append(paintInfo(fx));
  if (fx.type === "matrix") box.append(mirrorControls(fx));
  if (fx.type === "playback") box.append(playbackControls(fx));
  if (!colorParam && !["paint", "matrix", "playback"].includes(fx.type)) {
    box.append(h("p", { class: "box-text", text: t("lights.ownColors") }));
  }
  const note = info.onboard_trigger
    ? t("lights.noteOnboard")
    : info.family === "triggered"
      ? t("lights.noteLiveOnly")
      : null;
  if (note) box.append(h("p", { class: "box-hint", text: note }));
  return box;
}

function refreshDots() {
  // the preset's dot follows the color (shown in the sidebar)
  refresh("sidebar");
}

function paintInfo(fx) {
  const painted = Object.keys(fx.key_colors || {}).length;
  return h(
    "div",
    { class: "field" },
    h("p", {
      class: "box-text",
      text: t("lights.paintInfo", { count: painted }),
    }),
    painted
      ? Button(t("lights.clearPaint"), {
          icon: "delete",
          kind: "small",
          onClick: () => {
            withLayer(fx.id, (cur) => {
              cur.key_colors = {};
            });
            scheduleSave();
            updateMarks();
            refresh("panel");
          },
        })
      : null,
  );
}

function mirrorControls(fx) {
  const running = ui.mirror?.effectId === fx.id;
  return h(
    "div",
    { class: "field" },
    h("p", {
      class: "box-text",
      text: t("lights.mirrorText"),
    }),
    h(
      "div",
      { class: "form-row" },
      running
        ? Button(t("lights.mirrorStop"), { icon: "stop", kind: "danger", onClick: stopMirror })
        : Button(t("lights.mirrorStart"), { icon: "screen", kind: "primary", onClick: () => startMirror(fx) }),
    ),
  );
}

function playbackControls(fx) {
  const captures = ui.state.captures;
  if (!captures.length)
    return h("p", {
      class: "box-text",
      text: t("lights.noCaptures", { apps: t("sidebar.apps"), capture: t("capture.title") }),
    });
  return h(
    "div",
    { class: "field" },
    h("span", { class: "param-title upper", text: t("lights.capture") }),
    Select({
      label: t("lights.captureToPlay"),
      value: fx.capture_id ?? "",
      options: captures.map((c) => ({
        value: c.id,
        label: t("lights.captureOption", { name: c.name, count: c.frames }),
      })),
      onChange: (v) => {
        withLayer(fx.id, (cur) => {
          cur.capture_id = v;
        });
        scheduleSave();
      },
    }),
  );
}

// Parameter names that have a title in the catalogs (`effectParams.<name>`).
const PARAM_TITLES = {
  speed: "effectParams.speed",
  opacity: "effectParams.opacity",
  angle: "effectParams.angle",
  direction: "effectParams.direction",
  frame_interval: "effectParams.frameInterval",
  total_frames: "effectParams.totalFrames",
};

function paramTitle(param) {
  const key = PARAM_TITLES[param.name];
  return key ? t(key) : param.label.replace(/\s*\(.*\)\s*$/, "");
}

function paramsBox(fx) {
  const box = h("div", { class: "box" });
  if (!fx) return box;
  const info = catalogOf(fx.type);
  const order = (p) => ({ angle: 0, direction: 0, speed: 1, opacity: 9 })[p.name] ?? 5;
  const controls = info.params
    .filter((p) => p.kind !== "color" && p.kind !== "colorlist")
    .sort((a, b) => order(a) - order(b))
    .map((param) => paramControl(fx, param));
  if (fx.type === "matrix") controls.push(vividControl(fx));
  box.append(...controls.filter(Boolean));
  if (!box.children.length) box.append(h("p", { class: "box-hint", text: t("lights.noSettings") }));
  return box;
}

function paramControl(fx, param) {
  const value = fx[param.name] ?? param.default;
  const set = (v) => {
    withLayer(fx.id, (cur) => {
      cur[param.name] = v;
    });
    scheduleSave();
  };
  const title = paramTitle(param);
  switch (param.kind) {
    case "bool":
      return Checkbox({ checked: Boolean(value), label: title, onChange: set });
    case "direction":
      return h(
        "div",
        { class: "param" },
        h("span", { class: "param-title upper", text: title }),
        DirectionPicker({ label: title, options: param.options, value, onChange: set }),
      );
    case "enum": {
      const options = (param.options || []).map((o) => (typeof o === "object" ? o : { value: o, label: o }));
      return h(
        "div",
        { class: "param" },
        h("span", { class: "param-title upper", text: title }),
        Select({ label: title, value, options, onChange: set }),
      );
    }
    case "float":
      if (param.name === "angle") {
        return h(
          "div",
          { class: "param" },
          h("span", { class: "param-title upper", text: title }),
          AngleDial({ label: title, value, onChange: set }),
        );
      }
      return ParamSlider({
        title,
        value,
        min: param.min,
        max: param.max,
        step: param.step ?? 0.01,
        format: (v) => Number(v).toFixed(2),
        onChange: set,
      });
    case "int": {
      if (param.min === param.max) return null; // fixed (e.g. the Solid speed)
      if (param.name === "speed") {
        // In NGENUITY the speed goes from 0 to 100 (100 = fastest). Here the stored
        // value is the cycle length in ms (larger = slower), so we convert.
        const span = param.max - param.min;
        const toSpeed = (ms) => Math.round(((param.max - ms) / span) * 100);
        const toMs = (sp) => Math.round(param.max - (sp / 100) * span);
        return ParamSlider({
          title,
          value: toSpeed(value),
          min: 0,
          max: 100,
          format: (v) => String(v),
          onChange: (v) => set(toMs(v)),
        });
      }
      const unit = param.name === "frame_interval" ? " ms" : "";
      const step = param.max - param.min > 2000 ? 10 : 1;
      return ParamSlider({
        title,
        upper: param.name !== "opacity",
        value,
        min: param.min,
        max: param.max,
        step,
        format: (v) => `${v}${unit}`,
        onChange: set,
      });
    }
    default:
      return null;
  }
}

function vividControl(fx) {
  return ParamSlider({
    title: t("lights.colorBoost"),
    value: fx.vivid ?? 0,
    min: 0,
    max: 100,
    format: (v) => `${v}%`,
    onChange: (v) => {
      withLayer(fx.id, (cur) => {
        cur.vivid = v;
      });
      scheduleSave();
    },
  });
}

function libraryPanel() {
  const sections = FAMILIES.map(([family, labelKey]) => {
    const label = t(labelKey);
    const entries = ui.state.catalog.filter((c) => c.family === family);
    if (!entries.length) return null;
    return h(
      "section",
      { class: "field" },
      h("h3", { class: "box-title", text: label }),
      h(
        "div",
        { class: "item-grid", role: "group", "aria-label": label },
        entries.map((c) =>
          ListRow({
            label: effectName(c.type),
            selected: state.pick === c.type,
            leading: h("span", { html: effectIcon(c.type) }),
            onSelect: () => pickEffect(c.type),
            onDoubleClick: () => {
              pickEffect(c.type);
              closeLibrary(true);
            },
          }),
        ),
      ),
    );
  });
  return {
    title: h("h2", { class: "panel-title", text: t("lights.effectLibrary") }),
    body: h("div", { class: "panel-body grid-library" }, h("div", { class: "box" }, sections)),
    foot: [
      Button(t("common.cancel"), { icon: "cancel", onClick: () => closeLibrary(false) }),
      Button(t("lights.addEffect"), {
        icon: "confirm",
        kind: "primary",
        disabled: !state.pick,
        onClick: () => closeLibrary(true),
      }),
    ],
  };
}

// Keeps the screen consistent when the preset being edited is deleted elsewhere.
export function onPresetsChanged() {
  if (state.edit && !presets().some((p) => p.id === ui.presetId)) {
    state.edit = null;
    state.view = "presets";
  }
}
