// Device Settings tab: onboard memory (3 profiles that work without the
// program, Fn + 1/2/3) and keyboard information.
import { h, Button, Select, Segmented } from "./ui.js";
import { icon } from "./icons.js";
import { t } from "./i18n.js";
import { ui, api, guarded, presets, preset, settings, device, savePreset, refresh } from "./store.js";
import { PhotoKeyboard, SchematicKeyboard } from "./keyboard.js";

const state = ui.devset;
let keyboard = null;

const LAYOUT_KEYS = { 104: "info.layoutAnsi", 105: "info.layoutIso", 106: "info.layoutAbnt2", 108: "info.layoutJis" };

export const pill = () => null;
export const paint = (frame) => keyboard?.paint(frame);
export const press = (code) => keyboard?.press(code);
export const hint = () => "";

export function stage() {
  const keys = ui.state.keys;
  const photo = ui.state.assets?.keyboard;
  keyboard = photo
    ? PhotoKeyboard({ keys, photo, label: "Alloy Origins" })
    : SchematicKeyboard({ keys, glow: true, interactive: false });
  keyboard.setBrightness(settings().brightness / 100);
  keyboard.paint(ui.frame);
  return keyboard;
}

export function panel() {
  const sections = [
    ["memory", t("memory.tab"), "memory"],
    ["info", t("info.title"), "info"],
  ];
  const nav = h(
    "div",
    { class: "box" },
    h("div", { class: "box-title", text: t("info.device") }),
    h(
      "div",
      { class: "item-list", role: "tablist", "aria-label": t("info.navLabel") },
      sections.map(([id, label, ico]) =>
        h(
          "button",
          {
            type: "button",
            class: `item${state.section === id ? " selected" : ""}`,
            role: "tab",
            "aria-selected": String(state.section === id),
            onclick: () => {
              state.section = id;
              refresh("panel");
            },
          },
          h("span", { html: icon(ico) }),
          h("span", { class: "item-label", text: label }),
        ),
      ),
    ),
  );
  const content = state.section === "info" ? infoSection() : memorySection();
  return {
    title: h("h2", { class: "panel-title", text: t("tabs.settings") }),
    body: h("div", { class: "panel-body grid-settings" }, nav, h("div", { class: "box" }, content)),
  };
}

export function jobText(job) {
  if (job.state === "running")
    return t("memory.saving", { preset: job.preset, percent: Math.round(job.progress * 100) });
  if (job.state === "done") return t("memory.saved", { count: job.frames });
  return t("memory.failed", { error: job.error });
}

