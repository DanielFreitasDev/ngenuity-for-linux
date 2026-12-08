// Keyboard drawing, the same way NGENUITY 3.x does it:
// - photo with light: the Alloy Origins photo (imported from NGENUITY 2.39) has
//   transparent legends and gaps between the keys. Underneath it we paint the
//   color of each key in three layers (sharp, glow and halo); the color shows
//   through the legends and leaks through the gaps, like real light.
// - schematic: keys drawn with their name written on them (the NGENUITY Keys tab).
import { h } from "./ui.js";
import { icon } from "./icons.js";
import { t } from "./i18n.js";

// Layout coordinates (same scale as NGENUITY); the photo is 2.4x this.
export const BOARD_W = 800;
export const BOARD_H = 575 / 2.4;
const PHOTO_RATIO = 1920 / 575;
const UNLIT = "#0e0e10";

function bounds(keys) {
  const xs = keys.map((k) => k.x),
    ys = keys.map((k) => k.y);
  return {
    minX: Math.min(...xs),
    minY: Math.min(...ys),
    maxX: Math.max(...keys.map((k) => k.x + k.w)),
    maxY: Math.max(...keys.map((k) => k.y + k.h)),
  };
}

const pct = (v, total) => `${(v / total) * 100}%`;

// Drag selection: press a key and sweep over others to apply the same action.
function bindDragSelect(layer, selector, onToggle) {
  let mode = null;
  const keyAt = (e) => document.elementFromPoint(e.clientX, e.clientY)?.closest(selector);
  layer.addEventListener("pointerdown", (e) => {
    const key = e.target.closest(selector);
    if (!key || e.button !== 0) return;
    e.preventDefault();
    key.focus({ preventScroll: true });
    mode = onToggle(key, null);
    layer.setPointerCapture(e.pointerId);
    const seen = new Set([key]);
    const move = (ev) => {
      const other = keyAt(ev);
      if (other && !seen.has(other) && layer.contains(other)) {
        seen.add(other);
        onToggle(other, mode);
      }
    };
    const up = () => {
      mode = null;
      layer.removeEventListener("pointermove", move);
    };
    layer.addEventListener("pointermove", move);
    layer.addEventListener("pointerup", up, { once: true });
    layer.addEventListener("pointercancel", up, { once: true });
  });
  layer.addEventListener("keydown", (e) => {
    const key = e.target.closest(selector);
    if (key && (e.key === "Enter" || e.key === " ")) {
      e.preventDefault();
      onToggle(key, null);
    }
  });
}

// Arrow-key navigation between keys (each key is a button; only one is in the Tab order).
function bindArrowNav(layer, selector) {
  layer.addEventListener("keydown", (e) => {
    const dir = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    const from = e.target.closest(selector);
    if (!dir || !from) return;
    e.preventDefault();
    const rect = (el) => {
      const r = el.getBoundingClientRect();
      return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
    };
    const a = rect(from);
    let best = null,
      bestScore = Infinity;
    for (const el of layer.querySelectorAll(selector)) {
      if (el === from) continue;
      const b = rect(el);
      const dx = b.x - a.x,
        dy = b.y - a.y;
      const along = dir[0] ? dx * dir[0] : dy * dir[1];
      if (along <= 4) continue;
      const across = dir[0] ? Math.abs(dy) : Math.abs(dx);
      const score = along + across * 2.5;
      if (score < bestScore) {
        bestScore = score;
        best = el;
      }
    }
    if (best) {
      from.tabIndex = -1;
      best.tabIndex = 0;
      best.focus();
    }
  });
}

// ------------------------------------------------------- photo with light

