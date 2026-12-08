// The interface's own components, in the style of NGENUITY 3.x. No native browser
// control is visible: each one is drawn here, with keyboard support, focus and
// ARIA roles.
import { icon } from "./icons.js";
import { t } from "./i18n.js";

let uidCounter = 0;
export const nextId = (prefix = "c") => `${prefix}-${++uidCounter}`;

export function h(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === undefined || value === null || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "style") node.style.cssText = value;
    else if (key === "text") node.textContent = value;
    else if (key === "html") node.innerHTML = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "dataset") Object.assign(node.dataset, value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : String(child));
  }
  return node;
}

export function fill(node, ...children) {
  node.replaceChildren(...children.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false));
}

export const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

// ------------------------------------------------------------------ popover

let openPopover = null;

export function closePopover() {
  if (!openPopover) return;
  const { panel, anchor, onClose } = openPopover;
  openPopover = null;
  // The panel fades out before it is removed. Meanwhile it is no longer part of the page for screen
  // readers, the keyboard or the pointer, so a list opened right after never meets its predecessor.
  panel.inert = true;
  panel.setAttribute("aria-hidden", "true");
  panel.classList.remove("open");
  setTimeout(() => panel.remove(), 160);
  anchor?.setAttribute("aria-expanded", "false");
  onClose?.();
}

export function popover(anchor, content, { onClose, className = "", focus = true, align = "start" } = {}) {
  closePopover();
  const panel = h("div", { class: `popover ${className}` }, content);
  document.body.append(panel);
  const place = () => {
    const r = anchor.getBoundingClientRect();
    const pw = panel.offsetWidth,
      ph = panel.offsetHeight;
    const left = clamp(align === "end" ? r.right - pw : r.left, 8, innerWidth - pw - 8);
    let top = r.bottom + 6;
    if (top + ph > innerHeight - 8 && r.top - ph - 6 > 8) top = r.top - ph - 6;
    panel.style.left = `${left}px`;
    panel.style.top = `${clamp(top, 8, Math.max(8, innerHeight - ph - 8))}px`;
    panel.style.setProperty("--anchor-width", `${r.width}px`);
  };
  place();
  requestAnimationFrame(() => panel.classList.add("open"));
  anchor.setAttribute("aria-expanded", "true");
  openPopover = { panel, anchor, onClose, place };
  if (focus)
    (
      panel.querySelector("[data-autofocus]") || panel.querySelector("button:not([disabled]), [tabindex='0'], input")
    )?.focus();
  return panel;
}

document.addEventListener(
  "pointerdown",
  (e) => {
    if (openPopover && !openPopover.panel.contains(e.target) && !openPopover.anchor.contains(e.target)) closePopover();
  },
  true,
);
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && openPopover) {
    const anchor = openPopover.anchor;
    closePopover();
    anchor?.focus();
    e.stopPropagation();
  }
});
addEventListener("resize", () => openPopover?.place());
addEventListener("scroll", () => openPopover?.place(), true);

// ------------------------------------------------------------------ select

export function Select({ options, value, onChange, label, className = "", placeholder = null, disabled = false }) {
  const id = nextId("sel");
  const button = h("button", {
    type: "button",
    class: `select ${className}`,
    "aria-haspopup": "listbox",
    "aria-expanded": "false",
    id,
    "aria-label": label,
    disabled,
  });
  const state = { value };
  const render = () => {
    const current = options.find((o) => String(o.value) === String(state.value));
    // "Label: value", so the name contains the visible value (WCAG 2.5.3) and says what it is.
    if (label) button.setAttribute("aria-label", current ? `${label}: ${current.label}` : label);
    fill(
      button,
      current?.icon ? h("span", { class: "select-icon", html: current.icon }) : null,
      h("span", { class: "select-value", text: current?.label ?? placeholder ?? t("ui.choose") }),
      h("span", { class: "select-chevron", html: icon("chevron") }),
    );
  };
  const open = () => {
    const list = h("div", { class: "listbox", role: "listbox", tabindex: "-1", "aria-labelledby": id });
    let group = null;
    const items = [];
    options.forEach((o) => {
      if (o.group && o.group !== group) {
        group = o.group;
        list.append(h("div", { class: "listbox-group", role: "presentation", text: group }));
      }
      const item = h(
        "div",
        {
          class: "option",
          role: "option",
          tabindex: "-1",
          "aria-selected": String(String(o.value) === String(state.value)),
          onclick: () => choose(o.value),
        },
        o.icon ? h("span", { class: "select-icon", html: o.icon }) : null,
        h("span", { text: o.label }),
        h("span", { class: "option-check", html: icon("check") }),
      );
      item.dataset.value = o.value;
      items.push(item);
      list.append(item);
    });
    let active = Math.max(
      0,
      items.findIndex((i) => i.getAttribute("aria-selected") === "true"),
    );
    let typed = "",
      typedAt = 0;
    const focusItem = (n) => {
      active = clamp(n, 0, items.length - 1);
      items[active].focus();
      items[active].scrollIntoView({ block: "nearest" });
    };
    list.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        focusItem(active + 1);
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        focusItem(active - 1);
      } else if (e.key === "Home") {
        e.preventDefault();
        focusItem(0);
      } else if (e.key === "End") {
        e.preventDefault();
        focusItem(items.length - 1);
      } else if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        choose(items[active].dataset.value);
      } else if (e.key === "Tab") closePopover();
      else if (e.key.length === 1) {
        typed = performance.now() - typedAt > 700 ? e.key.toLowerCase() : typed + e.key.toLowerCase();
        typedAt = performance.now();
        const hit = items.findIndex((i) => i.textContent.toLowerCase().startsWith(typed));
        if (hit >= 0) focusItem(hit);
      }
    });
    popover(button, list, { className: "popover-list", focus: false });
    focusItem(active);
  };
  const choose = (raw) => {
    const option = options.find((o) => String(o.value) === String(raw));
    closePopover();
    button.focus();
    if (!option || String(option.value) === String(state.value)) return;
    state.value = option.value;
    render();
    onChange?.(option.value);
  };
  button.addEventListener("click", () => (button.getAttribute("aria-expanded") === "true" ? closePopover() : open()));
  button.addEventListener("keydown", (e) => {
    if (["ArrowDown", "ArrowUp"].includes(e.key)) {
      e.preventDefault();
      open();
    }
  });
  render();
  button.setValue = (v) => {
    state.value = v;
    render();
  };
  return button;
}

