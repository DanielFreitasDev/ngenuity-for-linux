// Keys tab, as in NGENUITY 3.x: schematic keyboard with the name of each key;
// on the left the ASSIGNMENTS (Keys/buttons, Macro, Launcher, Game Mode) and on
// the right what can be assigned to the chosen key.
// Right-click a key to restore its original function.
import {
  h,
  fill,
  Button,
  IconButton,
  Switch,
  Checkbox,
  Segmented,
  TextInput,
  SearchInput,
  Stepper,
  Field,
  ListRow,
  confirmDialog,
  promptDialog,
  toast,
  menu,
} from "./ui.js";
import { icon } from "./icons.js";
import { t } from "./i18n.js";
import { ui, preset, scheduleSave, refresh, uid } from "./store.js";
import { SchematicKeyboard, capContent, capLabel, fitFont, capName } from "./keyboard.js";
import { CODE_TO_HID, MOUSE_BUTTONS } from "./keymap.js";

const state = ui.keys;
let keyboard = null;

// Tables of [id, catalog key, icon]. The label is resolved with t() where it is
// shown (never at module load), so a language change takes effect on re-render.
export const MOUSE_FUNCS = [
  ["left", "mouse.left", "mouseLeft"],
  ["right", "mouse.right", "mouseRight"],
  ["middle", "mouse.middle", "wheel"],
  ["back", "mouse.back", "mouseB4"],
  ["forward", "mouse.forward", "mouseB5"],
  ["scroll_up", "mouse.scrollUp", "wheelUp"],
  ["scroll_down", "mouse.scrollDown", "wheelDown"],
  ["double_click", "mouse.doubleClick", "mouse"],
];
// The fourth item marks the functions that the PC performs (they need the program
// open in live mode); the keyboard itself cannot do them.
export const MEDIA_FUNCS = [
  ["play_pause", "mediaKeys.playPause", "mediaPlay"],
  ["previous_track", "mediaKeys.previousTrack", "mediaPrev"],
  ["next_track", "mediaKeys.nextTrack", "mediaNext"],
  ["stop", "mediaKeys.stop", "mediaStop"],
  ["volume_up", "mediaKeys.volumeUp", "volUp"],
  ["volume_down", "mediaKeys.volumeDown", "volDown"],
  ["mute", "mediaKeys.mute", "mute"],
  ["mute_mic", "mediaKeys.muteMic", null, true],
  ["mic_volume_up", "mediaKeys.micVolumeUp", null, true],
  ["mic_volume_down", "mediaKeys.micVolumeDown", null, true],
  ["mute_all", "mediaKeys.muteAll", null, true],
  ["mail", "mediaKeys.mail"],
  ["calculator", "mediaKeys.calculator"],
  ["my_computer", "mediaKeys.myComputer"],
  ["web_browser", "mediaKeys.webBrowser"],
  ["www_search", "mediaKeys.webSearch"],
  ["www_back", "mediaKeys.browserBack"],
  ["www_forward", "mediaKeys.browserForward"],
  ["www_favorites", "mediaKeys.favorites"],
];
// [id, catalog key of the name, key combination]
export const SHORTCUTS = [
  ["copy", "shortcuts.copy", "Ctrl+C"],
  ["paste", "shortcuts.paste", "Ctrl+V"],
  ["cut", "shortcuts.cut", "Ctrl+X"],
  ["undo", "shortcuts.undo", "Ctrl+Z"],
  ["switch_apps", "shortcuts.switchApps", "Alt+Tab"],
  ["close_app", "shortcuts.closeApp", "Alt+F4"],
  ["cycle_apps", "shortcuts.appsOverview", "Win+Tab"],
  ["show_desktop", "shortcuts.showDesktop", "Win+D"],
  ["system_menu", "shortcuts.systemMenu", "Win+X"],
  ["task_manager", "shortcuts.taskManager", "Ctrl+Shift+Esc"],
];
const OPEN_KINDS = [
  ["website", "launcher.website"],
  ["file", "launcher.file"],
  ["folder", "launcher.folder"],
  ["command", "launcher.command"],
];