export function PhotoKeyboard({ keys, photo, label = t("keyboard.label"), interactive = false, onToggle }) {
  const box = bounds(keys);
  const base = h("div", {
    class: "kb-base",
    "aria-hidden": "true",
    style:
      `position:absolute;left:${pct(box.minX - 4, BOARD_W)};top:${pct(box.minY - 4, BOARD_H)};` +
      `width:${pct(box.maxX - box.minX + 8, BOARD_W)};height:${pct(box.maxY - box.minY + 8, BOARD_H)};` +
      `background:${UNLIT};border-radius:1.2%`,
  });
  const bloom = h("canvas", { class: "bloom", "aria-hidden": "true" });
  const glow = h("canvas", { class: "glow", "aria-hidden": "true" });
  const sharp = h("canvas", { class: "sharp", "aria-hidden": "true" });
  // the light stays inside the keyboard body (it does not leak past the photo edges)
  const clip = `inset(${pct(box.minY - 3, BOARD_H)} ${pct(BOARD_W - box.maxX - 1.5, BOARD_W)} ${pct(BOARD_H - box.maxY - 3, BOARD_H)} ${pct(box.minX - 3, BOARD_W)} round 1%)`;
  const light = h("div", { class: "kb-light", style: `clip-path:${clip}` }, bloom, glow, sharp);
  const img = h("img", { class: "kb-photo", src: `/assets/${photo}`, alt: "", draggable: "false", decoding: "async" });
  const root = h(
    "div",
    {
      class: "kb-frame photo",
      style: `--kb-ratio:${PHOTO_RATIO}`,
      role: interactive ? null : "img",
      "aria-label": interactive ? null : label,
    },
    base,
    light,
    img,
  );

  const nodes = new Map();
  if (interactive) {
    const layer = h("div", { class: "kb-keys", role: "group", "aria-label": label });
    keys.forEach((key, i) => {
      const node = h("button", {
        type: "button",
        class: "kb-key",
        tabindex: i === 0 ? "0" : "-1",
        "aria-label": key.label,
        "aria-pressed": "false",
        dataset: { code: key.keyCode },
        style: `left:${pct(key.x, BOARD_W)};top:${pct(key.y, BOARD_H)};width:${pct(key.w, BOARD_W)};height:${pct(key.h, BOARD_H)}`,
      });
      nodes.set(key.keyCode, node);
      layer.append(node);
    });
    bindDragSelect(layer, ".kb-key", (node, mode) =>
      onToggle?.(
        keys.find((k) => k.keyCode === Number(node.dataset.code)),
        mode,
      ),
    );
    bindArrowNav(layer, ".kb-key");
    root.append(layer);
  }

  let lastFrame = {};
  let size = { w: 0, h: 0, dpr: 1 };
  const contexts = [bloom, glow, sharp].map((c) => c.getContext("2d"));

  const paint = (frame = lastFrame) => {
    lastFrame = frame;
    const { w, dpr } = size;
    if (!w) return;
    const s = (w / BOARD_W) * dpr;
    contexts.forEach((ctx) => ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height));
    const [bctx, gctx, sctx] = contexts;
    for (const key of keys) {
      const color = frame[key.keyCode];
      const lit = color && color !== "#000000";
      sctx.fillStyle = lit ? color : UNLIT;
      sctx.fillRect(key.x * s, key.y * s, key.w * s, key.h * s);
      if (!lit) continue;
      gctx.fillStyle = color;
      gctx.fillRect((key.x - 2.5) * s, (key.y - 2.5) * s, (key.w + 5) * s, (key.h + 5) * s);
      bctx.fillStyle = color;
      bctx.fillRect((key.x - 1) * s, (key.y - 1) * s, (key.w + 2) * s, (key.h + 2) * s);
    }
  };

  new ResizeObserver(([entry]) => {
    const w = entry.contentRect.width,
      hgt = entry.contentRect.height;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    size = { w, h: hgt, dpr };
    for (const canvas of [bloom, glow, sharp]) {
      canvas.width = Math.max(1, Math.round(w * dpr));
      canvas.height = Math.max(1, Math.round(hgt * dpr));
    }
    root.style.setProperty("--kb-unit", `${w / BOARD_W}px`);
    paint();
  }).observe(root);

  root.paint = (frame) => paint(frame);
  root.setBrightness = (value) => {
    light.style.opacity = String(Math.max(0, Math.min(1, value)));
  };
  // Marks the keys that belong to the layer being edited (NGENUITY's light outline).
  root.setSelection = (isSelected, editing) => {
    root.classList.toggle("editing", Boolean(editing));
    for (const key of keys) {
      const node = nodes.get(key.keyCode);
      if (!node) continue;
      const on = Boolean(editing) && isSelected(key);
      node.classList.toggle("sel", on);
      node.setAttribute("aria-pressed", String(on));
    }
  };
  root.press = (code) => {
    const node = nodes.get(code);
    if (!node) return;
    node.classList.add("press");
    setTimeout(() => node.classList.remove("press"), 140);
  };
  return root;
}