// ------------------------------------------------------------------ slider

export function Slider({
  min = 0,
  max = 100,
  step = 1,
  value = 0,
  label,
  format = (v) => v,
  onInput,
  onChange,
  className = "",
  vertical = false,
  band = null,
  thumbColor = null,
}) {
  const thumb = h("div", {
    class: "slider-thumb",
    role: "slider",
    tabindex: "0",
    "aria-label": label,
    "aria-valuemin": min,
    "aria-valuemax": max,
    "aria-orientation": vertical ? "vertical" : "horizontal",
  });
  const bubble = h("div", { class: "slider-bubble" });
  const track = h("div", { class: "slider-track" }, thumb, bubble);
  const root = h(
    "div",
    { class: `slider ${vertical ? "vertical " : ""}${band ? "color-slider " : ""}${className}` },
    track,
  );
  let current = value;
  const decimals = (String(step).split(".")[1] || "").length;
  const snap = (v) => Number((Math.round((clamp(v, min, max) - min) / step) * step + min).toFixed(decimals));
  const paint = () => {
    const pct = max === min ? 0 : ((current - min) / (max - min)) * 100;
    root.style.setProperty("--pct", `${pct}%`);
    thumb.setAttribute("aria-valuenow", current);
    thumb.setAttribute("aria-valuetext", String(format(current)));
    bubble.textContent = format(current);
  };
  const set = (v, commit) => {
    const next = snap(v);
    if (next !== current) {
      current = next;
      paint();
      onInput?.(current);
    }
    if (commit) onChange?.(current);
  };
  const fromPointer = (e) => {
    const r = track.getBoundingClientRect();
    const ratio = vertical ? (r.bottom - e.clientY) / r.height : (e.clientX - r.left) / r.width;
    return min + ratio * (max - min);
  };
  track.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    e.preventDefault();
    track.setPointerCapture(e.pointerId);
    root.classList.add("dragging");
    thumb.focus();
    set(fromPointer(e), false);
    const move = (ev) => set(fromPointer(ev), false);
    const up = () => {
      root.classList.remove("dragging");
      track.removeEventListener("pointermove", move);
      onChange?.(current);
    };
    track.addEventListener("pointermove", move);
    track.addEventListener("pointerup", up, { once: true });
    track.addEventListener("pointercancel", up, { once: true });
  });
  thumb.addEventListener("keydown", (e) => {
    const big = Math.max(step, (max - min) / 10);
    const delta = { ArrowRight: step, ArrowUp: step, ArrowLeft: -step, ArrowDown: -step, PageUp: big, PageDown: -big }[
      e.key
    ];
    if (delta !== undefined) {
      e.preventDefault();
      set(current + delta, true);
    } else if (e.key === "Home") {
      e.preventDefault();
      set(min, true);
    } else if (e.key === "End") {
      e.preventDefault();
      set(max, true);
    }
  });
  if (band) root.style.setProperty("--band", band);
  if (thumbColor) root.style.setProperty("--thumb", thumbColor);
  paint();
  root.setValue = (v) => {
    current = snap(v);
    paint();
  };
  root.setBand = (b, t) => {
    root.style.setProperty("--band", b);
    if (t) root.style.setProperty("--thumb", t);
  };
  return root;
}

// Title + value + slider, like SPEED / Opacity in NGENUITY.
export function ParamSlider({
  title,
  upper = true,
  value,
  min,
  max,
  step = 1,
  format = (v) => String(v),
  onInput,
  onChange,
}) {
  const out = h("span", { class: "param-value", text: format(value) });
  return h(
    "div",
    { class: "param" },
    h("div", { class: "param-head" }, h("span", { class: `param-title${upper ? " upper" : ""}`, text: title }), out),
    Slider({
      label: title,
      min,
      max,
      step,
      value,
      format,
      onInput: (v) => {
        out.textContent = format(v);
        onInput?.(v);
      },
      onChange,
    }),
  );
}

// --------------------------------------------------------- switch/checkbox

