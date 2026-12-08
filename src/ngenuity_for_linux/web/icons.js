// Interface icons.
//
// When the NGENUITY 3.x assets have been imported (ngenuity-for-linux import-assets INSTALLER.exe),
// we use its original SVGs, inlined into the page so they inherit the text color
// (classes "outlined", "filled" and "shaded", painted by the CSS). Without the assets,
// each icon falls back to its own drawing below (1.8 stroke, text color). Some of these drawings
// are adapted from Feather Icons (MIT License, see THIRD_PARTY_NOTICES.md).

const OWN = {
  lights:
    '<circle cx="12" cy="11" r="5"/><path d="M10 19h4M10.5 22h3M12 1.5V3M3.5 11H2M22 11h-1.5M5.6 4.6l1 1M18.4 4.6l-1 1"/>',
  keys: '<rect x="8" y="2.5" width="8" height="7" rx="1.5"/><path d="M12 9.5v5M9 21l-2.5-4.5a1.5 1.5 0 0 1 2.6-1.5l1.4 2.3V12.5a1.5 1.5 0 0 1 3 0v3.2l3.1.6a2 2 0 0 1 1.6 2.3L17.6 21"/>',
  deviceSettings:
    '<circle cx="12" cy="12" r="3.2"/><path d="M19.4 15a1.6 1.6 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.6 1.6 0 0 0-1.8-.3 1.6 1.6 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.6 1.6 0 0 0-1-1.5 1.6 1.6 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.6 1.6 0 0 0 .3-1.8 1.6 1.6 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.6 1.6 0 0 0 1.5-1 1.6 1.6 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.6 1.6 0 0 0 1.8.3H9a1.6 1.6 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.6 1.6 0 0 0 1 1.5 1.6 1.6 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.6 1.6 0 0 0-.3 1.8V9a1.6 1.6 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.6 1.6 0 0 0-1.5 1z"/>',
  settings:
    '<circle cx="12" cy="12" r="3.2"/><path d="M19.4 15a1.6 1.6 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.6 1.6 0 0 0-1.8-.3 1.6 1.6 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.6 1.6 0 0 0-1-1.5 1.6 1.6 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.6 1.6 0 0 0 .3-1.8 1.6 1.6 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.6 1.6 0 0 0 1.5-1 1.6 1.6 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.6 1.6 0 0 0 1.8.3H9a1.6 1.6 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.6 1.6 0 0 0 1 1.5 1.6 1.6 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.6 1.6 0 0 0-.3 1.8V9a1.6 1.6 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.6 1.6 0 0 0-1.5 1z"/>',
  home: '<path d="M3.5 10.5 12 3.5l8.5 7V20a1 1 0 0 1-1 1H15v-6.5H9V21H4.5a1 1 0 0 1-1-1z"/>',
  keyboard: '<rect x="2.5" y="6" width="19" height="12" rx="2"/><path d="M6.5 10h1M10.5 10h1M14.5 10h1M8 14h8"/>',
  capture: '<rect x="3" y="5" width="13" height="14" rx="2"/><path d="M16 10l5-3v10l-5-3z"/>',
  add: '<path d="M12 5v14M5 12h14"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  close: '<path d="M6 6l12 12M18 6L6 18"/>',
  cancel: '<path d="M6 6l12 12M18 6L6 18"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  confirm: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  chevron: '<path d="M7 10l5 5 5-5"/>',
  chevronRight: '<path d="M10 7l5 5-5 5"/>',
  chevronUp: '<path d="M7 14l5-5 5 5"/>',
  chevronDown: '<path d="M7 10l5 5 5-5"/>',
  up: '<path d="M12 19V5M6 11l6-6 6 6"/>',
  down: '<path d="M12 5v14M6 13l6 6 6-6"/>',
  left: '<path d="M19 12H5M11 6l-6 6 6 6"/>',
  right: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  back: '<path d="M19 12H5M11 6l-6 6 6 6"/>',
  delete: '<path d="M4 7h16M9 7V4.5h6V7M6.5 7l1 13h9l1-13"/>',
  trash: '<path d="M4 7h16M9 7V4.5h6V7M6.5 7l1 13h9l1-13"/>',
  duplicate:
    '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5.5A1.5 1.5 0 0 0 14.5 4h-9A1.5 1.5 0 0 0 4 5.5v9A1.5 1.5 0 0 0 5.5 16H8"/>',
  edit: '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M13.5 6.5l4 4"/>',
  more: '<circle cx="12" cy="5" r="1.3"/><circle cx="12" cy="12" r="1.3"/><circle cx="12" cy="19" r="1.3"/>',
  search: '<circle cx="11" cy="11" r="6.5"/><path d="M20 20l-4.2-4.2"/>',
  reset: '<path d="M4 4v6h6"/><path d="M5.5 15a7.5 7.5 0 1 0 1.2-8.3L4 10"/>',
  export: '<path d="M12 15V3M7 8l5-5 5 5M5 14v5a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-5"/>',
  import: '<path d="M12 3v12M7 10l5 5 5-5M5 14v5a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-5"/>',
  upload: '<path d="M12 16V4M7 9l5-5 5 5M4 20h16"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .8-1 1.5V14M12 17.5h.01"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5h.01"/>',
  // Falling Blocks is an effect of NGENUITY for Linux: NGENUITY has no icon for it.
  blocks:
    '<rect x="3" y="15" width="5.5" height="5.5" rx="1"/><rect x="9.25" y="15" width="5.5" height="5.5" rx="1"/><rect x="15.5" y="15" width="5.5" height="5.5" rx="1"/><rect x="15.5" y="8.75" width="5.5" height="5.5" rx="1"/><rect x="6" y="2.5" width="5.5" height="5.5" rx="1"/><path d="M8.75 10v2"/>',
  keyUp: '<path d="M12 18V6M7 11l5-5 5 5"/>',
  keyDown: '<path d="M12 6v12M7 13l5 5 5-5"/>',
  keyLeft: '<path d="M18 12H6M11 7l-5 5 5 5"/>',
  keyRight: '<path d="M6 12h12M13 7l5 5-5 5"/>',
  browse:
    '<path d="M3 7.5A1.5 1.5 0 0 1 4.5 6H9l2 2h8.5A1.5 1.5 0 0 1 21 9.5v8a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 17.5z"/>',
  mouseB4: '<rect x="9" y="3" width="10" height="18" rx="5"/><path d="M14 3v5M6 10l-2.5 2L6 14M3.5 12H7"/>',
  mouseB5: '<rect x="5" y="3" width="10" height="18" rx="5"/><path d="M10 3v5M18 10l2.5 2-2.5 2M20.5 12H17"/>',
  wheel: '<rect x="7" y="3" width="10" height="18" rx="5"/><path d="M12 6.5v4"/>',
  randomize:
    '<path d="M3 7h3.5c2.5 0 4 2 5.5 5s3 5 5.5 5H21M3 17h3.5c1.6 0 2.8-.8 3.9-2.1M21 7h-3.5c-1.6 0-2.8.8-3.9 2.1M18 4l3 3-3 3M18 14l3 3-3 3"/>',
  brightMax:
    '<circle cx="12" cy="12" r="4.5"/><path d="M12 1.5v2M12 20.5v2M1.5 12h2M20.5 12h2M4.6 4.6 6 6M18 18l1.4 1.4M4.6 19.4 6 18M18 6l1.4-1.4"/>',
  brightMin: '<circle cx="12" cy="12" r="3.5"/>',
  sun: '<circle cx="12" cy="12" r="4.5"/><path d="M12 1.5v2M12 20.5v2M1.5 12h2M20.5 12h2M4.6 4.6 6 6M18 18l1.4 1.4M4.6 19.4 6 18M18 6l1.4-1.4"/>',
  moon: '<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/>',
  macro: '<circle cx="12" cy="12" r="9"/><path d="M8 16V8l4 5 4-5v8"/>',
  keyboardKey: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 9h.01M11 9h.01M15 9h.01M7 13h10"/>',
  launcher: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 8h18M8 13l3 3-3 3"/>',
  gamemode:
    '<path d="M6.5 8h11a4 4 0 0 1 3.9 4.9l-.9 3.9a2.4 2.4 0 0 1-4.2 1L14.5 16h-5l-1.8 1.8a2.4 2.4 0 0 1-4.2-1l-.9-3.9A4 4 0 0 1 6.5 8z"/><path d="M8 11v3M6.5 12.5h3"/>',
  keyDisabled: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M6 6l12 12"/>',
  mediaPlay: '<path d="M7 5v14l11-7z"/>',
  mediaNext: '<path d="M5 6v12l9-6zM18 6v12"/>',
  mediaPrev: '<path d="M19 6v12l-9-6zM6 6v12"/>',
  mediaStop: '<rect x="6" y="6" width="12" height="12" rx="1.5"/>',
  volUp: '<path d="M4 9h4l5-4v14l-5-4H4zM16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12"/>',
  volDown: '<path d="M4 9h4l5-4v14l-5-4H4zM16.5 8.5a5 5 0 0 1 0 7"/>',
  mute: '<path d="M4 9h4l5-4v14l-5-4H4zM17 9l5 5M22 9l-5 5"/>',
  mouseLeft: '<rect x="6" y="3" width="12" height="18" rx="6"/><path d="M12 3v7H6" fill="currentColor"/>',
  mouseRight: '<rect x="6" y="3" width="12" height="18" rx="6"/><path d="M12 3v7h6" fill="currentColor"/>',
  mouse: '<rect x="6" y="3" width="12" height="18" rx="6"/><path d="M12 7v3"/>',
  wheelUp: '<rect x="6" y="3" width="12" height="18" rx="6"/><path d="M10 9l2-2 2 2"/>',
  wheelDown: '<rect x="6" y="3" width="12" height="18" rx="6"/><path d="M10 9l2 2 2-2"/>',
  record: '<circle cx="12" cy="12" r="6" fill="currentColor"/>',
  stop: '<rect x="7" y="7" width="10" height="10" rx="1.5" fill="currentColor"/>',
  eye: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  eyeOff:
    '<path d="M3 3l18 18M10.6 5.1A10.6 10.6 0 0 1 12 5c6.5 0 10 7 10 7a17 17 0 0 1-3.2 4M6.6 6.6A17 17 0 0 0 2 12s3.5 7 10 7a10 10 0 0 0 5.4-1.6"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/>',
  screen: '<rect x="2.5" y="4" width="19" height="13" rx="2"/><path d="M8 21h8M12 17v4"/>',
  random:
    '<path d="M3 7h3.5c4 0 5 10 9 10H21M17.5 13.5 21 17l-3.5 3.5M3 17h3.5c1.5 0 2.5-1.4 3.3-3M14 9.7C14.9 8.2 15.8 7 17.5 7H21M17.5 3.5 21 7l-3.5 3.5"/>',
  memory: '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M9 7h6M9 11h6M9 15h3"/>',
  link: '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
  menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
  selection: '<rect x="4" y="4" width="16" height="16" rx="1" stroke-dasharray="3 3"/>',
  pipette: '<path d="M14.5 4.5l5 5M17 2a2.1 2.1 0 0 1 3 3l-2.5 2.5-3-3z"/><path d="M14.5 7.5 5 17l-1 4 4-1 9.5-9.5"/>',
  virtual: '<rect x="3" y="6" width="14" height="10" rx="1.5"/><path d="M7 19h6M20 9v8"/>',
  wave: '<path d="M2 14c2.5-4 5-4 7.5 0s5 4 7.5 0 3.5-3 5-2"/>',
  usb: '<path d="M12 21V5M9 7l3-4 3 4M12 14l-4-2.5V9M12 16l4-2.5V11"/>',
  success: '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l3 3 5-6"/>',
  failure: '<circle cx="12" cy="12" r="9"/><path d="M9 9l6 6M15 9l-6 6"/>',
  alert: '<path d="M12 3 2 20h20z"/><path d="M12 10v4M12 17h.01"/>',
};