// -------------------------------------------------------------- schematic

const LONG_LABELS = {
  41: "ESC",
  42: "BACKSPACE",
  40: "ENTER",
  43: "TAB",
  57: "CAPS",
  225: "L-SHIFT",
  229: "R-SHIFT",
  224: "L-CTRL",
  228: "R-CTRL",
  226: "L-ALT",
  230: "ALT GR",
  227: "WIN",
  101: "MENU",
  255: "FN",
  70: "PRTSC",
  71: "SCRLK",
  72: "PAUSE",
  73: "INS",
  74: "HOME",
  75: "PG UP",
  76: "DEL",
  77: "END",
  78: "PG DN",
  83: "NUM",
  88: "ENT",
};
// The space bar legend is a word, so it is translated (the others are keycap abbreviations).
const SPACE_CODE = 44;
const ARROW_ICONS = { 82: "keyUp", 81: "keyDown", 80: "keyLeft", 79: "keyRight" };
const ARROW_TEXT = { 82: "↑", 81: "↓", 80: "←", 79: "→" };

// In the schematic, each key is drawn larger than the key top in the photo (the
// Alloy Origins keys are "floating", with wide gaps), as in NGENUITY.
const CAP_GROW = 4;
const CAP_GROW_Y = 3.5;

// Font size (in layout units) so the text fits the key: measures the real text
// with the HyperX font (loaded before the first drawing).
const measure = document.createElement("canvas").getContext("2d");
export function fitFont(key, text) {
  const label = String(text || "").toUpperCase();
  if (!label) return "7.4";
  measure.font = `500 100px "RBNo3.1", "HX Inter", "Segoe UI", sans-serif`;
  const em = measure.measureText(label).width / 100 + label.length * 0.01;
  return Math.min(7.4, (key.w + CAP_GROW * 2 - 6) / em).toFixed(2);
}

export function capLabel(key) {
  if (key.keyCode === SPACE_CODE) return t("keyboard.space").toUpperCase();
  if (LONG_LABELS[key.keyCode]) return LONG_LABELS[key.keyCode];
  if (ARROW_TEXT[key.keyCode]) return ARROW_TEXT[key.keyCode];
  return String(key.short || key.label || "").toUpperCase();
}

// Default content of a schematic key (text or arrow).
export function capContent(key) {
  if (ARROW_ICONS[key.keyCode]) return h("span", { class: "cap-icon", html: icon(ARROW_ICONS[key.keyCode]) });
  return capLabel(key);
}

// Text color for a key legend lit with `color`: the LED color itself when it is legible on the
// keycap, otherwise the same color mixed toward white (dark keycaps) or black (light keycaps)
// until it reaches the WCAG AA contrast of 4.5:1. A real LED shines bright, so this is also
// closer to what the keyboard looks like.
const legibleCache = new Map();
function luminance([r, g, b]) {
  const lin = (c) => (c / 255 <= 0.03928 ? c / 255 / 12.92 : ((c / 255 + 0.055) / 1.055) ** 2.4);
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
}
const contrast = (a, b) => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};
const parseRgb = (css) =>
  css.startsWith("#") ? hexRgb(css) : (css.match(/\d+(\.\d+)?/g) || [0, 0, 0]).slice(0, 3).map(Number);
const hexRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
export function legibleColor(hex, background) {
  const cacheKey = `${hex}|${background}`;
  if (legibleCache.has(cacheKey)) return legibleCache.get(cacheKey);
  const base = hexRgb(hex);
  // The glow around the legend tints the keycap behind it (up to about 15% for the glow sizes used
  // here); 20% and a 4.6 target leave a margin over the 4.5:1 of WCAG AA.
  const bg = parseRgb(background).map((c, i) => c + (base[i] - c) * 0.2);
  const toward = luminance(bg) < 0.5 ? 255 : 0;
  let result = hex;
  for (let mix = 0; mix <= 1.0001; mix += 0.05) {
    const rgb = base.map((c) => Math.round(c + (toward - c) * mix));
    if (contrast(rgb, bg) >= 4.6) {
      result = `rgb(${rgb.join(",")})`;
      break;
    }
  }
  if (legibleCache.size > 4096) legibleCache.clear();
  legibleCache.set(cacheKey, result);
  return result;
}