export function Switch({ checked = false, label, onChange, description, compact = false, disabled = false }) {
  const button = h(
    "button",
    {
      type: "button",
      class: `switch${compact ? " compact" : ""}`,
      role: "switch",
      "aria-checked": String(Boolean(checked)),
      "aria-label": compact ? label : null,
      disabled,
    },
    h("span", { class: "switch-track" }, h("span", { class: "switch-knob" })),
    h(
      "span",
      { class: "switch-text" },
      h("span", { class: "switch-label", text: label }),
      description ? h("span", { class: "switch-desc", text: description }) : null,
    ),
  );
  button.addEventListener("click", () => {
    const next = button.getAttribute("aria-checked") !== "true";
    button.setAttribute("aria-checked", String(next));
    onChange?.(next);
  });
  button.setChecked = (v) => button.setAttribute("aria-checked", String(Boolean(v)));
  return button;
}

export function Checkbox({ checked = false, label, onChange }) {
  const button = h(
    "button",
    { type: "button", class: "checkbox", role: "checkbox", "aria-checked": String(Boolean(checked)) },
    h("span", {
      class: "checkbox-box",
      html: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
    }),
    h("span", { text: label }),
  );
  button.addEventListener("click", () => {
    const next = button.getAttribute("aria-checked") !== "true";
    button.setAttribute("aria-checked", String(next));
    onChange?.(next);
  });
  return button;
}

// Option group (radio). className "pill-group" gives the look of the top pill.
export function Segmented({ options, value, onChange, label, className = "segmented", itemClass = "" }) {
  const group = h("div", { class: className, role: "radiogroup", "aria-label": label });
  const buttons = options.map((o) =>
    h(
      "button",
      {
        type: "button",
        role: "radio",
        class: itemClass,
        "aria-checked": String(o.value === value),
        tabindex: o.value === value ? "0" : "-1",
        title: o.title || null,
        "aria-label": o.title || o.label,
        disabled: o.disabled,
        onclick: () => select(o.value, true),
      },
      o.icon ? h("span", { html: o.icon }) : null,
      o.dot ? h("span", { class: "live-dot" }) : null,
      o.text !== false ? h("span", { text: o.label }) : null,
    ),
  );
  const select = (v, notify) => {
    buttons.forEach((b, i) => {
      const on = options[i].value === v;
      b.setAttribute("aria-checked", String(on));
      b.tabIndex = on ? 0 : -1;
    });
    if (notify) onChange?.(v);
  };
  group.addEventListener("keydown", (e) => {
    const delta = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (!delta) return;
    e.preventDefault();
    const enabled = buttons.filter((b) => !b.disabled);
    const index = enabled.indexOf(document.activeElement);
    const next = enabled[(index + delta + enabled.length) % enabled.length];
    next.focus();
    select(options[buttons.indexOf(next)].value, true);
  });
  group.append(...buttons);
  select(value, false);
  return group;
}

// ------------------------------------------------------------------ fields

export function Field(label, control, hint) {
  return h(
    "div",
    { class: "field" },
    h("span", { class: "field-label", text: label }),
    control,
    hint ? h("span", { class: "field-hint", text: hint }) : null,
  );
}

export function TextInput({
  value = "",
  label,
  placeholder = "",
  maxlength = 200,
  onChange,
  onEnter,
  onInput,
  type = "text",
  inputmode,
  enterkeyhint,
}) {
  const input = h("input", {
    class: "text-input",
    type,
    value,
    placeholder,
    maxlength,
    "aria-label": label,
    spellcheck: "false",
    autocomplete: "off",
    inputmode,
    enterkeyhint,
  });
  input.addEventListener("change", () => onChange?.(input.value));
  input.addEventListener("input", () => onInput?.(input.value));
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      onEnter?.(input.value);
    }
  });
  return input;
}

export function SearchInput({ value = "", label, placeholder, onInput }) {
  const input = TextInput({ value, label, placeholder, onInput, type: "search", enterkeyhint: "search" });
  return h("div", { class: "search" }, h("span", { html: icon("search") }), input);
}

// Number with arrows, like NGENUITY's NumericUpDown.
export function Stepper({ value = 0, min = 0, max = 100, step = 1, label, suffix = "", onChange }) {
  let current = value;
  const input = h("input", {
    class: "stepper-input",
    inputmode: "numeric",
    value: String(current),
    "aria-label": label,
    autocomplete: "off",
  });
  const commit = (v) => {
    const next = clamp(Math.round(Number(v) / step) * step || 0, min, max);
    current = next;
    input.value = String(next);
    onChange?.(next);
  };
  input.addEventListener("change", () => commit(input.value));
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowUp") {
      e.preventDefault();
      commit(current + step);
    }
    if (e.key === "ArrowDown") {
      e.preventDefault();
      commit(current - step);
    }
  });
  const arrow = (dir) =>
    `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${dir === "up" ? "M6 15l6-6 6 6" : "M6 9l6 6 6-6"}"/></svg>`;
  const root = h(
    "div",
    { class: "stepper" },
    input,
    suffix ? h("span", { class: "stepper-suffix", text: suffix }) : null,
    h(
      "span",
      { class: "stepper-btns" },
      h("button", {
        type: "button",
        class: "stepper-btn",
        tabindex: "-1",
        "aria-label": t("ui.increase", { label }),
        onclick: () => commit(current + step),
        html: arrow("up"),
      }),
      h("button", {
        type: "button",
        class: "stepper-btn",
        tabindex: "-1",
        "aria-label": t("ui.decrease", { label }),
        onclick: () => commit(current - step),
        html: arrow("down"),
      }),
    ),
  );
  root.setValue = (v) => {
    current = v;
    input.value = String(v);
  };
  return root;
}