const SECTIONS = [
  ["keys", "keys.sectionKeys", "keyboardKey"],
  ["macro", "macros.title", "macro"],
  ["launcher", "launcher.title", "launcher"],
  ["game", "gameMode.title", "gamemode"],
];

const keyLabel = (code) =>
  ui.state.keys.find((k) => k.keyCode === Number(code))?.label ||
  ui.state.assignable_keys.find((k) => k.code === Number(code))?.label ||
  t("keyNames.unknown", { code });
const keyShort = (code) =>
  ui.state.keys.find((k) => k.keyCode === Number(code))?.short ??
  ui.state.assignable_keys.find((k) => k.code === Number(code))?.label ??
  String(code);
const find = (list, v) => list.find(([k]) => k === v);
// Translated name of a table entry; an unknown id is shown as it is.
const nameOf = (list, id) => {
  const entry = find(list, id);
  return entry ? t(entry[1]) : id;
};
const shortcutLabel = (id) => {
  const entry = find(SHORTCUTS, id);
  return entry ? t("shortcuts.withKeys", { name: t(entry[1]), keys: entry[2] }) : id;
};

export function describe(a) {
  switch (a.type) {
    case "keyboard":
      return t("keys.becomes", { key: keyLabel(a.key) });
    case "mouse":
      return nameOf(MOUSE_FUNCS, a.function);
    case "multimedia":
      return nameOf(MEDIA_FUNCS, a.function);
    case "shortcut":
      return shortcutLabel(a.function);
    case "macro":
      return t("macros.describe", {
        name: preset().macros.find((m) => m.id === a.macro_id)?.name ?? t("macros.deletedName"),
      });
    case "open":
      return t("launcher.describe", { target: a.target });
    case "disabled":
      return t("keys.disabled");
    default:
      return t("keys.originalFunction");
  }
}

function assignedContent(a) {
  const ico = (name) => h("span", { class: "cap-icon", html: icon(name) });
  switch (a.type) {
    case "macro":
      return ico("macro");
    case "multimedia": {
      const f = find(MEDIA_FUNCS, a.function);
      return f?.[2] ? ico(f[2]) : h("span", { text: t("mediaKeys.badge").toUpperCase() });
    }
    case "mouse": {
      const f = find(MOUSE_FUNCS, a.function);
      return f?.[2] ? ico(f[2]) : ico("mouse");
    }
    case "keyboard":
      return h("span", { text: String(keyShort(a.key)).toUpperCase() });
    case "shortcut":
      return h("span", { text: (find(SHORTCUTS, a.function)?.[2] ?? t("shortcuts.badge")).toUpperCase() });
    case "open":
      return ico("launcher");
    case "disabled":
      return ico("keyDisabled");
    default:
      return null;
  }
}

// ---------------------------------------------------------------- actions

function assign(next) {
  const code = state.target;
  if (code === null || code === undefined) {
    toast(t("keys.pickKeyFirst"));
    return;
  }
  const assignments = preset().assignments;
  if (!next || next.type === "default") delete assignments[String(code)];
  else assignments[String(code)] = next;
  scheduleSave();
  keyboard?.update();
  refresh("panel");
}

function resetKey(key) {
  const assignments = preset().assignments;
  if (!assignments[String(key.keyCode)]) {
    toast(t("keys.alreadyOriginal", { key: key.label }));
    return;
  }
  delete assignments[String(key.keyCode)];
  scheduleSave();
  keyboard?.update();
  refresh("panel");
  toast(t("keys.restored", { key: key.label }), "success");
}

async function resetAll() {
  if (!Object.keys(preset().assignments).length) {
    toast(t("keys.nothingChanged"));
    return;
  }
  if (
    !(await confirmDialog(t("keys.resetLayer"), t("keys.resetLayerText"), {
      confirm: t("keys.reset"),
      danger: true,
    }))
  )
    return;
  preset().assignments = {};
  scheduleSave();
  keyboard?.update();
  refresh("panel");
}

// ---------------------------------------------------------------- keyboard