// Accessible name of a drawn key. It starts with the visible legend as whole words (WCAG 2.5.3,
// label in name), so a key showing "PRTSC" is called "PRTSC, Print Screen".
export function capName(key) {
  const visible = ARROW_ICONS[key.keyCode] ? "" : capLabel(key);
  const label = String(key.label || "");
  const words = (text) =>
    text
      .toLowerCase()
      .split(/[^\p{L}\p{N}]+/u)
      .filter(Boolean);
  const shown = words(visible).join(" ");
  return !shown || ` ${words(label).join(" ")} `.includes(` ${shown} `) ? label : `${visible}, ${label}`;
}

export function SchematicKeyboard({
  keys,
  label = t("keyboard.label"),
  onSelect,
  onContext,
  decorate,
  glow = false,
  fixed = [255],
  interactive = true,
}) {
  const box = bounds(keys);
  const pad = 10;
  const W = box.maxX - box.minX + pad * 2;
  const H = box.maxY - box.minY + pad * 2;
  const root = h("div", { class: "kb-frame schematic", style: `--kb-ratio:${W / H}` });
  // A preview (interactive = false) is a picture of the keyboard: no buttons inside.
  const layer = h("div", { class: "kb-keys", role: interactive ? "group" : "img", "aria-label": label });
  root.append(h("div", { class: "kb-body", "aria-hidden": "true" }), layer);
  const nodes = new Map();
  keys.forEach((key, i) => {
    // Keys that cannot be changed (Fn) are dimmed only where keys can be chosen.
    const isFixed = interactive && fixed.includes(key.keyCode);
    const node = h(
      interactive ? "button" : "div",
      {
        type: interactive ? "button" : null,
        class: `kb-cap${isFixed ? " fixed" : ""}`,
        tabindex: interactive ? (i === 0 ? "0" : "-1") : null,
        "aria-label": interactive ? capName(key) : null,
        "aria-hidden": interactive ? null : "true",
        "aria-disabled": interactive && isFixed ? "true" : null,
        dataset: { code: key.keyCode },
        style:
          `left:${pct(key.x - box.minX + pad - CAP_GROW, W)};top:${pct(key.y - box.minY + pad - CAP_GROW_Y, H)};` +
          `width:${pct(key.w + CAP_GROW * 2, W)};height:${pct(key.h + CAP_GROW_Y * 2, H)}`,
      },
      capContent(key),
    );
    if (interactive && !isFixed) {
      node.addEventListener("click", () => onSelect?.(key));
      node.addEventListener("contextmenu", (e) => {
        e.preventDefault();
        onContext?.(key, node);
      });
    }
    node.style.setProperty("--fs", fitFont(key, capLabel(key)));
    nodes.set(key.keyCode, node);
    layer.append(node);
  });
  if (interactive) bindArrowNav(layer, ".kb-cap");

  new ResizeObserver(([entry]) => {
    root.style.setProperty("--kb-unit", `${entry.contentRect.width / W}px`);
  }).observe(root);

  root.update = () => {
    if (!decorate) return;
    for (const key of keys) decorate(key, nodes.get(key.keyCode));
  };
  root.paint = (frame) => {
    if (!glow) return;
    // The keycap color of the current theme (also valid before the keyboard is on the page).
    const background = getComputedStyle(document.documentElement).getPropertyValue("--kb-cap").trim() || "#353535";
    for (const key of keys) {
      const node = nodes.get(key.keyCode);
      const color = frame[key.keyCode];
      const lit = Boolean(color && color !== "#000000");
      node.classList.toggle("glowing", lit);
      node.style.setProperty("--c", color || "transparent");
      if (lit) node.style.setProperty("--c-text", legibleColor(color, background));
    }
  };
  root.setBrightness = () => {};
  root.setSelection = (isSelected, editing) => {
    for (const key of keys) {
      const node = nodes.get(key.keyCode);
      const on = Boolean(editing) && isSelected(key);
      node.classList.toggle("target", on);
      node.setAttribute("aria-pressed", String(on));
    }
  };
  root.press = (code) => {
    const node = nodes.get(code);
    if (!node) return;
    node.classList.add("press");
    setTimeout(() => node.classList.remove("press"), 140);
  };
  root.focusKey = (code) => nodes.get(code)?.focus();
  root.update();
  return root;
}