// Angle dial (DIRECTION ANGLE): drag around it or use the arrow keys.
export function AngleDial({ value = 0, label, onChange }) {
  let current = ((Math.round(value) % 360) + 360) % 360;
  const dial = h("button", {
    type: "button",
    class: "dial",
    role: "slider",
    "aria-label": label,
    "aria-valuemin": 0,
    "aria-valuemax": 359,
  });
  const stepper = Stepper({ value: current, min: 0, max: 359, label, onChange: (v) => set(v, true) });
  const paint = () => {
    dial.style.setProperty("--deg", current);
    dial.setAttribute("aria-valuenow", current);
    stepper.setValue(current);
  };
  const set = (v, commit) => {
    current = ((Math.round(v) % 360) + 360) % 360;
    paint();
    if (commit) onChange?.(current);
  };
  const fromPointer = (e) => {
    const r = dial.getBoundingClientRect();
    const dx = e.clientX - (r.left + r.width / 2);
    const dy = r.top + r.height / 2 - e.clientY;
    return (Math.atan2(dy, dx) * 180) / Math.PI;
  };
  dial.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    dial.setPointerCapture(e.pointerId);
    set(fromPointer(e), false);
    const move = (ev) => set(fromPointer(ev), false);
    dial.addEventListener("pointermove", move);
    dial.addEventListener(
      "pointerup",
      () => {
        dial.removeEventListener("pointermove", move);
        onChange?.(current);
      },
      { once: true },
    );
  });
  dial.addEventListener("keydown", (e) => {
    const d = { ArrowRight: -5, ArrowDown: -5, ArrowLeft: 5, ArrowUp: 5 }[e.key];
    if (d) {
      e.preventDefault();
      set(current + d, true);
    }
  });
  paint();
  return h("div", { class: "angle-row" }, dial, stepper);
}

const ARROWS = {
  up: "M12 19V5M6 11l6-6 6 6",
  down: "M12 5v14M6 13l6 6 6-6",
  left: "M19 12H5M11 6l-6 6 6 6",
  right: "M5 12h14M13 6l6 6-6 6",
};
// Directions are named when the picker is drawn (the language can change at any time).
const DIR_KEYS = {
  up: "ui.directionUp",
  down: "ui.directionDown",
  left: "ui.directionLeft",
  right: "ui.directionRight",
};

export function DirectionPicker({ options, value, label, onChange }) {
  return Segmented({
    label,
    value,
    className: "dir-group",
    itemClass: "dir-btn",
    onChange,
    options: options.map((o) => ({
      value: o,
      label: DIR_KEYS[o] ? t(DIR_KEYS[o]) : o,
      text: false,
      icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${ARROWS[o] ?? ARROWS.right}"/></svg>`,
    })),
  });
}

// A list row in NGENUITY's style: the item (a button) and, beside it, the "⋮" button.
// They are two sibling buttons, not one inside the other, for screen readers.
export function ListRow({
  label,
  leading = null,
  trailing = null,
  selected = false,
  dim = false,
  onSelect,
  onDoubleClick,
  onMore,
  moreLabel,
}) {
  const main = h(
    "button",
    {
      type: "button",
      class: "item-main",
      "aria-current": selected ? "true" : null,
      onclick: onSelect,
      ondblclick: onDoubleClick,
    },
    leading,
    h("span", { class: "item-label", text: label }),
    trailing,
  );
  const more = onMore
    ? h("button", {
        type: "button",
        class: "more",
        "aria-label": moreLabel,
        "aria-haspopup": "menu",
        html: icon("more"),
      })
    : null;
  more?.addEventListener("click", (e) => {
    e.stopPropagation();
    onMore(more);
  });
  return h("div", { class: `item${selected ? " selected" : ""}${dim ? " dim" : ""}` }, main, more);
}

export function Button(label, { icon: iconName, kind = "", onClick, title, disabled } = {}) {
  return h(
    "button",
    {
      type: "button",
      class: `btn ${kind}`,
      onclick: onClick,
      title,
      "aria-label": title && !label ? title : null,
      disabled,
    },
    iconName ? h("span", { class: "btn-icon", html: icon(iconName) }) : null,
    label ? h("span", { text: label }) : null,
  );
}

export function IconButton(iconName, title, onClick, kind = "") {
  return h("button", {
    type: "button",
    class: `icon-btn ${kind}`,
    title,
    "aria-label": title,
    onclick: onClick,
    html: icon(iconName),
  });
}

// ------------------------------------------------------------------ colors