function decorate(key, node) {
  const a = preset().assignments[String(key.keyCode)];
  node.classList.toggle("assigned", Boolean(a));
  node.classList.toggle("target", state.target === key.keyCode);
  node.setAttribute("aria-pressed", String(state.target === key.keyCode));
  const content = a ? assignedContent(a) : null;
  fill(node, content ?? capContent(key));
  node.style.setProperty("--fs", fitFont(key, content ? content.textContent : capLabel(key)));
  node.setAttribute("aria-label", a ? `${capName(key)}: ${describe(a)}` : capName(key));
  node.title = a ? describe(a) : "";
}

export function stage() {
  keyboard = SchematicKeyboard({
    keys: ui.state.keys,
    label: t("keys.stageLabel"),
    decorate,
    onSelect: (key) => {
      state.target = key.keyCode;
      keyboard.update();
      refresh("panel");
    },
    onContext: (key) => resetKey(key),
  });
  return keyboard;
}

export const pill = () => null;
export const paint = () => {};
export const press = (code) => keyboard?.press(code);
export const hint = () => t("keys.hint");

// ------------------------------------------------------------------- panel

export function panel() {
  const nav = h(
    "div",
    { class: "box" },
    h(
      "div",
      { class: "box-title" },
      h("span", { text: t("keys.assignments") }),
      h("span", {
        class: "help",
        title: t("keys.assignmentsHelp"),
        html: icon("help"),
      }),
    ),
    h(
      "div",
      { class: "item-list", role: "tablist", "aria-label": t("keys.assignmentType") },
      SECTIONS.map(([id, labelKey, ico]) =>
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
          h("span", { class: "item-label", text: t(labelKey) }),
        ),
      ),
    ),
    h(
      "div",
      { style: "margin-top:auto;padding-top:8px;border-top:1px solid var(--box-border)" },
      Button(t("keys.resetLayer"), { icon: "reset", kind: "block", onClick: resetAll }),
    ),
  );
  const content = { keys: keysSection, macro: macroSection, launcher: launcherSection, game: gameSection }[
    state.section
  ]();
  return {
    title: h("h2", { class: "panel-title", text: t("tabs.keys") }),
    body: h("div", { class: "panel-body grid-keys" }, nav, h("div", { class: "box" }, content)),
  };
}

function targetRow() {
  if (state.target === null || state.target === undefined) {
    return h("p", { class: "box-hint", text: t("keys.pickKeyHint") });
  }
  const a = preset().assignments[String(state.target)];
  return h(
    "div",
    { class: "form-row" },
    h("span", { class: "chip keycap", text: String(keyShort(state.target)).toUpperCase() || "␣" }),
    h(
      "span",
      { class: "grow box-text" },
      h("strong", { text: keyLabel(state.target) }),
      " · ",
      a ? describe(a) : t("keys.targetOriginal"),
    ),
    a ? Button(t("keys.restore"), { icon: "reset", kind: "small", onClick: () => assign(null) }) : null,
  );
}

function chip(label, onPick, { ico = null, pressed = false, keycap = false, title = null } = {}) {
  return h(
    "button",
    {
      type: "button",
      class: `chip${ico && !label ? " icon-only" : ""}${keycap ? " keycap" : ""}`,
      "aria-pressed": String(pressed),
      title: title ?? (ico ? label : null),
      "aria-label": title ?? label,
      onclick: onPick,
    },
    ico ? h("span", { html: icon(ico) }) : null,
    ico && keycap ? null : label,
  );
}