// Logical name -> SVG file of NGENUITY 3.x (in /assets/ng3/) or of 2.39 (/assets/Effects).
const NG = {
  home: "ng3/Icons/icon-general-home.svg",
  settings: "ng3/Icons/icon-general-settings.svg",
  lights: "ng3/Icons/icon-device-config-lights.svg",
  keys: "ng3/Icons/icon-device-config-keys.svg",
  deviceSettings: "ng3/Icons/icon-device-config-settings.svg",
  keyboard: "ng3/Icons/icon-device-keyboard.svg",
  virtual: "ng3/Icons/icon-device-virtual.svg",
  chevronRight: "ng3/Icons/icon-action-right.svg",
  add: "ng3/Icons/icon-action-add.svg",
  plus: "ng3/Icons/icon-action-add.svg",
  close: "ng3/Icons/icon-action-close.svg",
  cancel: "ng3/Icons/icon-dialog-cancel.svg",
  confirm: "ng3/Icons/icon-dialog-confirm.svg",
  more: "ng3/ControlIcons/icon-action-more.svg",
  edit: "ng3/ControlIcons/icon-action-edit.svg",
  delete: "ng3/ControlIcons/icon-action-delete.svg",
  trash: "ng3/ControlIcons/icon-action-delete.svg",
  duplicate: "ng3/ControlIcons/icon-action-duplicate.svg",
  search: "ng3/Icons/icon-action-search.svg",
  reset: "ng3/Icons/icon-action-reset.svg",
  export: "ng3/Icons/icon-action-export.svg",
  import: "ng3/Icons/icon-action-import.svg",
  help: "ng3/ControlIcons/icon-help.svg",
  randomize: "ng3/Icons/icon-action-randomize.svg",
  brightMax: "ng3/Icons/icon-light-brightness-max.svg",
  brightMin: "ng3/Icons/icon-light-brightness-min.svg",
  macro: "ng3/Icons/icon-key-macro.svg",
  keyboardKey: "ng3/Icons/icon-key-keyboard.svg",
  launcher: "ng3/Icons/icon-key-launcher.svg",
  gamemode: "ng3/Icons/icon-key-gamemode.svg",
  keyDisabled: "ng3/ControlIcons/icon-key-disabled.svg",
  mediaPlay: "ng3/Icons/icon-key-media-play.svg",
  mediaNext: "ng3/Icons/icon-key-media-next.svg",
  mediaPrev: "ng3/Icons/icon-key-media-prev.svg",
  mediaStop: "ng3/Icons/icon-key-media-stop.svg",
  volUp: "ng3/Icons/icon-key-volume-add.svg",
  volDown: "ng3/Icons/icon-key-volume-sub.svg",
  mute: "ng3/Icons/icon-key-volume-mute.svg",
  keyUp: "ng3/Icons/icon-key-up.svg",
  keyDown: "ng3/Icons/icon-key-down.svg",
  keyLeft: "ng3/Icons/icon-key-left.svg",
  keyRight: "ng3/Icons/icon-key-right.svg",
  mouse: "ng3/ControlIcons/Macro/icon-mouse.svg",
  mouseLeft: "ng3/ControlIcons/Macro/icon-mouse-left.svg",
  mouseRight: "ng3/ControlIcons/Macro/icon-mouse-right.svg",
  mouseB4: "ng3/ControlIcons/Macro/icon-mouse-button4.svg",
  mouseB5: "ng3/ControlIcons/Macro/icon-mouse-button5.svg",
  wheel: "ng3/ControlIcons/Macro/icon-mouse-wheel.svg",
  wheelUp: "ng3/ControlIcons/Macro/icon-mouse-wheel-up.svg",
  wheelDown: "ng3/ControlIcons/Macro/icon-mouse-wheel-down.svg",
  record: "ng3/ControlIcons/Macro/icon-record.svg",
  upload: "ng3/ControlIcons/GameProfile/icon-upload.svg",
  browse: "ng3/ControlIcons/GameProfile/icon-action-browse.svg",
  link: "ng3/ControlIcons/GameProfile/icon-action-link.svg",
  success: "ng3/Icons/icon-status-success.svg",
  failure: "ng3/Icons/icon-status-failure.svg",
  alert: "ng3/Icons/icon-status-alert.svg",
  capture: "Effects/video_capture.svg",
  brandDark: "ng3/ControlIcons/BrandLogoDark.svg",
  brandLight: "ng3/ControlIcons/BrandLogoLight.svg",
};