function memorySection() {
  const s = settings();
  const { job } = ui.state;
  const connected = device().connected;
  const busy = job && job.state === "running";
  const slots = [0, 1, 2].map((slot) => {
    const info = s.slots[String(slot)];
    const active = s.mode === slot;
    let chosen = info?.preset_id && presets().some((p) => p.id === info.preset_id) ? info.preset_id : ui.presetId;
    const jobHere = job && job.slot === slot ? job : null;
    return h(
      "section",
      { class: `slot${active ? " active" : ""}`, "aria-label": t("memory.profile", { number: slot + 1 }) },
      h(
        "div",
        { class: "slot-head" },
        h("span", { class: "slot-num", text: t("memory.profile", { number: slot + 1 }) }),
        h("span", { class: `badge${active ? " on" : ""}`, text: active ? t("memory.active") : `Fn + ${slot + 1}` }),
      ),
      h("p", {
        class: "box-hint",
        text: info ? t("memory.savedInfo", { name: info.name, time: info.synced_at }) : t("memory.notSavedByProgram"),
      }),
      Select({
        label: t("memory.presetFor", { number: slot + 1 }),
        value: chosen,
        options: presets().map((p) => ({ value: p.id, label: p.name })),
        onChange: (v) => {
          chosen = v;
        },
      }),
      h(
        "div",
        { class: "form-row" },
        Button(t("memory.save"), {
          icon: "import",
          kind: "primary small",
          disabled: busy || !connected,
          title: connected ? null : t("memory.connectToSave"),
          onClick: async () => {
            if (chosen === preset().id && ui.saveTimer) await savePreset();
            await guarded(() => api("POST", `/api/slots/${slot}/sync`, { preset_id: chosen }));
          },
        }),
        Button(t("memory.use"), {
          kind: "small",
          disabled: busy || active || !connected,
          onClick: () => guarded(() => api("POST", `/api/mode/slot/${slot}`, {})),
        }),
      ),
      jobHere
        ? h(
            "div",
            { class: "field" },
            h(
              "div",
              {
                class: "progress",
                role: "progressbar",
                "aria-valuemin": 0,
                "aria-valuemax": 100,
                "aria-valuenow": Math.round(jobHere.progress * 100),
                "aria-label": t("memory.savingProfile", { number: slot + 1 }),
              },
              h("i", { style: `--p:${jobHere.progress * 100}%` }),
            ),
            h("span", { class: "box-hint", role: "status", text: jobText(jobHere) }),
          )
        : null,
    );
  });
  const dump = h("pre", { class: "dump", hidden: true });
  return [
    h("div", { class: "box-title", text: t("memory.title") }),
    h("p", {
      class: "box-text",
      text: t("memory.description"),
    }),
    connected
      ? null
      : h("p", {
          class: "box-hint",
          text: device().demo ? t("memory.demo") : t("memory.connectHint"),
        }),
    h("div", { class: "slots" }, slots),
    h(
      "div",
      { class: "field" },
      h("span", { class: "param-title upper", text: t("memory.onExit") }),
      Segmented({
        label: t("memory.exitProfile"),
        value: String(s.exit_slot ?? 0),
        options: [0, 1, 2].map((n) => ({ value: String(n), label: t("memory.backToProfile", { number: n + 1 }) })),
        onChange: (v) => guarded(() => api("POST", "/api/options", { exit_slot: Number(v) })),
      }),
    ),
    h(
      "div",
      { class: "form-row" },
      Button(t("memory.read"), {
        icon: "memory",
        kind: "small",
        disabled: !connected,
        onClick: async () => {
          const data = await guarded(() => api("GET", "/api/onboard"));
          if (!data) return;
          dump.hidden = false;
          dump.textContent = data
            .map((slot) => {
              const name =
                slot.slot === "current" ? t("memory.active") : t("memory.profile", { number: slot.slot + 1 });
              const blocks = ["disable_alt_tab", "disable_alt_f4", "disable_shift_tab", "disable_ctrl_esc"].filter(
                (f) => slot[f],
              ).length;
              return t("memory.dumpLine", {
                name: name.padEnd(9),
                id: String(slot.profile_id),
                brightness: String(slot.brightness),
                gameMode: slot.game_mode ? t("memory.yes") : t("memory.no"),
                count: blocks,
              });
            })
            .join("\n");
        },
      }),
    ),
    dump,
  ];
}

function infoSection() {
  const d = device();
  const info = d.info || {};
  const hex = (n) => (typeof n === "number" ? n.toString(16).padStart(4, "0") : "—");
  const status = d.connected ? t("device.connected") : d.demo ? t("info.statusDemo") : t("device.disconnected");
  const rows = [
    [t("info.device"), "HyperX Alloy Origins"],
    [t("info.status"), status],
    [t("info.layout"), LAYOUT_KEYS[d.layout] ? t(LAYOUT_KEYS[d.layout]) : String(d.layout)],
    [t("info.firmware"), info.firmware ?? "—"],
    [t("info.connection"), d.connected ? (d.transport === "hidraw" ? t("info.hidraw") : t("info.usbfs")) : "—"],
    ["USB", info.vendor_id ? `${hex(info.vendor_id)}:${hex(info.product_id)}` : "—"],
  ];
  if (d.error && !d.connected) rows.push([t("info.lastError"), d.error]);
  return [
    h("div", { class: "box-title", text: t("info.title") }),
    h(
      "dl",
      { class: "kv" },
      rows.map(([k, v]) => [h("dt", { text: k }), h("dd", { text: v })]),
    ),
  ];
}