function keysSection() {
  const current =
    state.target !== null && state.target !== undefined ? preset().assignments[String(state.target)] : null;
  const keyItems = ui.state.assignable_keys;
  const byRange = (test) => keyItems.filter((k) => test(k.code));
  const keyChip = (k) =>
    chip(String(k.label), () => assign({ type: "keyboard", key: k.code }), {
      keycap: true,
      pressed: current?.type === "keyboard" && current.key === k.code,
      title: k.label,
    });
  const categories = [
    [
      "alpha",
      "keys.categoryAlpha",
      "keyboardKey",
      () => byRange((c) => (c >= 4 && c <= 39) || (c >= 45 && c <= 56) || c === 100 || c === 135).map(keyChip),
    ],
    [
      "special",
      "keys.categorySpecial",
      "keyboardKey",
      () =>
        byRange(
          (c) => (c >= 40 && c <= 44) || (c >= 57 && c <= 82) || c === 101 || (c >= 104 && c <= 115) || c >= 224,
        ).map(keyChip),
    ],
    [
      "numpad",
      "keys.categoryNumpad",
      "keyboardKey",
      () => byRange((c) => (c >= 83 && c <= 99) || c === 103).map(keyChip),
    ],
    [
      "media",
      "mediaKeys.title",
      "mediaPlay",
      () =>
        MEDIA_FUNCS.map(([f, labelKey, ico, byPc]) =>
          chip(ico ? "" : t(labelKey), () => assign({ type: "multimedia", function: f }), {
            ico,
            title: byPc ? t("mediaKeys.byPc", { name: t(labelKey) }) : t(labelKey),
            pressed: current?.type === "multimedia" && current.function === f,
          }),
        ),
    ],
    [
      "mouse",
      "mouse.title",
      "mouse",
      () =>
        MOUSE_FUNCS.map(([f, labelKey, ico]) =>
          chip("", () => assign({ type: "mouse", function: f }), {
            ico,
            title: t(labelKey),
            pressed: current?.type === "mouse" && current.function === f,
          }),
        ),
    ],
    [
      "shortcuts",
      "shortcuts.title",
      "launcher",
      () =>
        SHORTCUTS.map(([f]) =>
          chip(shortcutLabel(f), () => assign({ type: "shortcut", function: f }), {
            pressed: current?.type === "shortcut" && current.function === f,
          }),
        ),
    ],
    [
      "disable",
      "keys.categoryDisable",
      "keyDisabled",
      () => [
        chip(t("keys.disableKey"), () => assign({ type: "disabled" }), {
          ico: "keyDisabled",
          pressed: current?.type === "disabled",
        }),
      ],
    ],
  ];

  const query = state.query.trim().toLowerCase();
  let list;
  if (query) {
    const matches = categories
      .flatMap(([, , , build]) => build())
      .filter((el) => (el.getAttribute("aria-label") || el.textContent).toLowerCase().includes(query));
    list = matches.length
      ? h("div", { class: "cat-body", style: "padding-left:6px" }, matches)
      : h("div", { class: "empty", text: t("keys.noResults", { query: state.query }) });
  } else {
    list = categories.map(([id, labelKey, ico, build]) => {
      const open = state.open.has(id);
      return h(
        "div",
        { class: "category" },
        h(
          "button",
          {
            type: "button",
            class: "cat-head",
            "aria-expanded": String(open),
            onclick: () => {
              if (open) state.open.delete(id);
              else state.open.add(id);
              refresh("panel");
            },
          },
          h("span", { html: icon(ico) }),
          t(labelKey),
          h("span", { class: "chev", html: icon("chevronRight") }),
        ),
        open ? h("div", { class: "cat-body" }, build()) : null,
      );
    });
  }
  const search = SearchInput({
    value: state.query,
    label: t("keys.search"),
    placeholder: t("keys.search"),
    onInput: (v) => {
      state.query = v;
      clearTimeout(state.searchTimer);
      state.searchTimer = setTimeout(() => {
        refresh("panel");
        const input = document.querySelector(".panel .search input");
        input?.focus();
        input?.setSelectionRange(input.value.length, input.value.length);
      }, 180);
    },
  });
  return [targetRow(), search, h("div", {}, list), h("p", { class: "box-hint", text: t("mediaKeys.byPcNote") })];
}

// ------------------------------------------------------------------- macro

function describeEvent(ev) {
  if (ev.kind === "key") return keyLabel(ev.key);
  if (ev.kind === "mouse") return t("macros.stepMouse", { name: nameOf(MOUSE_FUNCS, ev.button) });
  return t(ev.direction === "up" ? "macros.stepWheelUp" : "macros.stepWheelDown");
}