export function hexToRgb(hex) {
  const n = parseInt(String(hex).replace("#", ""), 16) || 0;
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
export function rgbToHex([r, g, b]) {
  return `#${[r, g, b].map((c) => clamp(Math.round(c), 0, 255).toString(16).padStart(2, "0")).join("")}`;
}
export function rgbToHsl([r, g, b]) {
  r /= 255;
  g /= 255;
  b /= 255;
  const max = Math.max(r, g, b),
    min = Math.min(r, g, b),
    d = max - min;
  const l = (max + min) / 2;
  let hh = 0,
    s = 0;
  if (d) {
    s = d / (1 - Math.abs(2 * l - 1));
    hh = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  }
  return [(hh * 60 + 360) % 360, s, l];
}
export function hslToRgb([hh, s, l]) {
  const a = s * Math.min(l, 1 - l);
  const f = (n) => {
    const k = (n + hh / 30) % 12;
    return l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1));
  };
  return [f(0) * 255, f(8) * 255, f(4) * 255];
}
const hsl = (hh, s, l) => rgbToHex(hslToRgb([hh, s, l]));

// NGENUITY's palette (the dots under the color picker).
export const PALETTE = [
  "#ff1010",
  "#ff7a14",
  "#ffc21a",
  "#5fd11e",
  "#35d3a6",
  "#2fb6f2",
  "#1e87ff",
  "#6a4dff",
  "#b232f0",
];
const CUSTOM_KEY = "hx-custom-colors";
const customColors = () => {
  try {
    return JSON.parse(localStorage.getItem(CUSTOM_KEY)) || [];
  } catch {
    return [];
  }
};

