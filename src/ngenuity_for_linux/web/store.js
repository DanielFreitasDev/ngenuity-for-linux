// Interface state and access to the local API (the Python server on 127.0.0.1).
import { toast } from "./ui.js";
import { t } from "./i18n.js";

export const ui = {
  state: null, // answer of /api/state, kept up to date by the events
  presetId: null, // preset being shown/edited
  frame: {}, // current colors by key code (preview)
  saveTimer: null,
  lights: { view: "presets", edit: null, layerId: null, pick: null },
  keys: { section: "keys", target: null, macroId: null, open: new Set(["alpha"]), query: "" },
  devset: { section: "memory" },
  mirror: null,
  capture: null,
  brush: "#00b3ff",
};

const listeners = new Map();
export function on(event, handler) {
  if (!listeners.has(event)) listeners.set(event, new Set());
  listeners.get(event).add(handler);
}
export function emit(event, data) {
  listeners.get(event)?.forEach((handler) => handler(data));
}
// Asks the screen to redraw (part: "all", "panel", "head", "keyboard", "sidebar").
export const refresh = (part = "all") => emit("refresh", part);

export const uid = () => crypto.randomUUID().replaceAll("-", "");

// ---------------------------------------------------------------- session

// The session token is kept per origin (scheme, host and port): unlike a cookie, another program
// listening on 127.0.0.1 at another port cannot receive it.
const SESSION_KEY = "ngl-session";
const sessionToken = () => {
  try {
    return localStorage.getItem(SESSION_KEY) || "";
  } catch {
    return "";
  }
};
export const authHeaders = () => ({ Authorization: `Bearer ${sessionToken()}` });

// The program opens the browser at /?code=<one-time code>: exchange it for the token and clean the
// address (the code is spent anyway).
export async function signInFromAddress() {
  const code = new URLSearchParams(location.search).get("code");
  if (!code) return;
  history.replaceState(null, "", `${location.pathname}${location.hash}`);
  const response = await fetch("/api/session", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code }),
  }).catch(() => null);
  if (response?.ok) localStorage.setItem(SESSION_KEY, (await response.json()).token);
}

export async function api(method, path, body) {
  const options = { method, headers: authHeaders() };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error(t("errors.noConnection"));
  }
  const data = await response.json().catch(() => null);
  if (response.status === 401) emit("unauthorized");
  if (!response.ok) throw new Error(data?.error || t("errors.httpStatus", { status: response.status }));
  // A cut answer (the connection dropped while it arrived) is a failure, not an empty state.
  if (data === null) throw new Error(t("errors.noConnection"));
  return data;
}

// Server-sent events read with fetch, so the request can carry the session header (EventSource
// cannot send headers). Like EventSource, it reconnects by itself, waiting longer each time.
export class EventStream {
  constructor(url) {
    this.url = url;
    this.listeners = new Map();
    this.onopen = null;
    this.onerror = null;
    this.closed = false;
    this.controller = null;
    this.run();
  }

  addEventListener(name, handler) {
    if (!this.listeners.has(name)) this.listeners.set(name, []);
    this.listeners.get(name).push(handler);
  }

  close() {
    this.closed = true;
    this.controller?.abort();
  }

  async run() {
    let delay = 1000;
    while (!this.closed) {
      this.controller = new AbortController();
      try {
        const response = await fetch(this.url, {
          headers: authHeaders(),
          cache: "no-store",
          signal: this.controller.signal,
        });
        if (response.status === 401) {
          this.closed = true;
          emit("unauthorized");
          break;
        }
        if (!response.ok || !response.body) throw new Error(`HTTP ${response.status}`);
        delay = 1000;
        this.onopen?.();
        const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
        let buffer = "";
        for (;;) {
          const { value, done } = await reader.read();
          if (done) break;
          buffer += value;
          let end;
          while ((end = buffer.indexOf("\n\n")) >= 0) {
            this.dispatch(buffer.slice(0, end));
            buffer = buffer.slice(end + 2);
          }
        }
      } catch {
        /* connection lost (or closed on purpose): try again below */
      }
      if (this.closed) break;
      this.onerror?.();
      await new Promise((resolve) => setTimeout(resolve, delay));
      delay = Math.min(delay * 2, 10000);
    }
  }

  dispatch(block) {
    let name = "message";
    const data = [];
    for (const line of block.split("\n")) {
      if (line.startsWith("event:")) name = line.slice(6).trim();
      else if (line.startsWith("data:")) data.push(line.slice(5).replace(/^ /, ""));
    }
    if (!data.length) return; // a comment, such as the ": ping" that keeps the connection alive
    for (const handler of this.listeners.get(name) ?? []) handler({ data: data.join("\n") });
  }
}