function macroSection() {
  const macros = preset().macros;
  if (!macros.some((m) => m.id === state.macroId)) state.macroId = macros[0]?.id ?? null;
  const list = h(
    "div",
    { class: "field" },
    h("div", { class: "box-title", text: t("macros.title") }),
    h(
      "button",
      { type: "button", class: "item add-row", onclick: addMacro },
      h("span", { html: icon("add") }),
      h("span", { class: "item-label", text: t("macros.new") }),
    ),
    h(
      "div",
      { class: "item-list", role: "group", "aria-label": t("macros.list") },
      macros.map((m) =>
        ListRow({
          label: m.name,
          selected: m.id === state.macroId,
          leading: h("span", { html: icon("macro") }),
          onSelect: () => {
            state.macroId = m.id;
            refresh("panel");
          },
          moreLabel: t("macros.options", { name: m.name }),
          onMore: (more) =>
            menu(more, [
              { label: t("macros.rename"), icon: "edit", onClick: () => renameMacro(m) },
              { label: t("common.delete"), icon: "delete", kind: "danger", onClick: () => deleteMacro(m) },
            ]),
        }),
      ),
    ),
  );
  return h("div", { class: "col-split" }, list, h("div", { class: "divider-left" }, macroEditor()));
}

function addMacro() {
  const macro = {
    id: uid(),
    name: t("macros.newName", { number: preset().macros.length + 1 }),
    play_mode: "once",
    use_standard_timing: false,
    standard_timing: 50,
    events: [],
  };
  preset().macros.push(macro);
  state.macroId = macro.id;
  scheduleSave();
  refresh("panel");
}

async function renameMacro(m) {
  const name = await promptDialog(t("macros.renameTitle"), t("macros.name"), m.name);
  if (!name) return;
  const cur = preset().macros.find((x) => x.id === m.id);
  if (cur) cur.name = name;
  scheduleSave();
  keyboard?.update();
  refresh("panel");
}

async function deleteMacro(m) {
  if (
    !(await confirmDialog(t("macros.deleteTitle"), t("macros.deleteText", { name: m.name }), {
      confirm: t("common.delete"),
      danger: true,
    }))
  )
    return;
  const p = preset();
  p.macros = p.macros.filter((x) => x.id !== m.id);
  for (const [code, a] of Object.entries(p.assignments))
    if (a.type === "macro" && a.macro_id === m.id) delete p.assignments[code];
  if (state.macroId === m.id) state.macroId = null;
  scheduleSave();
  keyboard?.update();
  refresh("panel");
}