// Built-in color picker: hue, saturation and lightness + palette + hexadecimal.
export function ColorPanel({ value, onChange }) {
  let [hue, sat, lig] = rgbToHsl(hexToRgb(value || "#ff0000"));
  const root = h("div", { class: "color-body" });
  const current = () => hsl(hue, sat, lig);
  const sliders = {
    hue: Slider({
      label: t("ui.hue"),
      min: 0,
      max: 360,
      step: 1,
      value: Math.round(hue),
      band: "linear-gradient(90deg,#f00,#ff0 17%,#0f0 33%,#0ff 50%,#00f 67%,#f0f 83%,#f00)",
      onInput: (v) => {
        hue = v;
        changed();
      },
    }),
    sat: Slider({
      label: t("ui.saturation"),
      min: 0,
      max: 100,
      step: 1,
      value: Math.round(sat * 100),
      format: (v) => `${v}%`,
      onInput: (v) => {
        sat = v / 100;
        changed();
      },
    }),
    lig: Slider({
      label: t("ui.lightness"),
      min: 0,
      max: 100,
      step: 1,
      value: Math.round(lig * 100),
      format: (v) => `${v}%`,
      onInput: (v) => {
        lig = v / 100;
        changed();
      },
    }),
  };
  Object.values(sliders).forEach((s) => s.classList.add("color-slider"));
  const preview = h("span", { class: "preview" });
  const hex = h("input", {
    class: "text-input",
    maxlength: 7,
    "aria-label": t("ui.hexColor"),
    spellcheck: "false",
    autocomplete: "off",
  });
  hex.addEventListener("change", () => {
    const raw = hex.value.startsWith("#") ? hex.value : `#${hex.value}`;
    if (/^#[0-9a-f]{6}$/i.test(raw)) setColor(raw.toLowerCase(), true);
    else hex.value = current();
  });
  const paletteBox = h("div", { class: "palette" });
  const paint = () => {
    const color = current();
    sliders.hue.setBand("linear-gradient(90deg,#f00,#ff0 17%,#0f0 33%,#0ff 50%,#00f 67%,#f0f 83%,#f00)", color);
    sliders.sat.setBand(`linear-gradient(90deg, ${hsl(hue, 0, lig)}, ${hsl(hue, 1, lig)})`, color);
    sliders.lig.setBand(`linear-gradient(90deg, #000, ${hsl(hue, sat, 0.5)}, #fff)`, color);
    preview.style.setProperty("--c", color);
    if (document.activeElement !== hex) hex.value = color;
    paletteBox
      .querySelectorAll(".swatch-dot")
      .forEach((d) => d.setAttribute("aria-pressed", String(d.dataset.c === color)));
  };
  const changed = () => {
    paint();
    onChange?.(current());
  };
  const setColor = (color, notify) => {
    [hue, sat, lig] = rgbToHsl(hexToRgb(color));
    sliders.hue.setValue(Math.round(hue));
    sliders.sat.setValue(Math.round(sat * 100));
    sliders.lig.setValue(Math.round(lig * 100));
    paint();
    if (notify) onChange?.(current());
  };
  const renderPalette = () => {
    const colors = [...PALETTE, ...customColors()];
    fill(
      paletteBox,
      colors.map((c) =>
        h("button", {
          type: "button",
          class: "swatch-dot",
          style: `--c:${c}`,
          "aria-label": t("ui.colorValue", { color: c }),
          dataset: { c },
          onclick: () => setColor(c, true),
        }),
      ),
      h("button", {
        type: "button",
        class: "swatch-add",
        title: t("ui.saveColor"),
        "aria-label": t("ui.saveColor"),
        html: icon("add"),
        onclick: () => {
          const list = customColors().filter((c) => c !== current());
          list.push(current());
          localStorage.setItem(CUSTOM_KEY, JSON.stringify(list.slice(-10)));
          renderPalette();
          paint();
        },
      }),
    );
  };
  renderPalette();
  root.append(
    h("div", { class: "hsv" }, sliders.hue, sliders.sat, sliders.lig, h("div", { class: "hex-row" }, preview, hex)),
    paletteBox,
  );
  paint();
  root.setColor = (c) => setColor(c, false);
  return root;
}

export function openColorPicker(anchor, hex, onChange) {
  popover(
    anchor,
    h(
      "div",
      { class: "color-popover", style: "padding:14px;width:min(360px,calc(100vw - 32px))" },
      ColorPanel({ value: hex, onChange }),
    ),
    { className: "popover-color" },
  );
}

export function ColorSwatch({ value, label, onChange }) {
  let current = value;
  const button = h("button", {
    type: "button",
    class: "color-pill",
    "aria-label": `${label}: ${current}`,
    "aria-haspopup": "dialog",
    style: `--c:${current};width:44px`,
  });
  button.addEventListener("click", () =>
    openColorPicker(button, current, (c) => {
      current = c;
      button.style.setProperty("--c", c);
      button.setAttribute("aria-label", `${label}: ${c}`);
      onChange?.(c);
    }),
  );
  return button;
}

export const GRADIENT_PRESETS = [
  ["#ff0000", "#ff8000", "#ffff00", "#00ff00", "#00c8ff", "#3c3cff", "#c400ff"],
  ["#ff2a6d", "#ffb020"],
  ["#00c6ff", "#7a00ff"],
  ["#00ff9c", "#00b3ff"],
  ["#ff1f3d", "#2a00ff"],
  ["#0a84ff", "#3ad1c4", "#ffffff"],
];

// Color editor of an effect (ColorItem): one color, two colors or a gradient.
export function ColorItemEditor({
  value,
  allowedTypes = ["solid", "two_solid", "gradient"],
  allowRandom = true,
  onChange,
}) {
  const item = structuredClone(value);
  let selected = 0;
  const root = h("div", { class: "color-editor" });
  const emit = () => onChange(structuredClone(item));
  const sorted = () => [...item.stops].sort((a, b) => a.position - b.position);
  const gradientCss = () => {
    const stops = sorted();
    if (stops.length === 1) return stops[0].color;
    return `linear-gradient(90deg, ${stops.map((s) => `${s.color} ${s.position * 100}%`).join(", ")})`;
  };
  const panelFor = (refresh) =>
    ColorPanel({
      value: item.stops[selected]?.color,
      onChange: (c) => {
        item.stops[selected].color = c;
        emit();
        refresh();
      },
    });

  const typePicker = () =>
    allowedTypes.length > 1
      ? Segmented({
          label: t("ui.colorType"),
          value: item.type,
          options: allowedTypes.map((type) => ({
            value: type,
            label: t({ solid: "ui.oneColor", two_solid: "ui.twoColors", gradient: "ui.gradient" }[type]),
          })),
          onChange: (type) => {
            item.type = type;
            const want = type === "solid" ? 1 : 2;
            while (item.stops.length < want) item.stops.push({ color: "#0080ff", position: 1 });
            if (type !== "gradient") item.stops = item.stops.slice(0, want);
            item.stops.forEach((s, i) => {
              s.position = item.stops.length > 1 ? Number((i / (item.stops.length - 1)).toFixed(3)) : 0;
            });
            if (type === "gradient") item.random = false;
            selected = 0;
            emit();
            render();
          },
        })
      : null;

  const solidEditor = () => {
    const pills = item.stops.map((stop, index) =>
      h("button", {
        type: "button",
        class: "color-pill",
        style: `--c:${stop.color}`,
        "aria-pressed": String(index === selected),
        "aria-label": t("ui.colorStop", { index: index + 1, color: stop.color }),
        onclick: () => {
          selected = index;
          render();
        },
      }),
    );
    const randomBtn = allowRandom
      ? h("button", {
          type: "button",
          class: "btn randomize",
          "aria-pressed": String(Boolean(item.random)),
          text: t("ui.randomize"),
          title: t("ui.randomizeHint"),
          onclick: () => {
            item.random = !item.random;
            emit();
            render();
          },
        })
      : null;
    const refresh = () => pills.forEach((p, i) => p.style.setProperty("--c", item.stops[i].color));
    return [h("div", { class: "color-tabs" }, pills, randomBtn), panelFor(refresh)];
  };

  const gradientEditor = () => {
    const bar = h("div", {
      class: "gradient-bar",
      style: `--g:${gradientCss()}`,
      title: t("ui.gradientBarHint"),
    });
    const handles = item.stops.map((stop, index) => {
      const handle = h("button", {
        type: "button",
        class: `gradient-stop${index === selected ? " selected" : ""}`,
        style: `left:${stop.position * 100}%;--c:${stop.color}`,
        "aria-label": `Cor ${index + 1} em ${Math.round(stop.position * 100)}%`,
      });
      handle.addEventListener("pointerdown", (e) => {
        e.stopPropagation();
        e.preventDefault();
        selected = index;
        handle.setPointerCapture(e.pointerId);
        const r = bar.getBoundingClientRect();
        let moved = false;
        const move = (ev) => {
          moved = true;
          stop.position = Number(clamp((ev.clientX - r.left) / r.width, 0, 1).toFixed(3));
          handle.style.left = `${stop.position * 100}%`;
          bar.style.setProperty("--g", gradientCss());
        };
        handle.addEventListener("pointermove", move);
        handle.addEventListener(
          "pointerup",
          () => {
            handle.removeEventListener("pointermove", move);
            if (moved) emit();
            render();
            root.querySelectorAll(".gradient-stop")[index]?.focus();
          },
          { once: true },
        );
      });
      handle.addEventListener("keydown", (e) => {
        const d = { ArrowRight: 0.01, ArrowLeft: -0.01 }[e.key];
        if (d) {
          e.preventDefault();
          stop.position = Number(clamp(stop.position + d, 0, 1).toFixed(3));
          emit();
          render();
          root.querySelectorAll(".gradient-stop")[index]?.focus();
        }
        if ((e.key === "Delete" || e.key === "Backspace") && item.stops.length > 2) {
          item.stops.splice(index, 1);
          selected = 0;
          emit();
          render();
        }
      });
      return handle;
    });
    bar.append(...handles);
    bar.addEventListener("pointerdown", (e) => {
      if (e.target !== bar) return;
      const r = bar.getBoundingClientRect();
      const position = Number(clamp((e.clientX - r.left) / r.width, 0, 1).toFixed(3));
      item.stops.push({ color: item.stops[selected]?.color ?? "#ffffff", position });
      selected = item.stops.length - 1;
      emit();
      render();
    });
    const css = (colors) => `linear-gradient(90deg, ${colors.join(", ")})`;
    const current = item.stops.map((s) => s.color).join();
    const presets = h(
      "div",
      { class: "gradient-presets" },
      GRADIENT_PRESETS.map((colors) =>
        h("button", {
          type: "button",
          class: "gradient-preset",
          "aria-label": t("ui.applyGradientPreset"),
          style: `--g:${css(colors)}`,
          "aria-pressed": String(colors.join() === current),
          onclick: () => {
            item.stops = colors.map((c, i) => ({ color: c, position: Number((i / (colors.length - 1)).toFixed(3)) }));
            selected = 0;
            emit();
            render();
          },
        }),
      ),
      IconButton(
        "add",
        t("ui.addGradientColor"),
        () => {
          const stops = sorted();
          let best = { gap: -1, at: 0.5 };
          for (let i = 0; i < stops.length - 1; i++) {
            const gap = stops[i + 1].position - stops[i].position;
            if (gap > best.gap) best = { gap, at: stops[i].position + gap / 2 };
          }
          item.stops.push({ color: "#ffffff", position: Number(best.at.toFixed(3)) });
          selected = item.stops.length - 1;
          emit();
          render();
        },
        "ghost",
      ),
      item.stops.length > 2
        ? IconButton(
            "delete",
            t("ui.removeSelectedColor"),
            () => {
              item.stops.splice(selected, 1);
              selected = 0;
              emit();
              render();
            },
            "ghost danger",
          )
        : null,
    );
    const refresh = () => {
      bar.style.setProperty("--g", gradientCss());
      handles.forEach((el, i) => el.style.setProperty("--c", item.stops[i].color));
    };
    return [h("div", { class: "gradient-editor" }, bar, presets), panelFor(refresh)];
  };

  const render = () => {
    selected = clamp(selected, 0, item.stops.length - 1);
    fill(root, typePicker(), item.type === "gradient" ? gradientEditor() : solidEditor());
  };
  render();
  return root;
}

// ----------------------------------------------------------------- dialogs

function trapFocus(container, e) {
  if (e.key !== "Tab") return;
  const focusables = [...container.querySelectorAll("button:not([disabled]), input, [tabindex='0']")].filter(
    (el) => el.offsetParent !== null,
  );
  if (!focusables.length) return;
  const first = focusables[0],
    last = focusables.at(-1);
  if (e.shiftKey && document.activeElement === first) {
    e.preventDefault();
    last.focus();
  } else if (!e.shiftKey && document.activeElement === last) {
    e.preventDefault();
    first.focus();
  }
}

export function modal(title, body, actions) {
  return new Promise((resolve) => {
    const previous = document.activeElement;
    const titleId = nextId("dlg");
    const close = (result) => {
      document.removeEventListener("hx-close-dialogs", closeAll);
      backdrop.classList.remove("open");
      setTimeout(() => backdrop.remove(), 200);
      previous?.focus?.();
      resolve(result);
    };
    const closeAll = () => close(null);
    document.addEventListener("hx-close-dialogs", closeAll);
    const dialog = h(
      "div",
      { class: "dialog", role: "dialog", "aria-modal": "true", "aria-labelledby": titleId },
      h("h2", { id: titleId, text: title }),
      body,
      h("div", { class: "dialog-actions" }, actions(close)),
    );
    const backdrop = h(
      "div",
      {
        class: "dialog-backdrop",
        onclick: (e) => {
          if (e.target === backdrop) close(null);
        },
      },
      dialog,
    );
    backdrop.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !openPopover) {
        e.stopPropagation();
        close(null);
      }
      trapFocus(dialog, e);
    });
    document.body.append(backdrop);
    requestAnimationFrame(() => backdrop.classList.add("open"));
    (dialog.querySelector("input") || dialog.querySelector(".btn.primary") || dialog.querySelector("button")).focus();
  });
}