// Icon of each effect: the NGENUITY 3.x one first, otherwise the 2.39 one.
const EFFECT_FILES = {
  solid: "ng3/Icons/icon-effect-solid.svg",
  paint: "Effects/paintbucket.svg",
  breathing: "ng3/Icons/icon-effect-breathing.svg",
  confetti: "ng3/Icons/icon-effect-confetti.svg",
  cycle: "Effects/cycle.svg",
  wave: "ng3/Icons/icon-effect-wave.svg",
  swipe: "ng3/Icons/icon-effect-swipe.svg",
  twilight: "ng3/Icons/icon-effect-twilight.svg",
  sun: "ng3/Icons/icon-effect-sunrise.svg",
  hourglass: "Effects/hourglass.svg",
  stacking: "Effects/tetris.svg",
  playback: "Effects/video_capture.svg",
  fade: "Effects/fade.svg",
  explosion: "ng3/Icons/icon-effect-explosion.svg",
  implosion: "Effects/implosion.svg",
  blaze: "ng3/Icons/icon-effect-flame.svg",
  fireworks: "Effects/fireworks.svg",
  matrix: "Effects/screen_mirror.svg",
};

const cache = new Map(); // file -> sanitized SVG (text)

const SAFE_TAGS = new Set([
  "svg",
  "g",
  "path",
  "circle",
  "ellipse",
  "rect",
  "line",
  "polyline",
  "polygon",
  "defs",
  "clipPath",
  "mask",
  "linearGradient",
  "radialGradient",
  "stop",
]);