export async function guarded(action) {
  try {
    return await action();
  } catch (error) {
    toast(error.message, "error");
    return undefined;
  }
}

// ------------------------------------------------------------------- presets

export const presets = () => ui.state.presets;
export const preset = () => ui.state.presets.find((p) => p.id === ui.presetId) || ui.state.presets[0];
export const catalogOf = (type) => ui.state.catalog.find((c) => c.type === type);
export const device = () => ui.state.device;
export const settings = () => ui.state.settings;
export const isPcMode = () => ui.state.settings.mode === "pc";

export function replacePreset(saved) {
  const list = ui.state.presets;
  const index = list.findIndex((p) => p.id === saved.id);
  if (index >= 0) list[index] = saved;
  else list.push(saved);
}

export function scheduleSave() {
  clearTimeout(ui.saveTimer);
  ui.saveTimer = setTimeout(() => savePreset(), 250);
}

// Saves the preset. The copy returned by the server only replaces the local one if
// no newer change was made while the request was in flight (otherwise the newer
// change would be lost).
let saveSeq = 0;
export async function savePreset(target = preset()) {
  clearTimeout(ui.saveTimer);
  ui.saveTimer = null;
  const seq = ++saveSeq;
  ui.saving = (ui.saving || 0) + 1;
  try {
    const saved = await guarded(() => api("POST", "/api/presets", target));
    if (saved && seq === saveSeq && !ui.saveTimer) replacePreset(saved);
    return saved;
  } finally {
    ui.saving -= 1;
  }
}

// Is there a local change the server has not confirmed yet?
export const hasPendingSave = () => Boolean(ui.saveTimer) || ui.saving > 0;

// The preset the keyboard shows now in PC mode (the "active" one).
export const activePresetId = () => (isPcMode() ? ui.state.settings.pc_preset : null);

export async function applyPreset(id) {
  ui.presetId = id;
  if (ui.saveTimer) await savePreset();
  const ok = await guarded(() => api("POST", "/api/mode/pc", { preset_id: id }));
  if (ok) {
    ui.state.settings.mode = "pc";
    ui.state.settings.pc_preset = id;
  }
  return ok;
}

// A preset's accent color (the dot in the list), taken from its lighting layers.
export function presetDot(p) {
  const fx = (p.effects || []).find((e) => e.enabled !== false);
  if (!fx) return "radial-gradient(circle at 35% 30%, #8a8a8a, #3a3a3a)";
  const stops = fx.color?.stops ?? [];
  if (
    fx.color?.random ||
    !stops.length ||
    ["cycle", "confetti", "sun", "fireworks", "matrix", "playback"].includes(fx.type)
  ) {
    return "conic-gradient(from 200deg, #ff2d2d, #ffd21f, #3cdc2e, #22c7ff, #3b45ff, #c52bff, #ff2d2d)";
  }
  const colors = stops.map((s) => s.color);
  if (colors.length === 1)
    return `radial-gradient(circle at 35% 30%, color-mix(in srgb, ${colors[0]} 70%, #fff), ${colors[0]} 60%)`;
  if (fx.color.type === "two_solid") return `linear-gradient(90deg, ${colors[0]} 50%, ${colors[1]} 50%)`;
  const sorted = [...stops].sort((a, b) => a.position - b.position);
  return `linear-gradient(90deg, ${sorted.map((s) => `${s.color} ${Math.round(s.position * 100)}%`).join(", ")})`;
}

// ---------------------------------------------- preferences of this screen only

const PREF_KEY = "hx-prefs";
function readPrefs() {
  try {
    return JSON.parse(localStorage.getItem(PREF_KEY)) || {};
  } catch {
    return {};
  }
}
export function prefs() {
  return readPrefs();
}
export function setPref(key, value) {
  const all = readPrefs();
  all[key] = value;
  try {
    localStorage.setItem(PREF_KEY, JSON.stringify(all));
  } catch {
    toast(t("errors.preferenceNotSaved"), "error");
  }
}

// Wallpaper per preset (like NGENUITY's profiles): name of an imported file or an
// uploaded image (a reduced data URL), with blur and dim.
export function wallpaperOf(presetId) {
  const all = readPrefs().wallpapers || {};
  return all[presetId] || all.default || null;
}
export function setWallpaper(presetId, value) {
  const all = readPrefs().wallpapers || {};
  all[presetId] = value;
  setPref("wallpapers", all);
}