// Large window with navigation on the left (Settings, Presets).
// `label` may be a function, so the name follows a change of language while the window is open.
// `refreshOn`: document events that redraw the window (e.g. presets changed elsewhere).
export function windowDialog({ label, build, refreshOn = [] }) {
  const previous = document.activeElement;
  const nameOf = () => (typeof label === "function" ? label() : label);
  const box = h("div", { class: "window", role: "dialog", "aria-modal": "true", "aria-label": nameOf() });
  const backdrop = h(
    "div",
    {
      class: "dialog-backdrop",
      onclick: (e) => {
        if (e.target === backdrop) close();
      },
    },
    box,
  );
  const close = () => {
    document.removeEventListener("hx-close-dialogs", close);
    for (const name of ["ngl-language-changed", ...refreshOn]) document.removeEventListener(name, render);
    backdrop.classList.remove("open");
    setTimeout(() => backdrop.remove(), 200);
    previous?.focus?.();
  };
  document.addEventListener("hx-close-dialogs", close);
  backdrop.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !openPopover && !document.querySelector(".dialog")) {
      e.stopPropagation();
      close();
    }
    trapFocus(box, e);
  });
  const render = () => {
    // A list or menu opened from the content being replaced would be left pointing at nothing.
    if (openPopover && box.contains(openPopover.anchor)) closePopover();
    const keep =
      document.activeElement && box.contains(document.activeElement) ? document.activeElement.dataset.focusKey : null;
    box.setAttribute("aria-label", nameOf());
    fill(box, build({ close, render }), IconButton("close", t("common.close"), close, "ghost window-close"));
    if (keep) box.querySelector(`[data-focus-key="${keep}"]`)?.focus();
  };
  render();
  // Redrawn in the new language when the user changes it (Settings stays open).
  for (const name of ["ngl-language-changed", ...refreshOn]) document.addEventListener(name, render);
  document.body.append(backdrop);
  requestAnimationFrame(() => backdrop.classList.add("open"));
  (box.querySelector("[data-autofocus]") || box.querySelector("button"))?.focus();
  return { close, render, box };
}