// The SVGs come from the user's installer, but they enter the page as markup:
// only drawing shapes and attributes get through (no scripts, events or external links).
function sanitize(text) {
  const doc = new DOMParser().parseFromString(text, "image/svg+xml");
  const root = doc.documentElement;
  if (root.nodeName !== "svg" || doc.querySelector("parsererror")) return null;
  const walk = (node) => {
    // Only elements and text survive: comments and processing instructions could turn into HTML
    // when the SVG is inlined with innerHTML.
    for (const child of [...node.childNodes]) {
      if (child.nodeType === Node.TEXT_NODE) continue;
      if (child.nodeType !== Node.ELEMENT_NODE || !SAFE_TAGS.has(child.nodeName)) {
        child.remove();
        continue;
      }
      walk(child);
    }
    for (const attr of [...node.attributes]) {
      const name = attr.name.toLowerCase();
      const value = attr.value.trim().toLowerCase();
      if (
        name.startsWith("on") ||
        name === "style" ||
        (name.endsWith("href") && !value.startsWith("#")) ||
        value.includes("javascript:") ||
        (value.includes("url(") && !value.includes("url(#"))
      ) {
        node.removeAttribute(attr.name);
      }
    }
  };
  walk(root);
  root.removeAttribute("width");
  root.removeAttribute("height");
  root.setAttribute("aria-hidden", "true");
  root.setAttribute("focusable", "false");
  return root.outerHTML;
}