function macroEditor() {
  const macro = preset().macros.find((m) => m.id === state.macroId);
  if (!macro) return h("div", { class: "empty", html: icon("macro") }, h("span", { text: t("macros.empty") }));
  // look the macro up on the spot: after saving, the preset may be the server's copy
  const macroId = macro.id;
  const cur = () => preset().macros.find((m) => m.id === macroId) ?? macro;
  const save = () => scheduleSave();
  const status = h("span", {
    class: "recorder-status",
    text: t("macros.recorderHint"),
  });
  const recorder = h("div", {
    class: "recorder",
    tabindex: "0",
    role: "application",
    "aria-label": t("macros.recorderArea"),
  });
  let recording = null;
  const hidOf = (e) =>
    e.code === "Backslash" && [105, 106].includes(ui.state.device.layout) ? 50 : CODE_TO_HID[e.code];
  const push = (event) => {
    const now = performance.now();
    const events = cur().events;
    if (events.length && recording.last !== null)
      events.at(-1).delay_ms = Math.min(65535, Math.round(now - recording.last));
    recording.last = now;
    events.push({ ...event, delay_ms: 0 });
    status.textContent = t("macros.recordedSteps", { count: events.length, event: describeEvent(event) });
  };
  const stop = () => {
    if (!recording) return;
    recording = null;
    save();
    refresh("panel");
  };
  recorder.addEventListener("keydown", (e) => {
    if (!recording) return;
    e.preventDefault();
    if (!e.repeat && hidOf(e)) push({ kind: "key", key: hidOf(e), down: true });
  });
  recorder.addEventListener("keyup", (e) => {
    if (!recording) return;
    e.preventDefault();
    if (hidOf(e)) push({ kind: "key", key: hidOf(e), down: false });
  });
  recorder.addEventListener("mousedown", (e) => {
    if (recording && MOUSE_BUTTONS[e.button] && !e.target.closest("button")) {
      e.preventDefault();
      push({ kind: "mouse", button: MOUSE_BUTTONS[e.button], down: true });
    }
  });
  recorder.addEventListener("mouseup", (e) => {
    if (recording && MOUSE_BUTTONS[e.button] && !e.target.closest("button")) {
      e.preventDefault();
      push({ kind: "mouse", button: MOUSE_BUTTONS[e.button], down: false });
    }
  });
  recorder.addEventListener("contextmenu", (e) => {
    if (recording) e.preventDefault();
  });
  recorder.addEventListener(
    "wheel",
    (e) => {
      if (recording) {
        e.preventDefault();
        push({ kind: "wheel", direction: e.deltaY < 0 ? "up" : "down" });
      }
    },
    { passive: false },
  );
  recorder.addEventListener("focusout", (e) => {
    if (!recorder.contains(e.relatedTarget)) stop();
  });

  const recordBtn = h(
    "button",
    { type: "button", class: "btn record" },
    h("span", { class: "rec-dot" }),
    h("span", { text: t("macros.record") }),
  );
  recordBtn.addEventListener("click", async () => {
    if (recording) {
      stop();
      return;
    }
    if (
      cur().events.length &&
      !(await confirmDialog(t("macros.rerecordTitle"), t("macros.rerecordText"), { confirm: t("macros.record") }))
    )
      return;
    cur().events = [];
    recording = { last: null };
    recorder.classList.add("recording");
    recordBtn.classList.add("on");
    recordBtn.lastChild.textContent = t("macros.stop");
    status.textContent = t("macros.recording");
    recorder.focus();
  });

  const timeline = macro.events.length
    ? h(
        "ol",
        { class: "timeline" },
        macro.events.map((ev, index) =>
          h(
            "li",
            { class: "step" },
            ev.kind === "wheel"
              ? h("span", { class: "step-dir down", text: t("macros.stepWheel") })
              : h("span", {
                  class: `step-dir ${ev.down ? "down" : "up"}`,
                  text: t(ev.down ? "macros.stepPress" : "macros.stepRelease"),
                }),
            h("span", { text: describeEvent(ev) }),
            macro.use_standard_timing
              ? h("span")
              : Stepper({
                  value: ev.delay_ms,
                  min: 0,
                  max: 65535,
                  step: 10,
                  label: t("macros.delayAfterStep", { number: index + 1 }),
                  suffix: "ms",
                  onChange: (v) => {
                    const step = cur().events[index];
                    if (step) step.delay_ms = v;
                    save();
                  },
                }),
            IconButton(
              "close",
              t("macros.removeStep", { number: index + 1 }),
              () => {
                cur().events.splice(index, 1);
                save();
                refresh("panel");
              },
              "ghost small danger",
            ),
          ),
        ),
      )
    : null;
  recorder.append(h("div", { class: "form-row" }, recordBtn, status), timeline);

  const assigned = state.target !== null && state.target !== undefined;
  return h(
    "div",
    { class: "field" },
    h(
      "div",
      { class: "name-row" },
      TextInput({
        value: macro.name,
        label: t("macros.nameField"),
        maxlength: 80,
        onChange: (v) => {
          cur().name = v || t("macros.defaultName");
          save();
          keyboard?.update();
          refresh("panel");
        },
      }),
      Button(assigned ? t("keys.assignTo", { key: keyLabel(state.target) }) : t("keys.assign"), {
        icon: "link",
        kind: "primary small",
        disabled: !assigned,
        title: assigned ? null : t("keys.pickKey"),
        onClick: () => assign({ type: "macro", macro_id: macroId }),
      }),
    ),
    recorder,
    Field(
      t("macros.whenPressed"),
      Segmented({
        label: t("macros.playMode"),
        value: macro.play_mode,
        options: [
          { value: "once", label: t("macros.playOnce") },
          { value: "repeat", label: t("macros.repeat") },
          { value: "hold_repeat", label: t("macros.whileHeld") },
        ],
        onChange: (v) => {
          cur().play_mode = v;
          save();
        },
      }),
    ),
    h(
      "div",
      { class: "form-row" },
      Switch({
        checked: macro.use_standard_timing,
        label: t("macros.sameDelay"),
        onChange: (v) => {
          cur().use_standard_timing = v;
          save();
          refresh("panel");
        },
      }),
      macro.use_standard_timing
        ? Stepper({
            value: macro.standard_timing,
            min: 0,
            max: 65535,
            step: 10,
            label: t("macros.defaultDelay"),
            suffix: "ms",
            onChange: (v) => {
              cur().standard_timing = v;
              save();
            },
          })
        : null,
    ),
  );
}