// Closes open dialogs and windows (e.g. when the page changes through the address bar).
export function closeDialogs() {
  closePopover();
  document.dispatchEvent(new Event("hx-close-dialogs"));
}

// A danger dialog has no primary button, so the focus starts on the safe choice (cancel).
export function confirmDialog(title, message, { confirm = null, cancel = null, danger = false, icon = null } = {}) {
  return modal(title, h("p", { class: "dialog-text", text: message }), (close) => [
    Button(cancel ?? t("common.cancel"), { icon: "cancel", onClick: () => close(false) }),
    Button(confirm ?? t("common.confirm"), {
      icon: icon ?? (danger ? "delete" : "confirm"),
      kind: danger ? "danger" : "primary",
      onClick: () => close(true),
    }),
  ]).then(Boolean);
}

export function promptDialog(title, label, value = "") {
  const input = TextInput({ value, label, maxlength: 80, enterkeyhint: "done" });
  const body = Field(label, input);
  return modal(title, body, (close) => {
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && input.value.trim()) close(input.value.trim());
    });
    return [
      Button(t("common.cancel"), { icon: "cancel", onClick: () => close(null) }),
      Button(t("common.save"), { icon: "confirm", kind: "primary", onClick: () => close(input.value.trim() || null) }),
    ];
  });
}

// ------------------------------------------------------------------- toast

export function toast(message, kind = "info") {
  let stack = document.querySelector(".toast-stack");
  if (!stack) {
    stack = h("div", { class: "toast-stack", role: "status", "aria-live": "polite" });
    document.body.append(stack);
  }
  const mark = { error: "M6 6l12 12M18 6L6 18", success: "M5 12.5l4.5 4.5L19 7.5" }[kind] || "M12 11v6M12 7.5h.01";
  const node = h(
    "div",
    { class: `toast ${kind}` },
    h("span", {
      class: "toast-icon",
      html: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" aria-hidden="true"><path d="${mark}"/></svg>`,
    }),
    h("span", { text: message }),
  );
  stack.append(node);
  requestAnimationFrame(() => node.classList.add("show"));
  setTimeout(
    () => {
      node.classList.remove("show");
      setTimeout(() => node.remove(), 300);
    },
    kind === "error" ? 6000 : 3200,
  );
}

// Actions menu (the "⋮" button).
export function menu(anchor, items, { align = "start" } = {}) {
  const list = h(
    "div",
    { class: "menu", role: "menu" },
    items.filter(Boolean).map((item) =>
      item === "-"
        ? h("div", { class: "menu-sep", role: "separator" })
        : h(
            "button",
            {
              type: "button",
              role: "menuitem",
              class: `menu-item ${item.kind || ""}`,
              disabled: item.disabled,
              onclick: () => {
                closePopover();
                item.onClick();
              },
            },
            item.icon ? h("span", { class: "btn-icon", html: icon(item.icon) }) : null,
            h("span", { text: item.label }),
          ),
    ),
  );
  list.addEventListener("keydown", (e) => {
    const all = [...list.querySelectorAll("button:not([disabled])")];
    const i = all.indexOf(document.activeElement);
    if (e.key === "ArrowDown") {
      e.preventDefault();
      all[(i + 1) % all.length].focus();
    }
    if (e.key === "ArrowUp") {
      e.preventDefault();
      all[(i - 1 + all.length) % all.length].focus();
    }
  });
  popover(anchor, list, { className: "popover-menu", align });
}