async function load(file) {
  if (cache.has(file)) return;
  try {
    const response = await fetch(`/assets/${file}`);
    if (!response.ok) return;
    const clean = sanitize(await response.text());
    if (clean) cache.set(file, clean);
  } catch {
    // without the asset: the built-in icon stays
  }
}

// Loads the original icons before the first render (avoids swapping icons on screen).
export async function loadIconPack(assets) {
  const files = new Set();
  if (assets?.ng3?.icons) Object.values(NG).forEach((f) => f.startsWith("ng3/") && files.add(f));
  if (assets?.ng3?.icons) Object.values(EFFECT_FILES).forEach((f) => f.startsWith("ng3/") && files.add(f));
  if (assets?.effects?.length) {
    Object.values(EFFECT_FILES).forEach((f) => f.startsWith("Effects/") && files.add(f));
    files.add(NG.capture);
  }
  await Promise.all([...files].map(load));
}

function own(name, extra) {
  return `<span class="ico own ${extra}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">${OWN[name] || OWN.info}</svg></span>`;
}

function fromFile(file, extra = "") {
  const svg = cache.get(file);
  if (!svg) return null;
  return `<span class="ico${file.startsWith("Effects/") ? " legacy" : ""} ${extra}">${svg}</span>`;
}

export function icon(name, extra = "") {
  return (NG[name] && fromFile(NG[name], extra)) || own(name, extra);
}

export function effectIcon(type, extra = "") {
  const fallback = OWN[type] ? type : type === "matrix" ? "screen" : "wave";
  return (EFFECT_FILES[type] && fromFile(EFFECT_FILES[type], extra)) || own(fallback, extra);
}

export function brandLogo(theme) {
  return cache.get(theme === "light" ? NG.brandLight : NG.brandDark) || "";
}