// ---------------------------------------------------------------- launcher

function launcherSection() {
  const current =
    state.target !== null && state.target !== undefined ? preset().assignments[String(state.target)] : null;
  const draft =
    state.launcher ??
    (current?.type === "open" ? { ...current } : { type: "open", open_kind: "website", target: "https://" });
  state.launcher = draft;
  const labels = {
    website: t("launcher.websiteAddress"),
    command: t("launcher.command"),
    folder: t("launcher.folderPath"),
    file: t("launcher.filePath"),
  };
  const assigned = state.target !== null && state.target !== undefined;
  return [
    targetRow(),
    h("div", { class: "box-title", text: t("launcher.title") }),
    h("p", {
      class: "box-text",
      text: t("launcher.text"),
    }),
    Segmented({
      label: t("launcher.type"),
      value: draft.open_kind,
      options: OPEN_KINDS.map(([value, labelKey]) => ({ value, label: t(labelKey) })),
      onChange: (v) => {
        draft.open_kind = v;
        refresh("panel");
      },
    }),
    Field(
      labels[draft.open_kind],
      TextInput({
        value: draft.target,
        label: labels[draft.open_kind],
        maxlength: 1000,
        inputmode: draft.open_kind === "website" ? "url" : null,
        onInput: (v) => {
          draft.target = v;
        },
      }),
    ),
    h(
      "div",
      { class: "form-row" },
      Button(assigned ? t("keys.assignTo", { key: keyLabel(state.target) }) : t("keys.assign"), {
        icon: "link",
        kind: "primary",
        disabled: !assigned,
        onClick: () => {
          if (!draft.target.trim()) {
            toast(t("launcher.targetRequired"), "error");
            return;
          }
          assign({ type: "open", open_kind: draft.open_kind, target: draft.target.trim() });
          state.launcher = null;
        },
      }),
    ),
  ];
}

// -------------------------------------------------------------- Game Mode

function gameSection() {
  const p = preset();
  const flags = [
    ["disable_alt_tab", "Alt + Tab"],
    ["disable_alt_f4", "Alt + F4"],
    ["disable_shift_tab", "Shift + Tab"],
    ["disable_ctrl_esc", "Ctrl + Esc"],
  ];
  return [
    h("div", { class: "box-title", text: t("gameMode.title") }),
    Switch({
      checked: p.game_mode,
      label: t("gameMode.on"),
      description: t("gameMode.description"),
      onChange: (v) => {
        preset().game_mode = v;
        scheduleSave();
      },
    }),
    h("div", { class: "box-title", text: t("gameMode.alsoBlock"), style: "margin-top:6px" }),
    h(
      "div",
      { class: "check-list" },
      flags.map(([flag, label]) =>
        Checkbox({
          checked: Boolean(p[flag]),
          label,
          onChange: (v) => {
            preset()[flag] = v;
            scheduleSave();
          },
        }),
      ),
    ),
  ];
}
