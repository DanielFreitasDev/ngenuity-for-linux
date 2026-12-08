// Regenerates the images of the README and of the project page (docs/images/).
//
//   NGL_ASSETS=~/.local/share/ngenuity-for-linux/assets node scripts/screenshots.mjs
//
// (needs: npm ci && npx playwright install chromium). It starts the program in demo mode with
// throwaway folders (no keyboard needed), fills it with example presets through the API, and
// captures the main screens in English and Brazilian Portuguese, in the dark and light themes, on
// a desktop and on a phone, plus a short animation of the live preview. NGL_ASSETS points to the
// assets imported from the official NGENUITY installers (Settings › Visual assets), so the images
// show the original look; one extra image shows a fresh install, without them.
import { chromium, devices } from "@playwright/test";
import { spawn, execFileSync } from "node:child_process";
import { mkdtempSync, mkdirSync, readFileSync, rmSync, readdirSync, symlinkSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const ROOT = new URL("..", import.meta.url).pathname;
const OUT = join(ROOT, "docs", "images");
const PORT = 18780;
const BASE = `http://127.0.0.1:${PORT}`;
const DESKTOP = { width: 1440, height: 900 };

mkdirSync(OUT, { recursive: true });

// --------------------------------------------------------------- the program

const ASSETS = process.env.NGL_ASSETS;

function startServer(home, lang, { assets = ASSETS } = {}) {
  if (assets) {
    mkdirSync(join(home, "data", "ngenuity-for-linux"), { recursive: true });
    symlinkSync(assets, join(home, "data", "ngenuity-for-linux", "assets"));
  }
  const server = spawn("python3", ["-m", "ngenuity_for_linux", "--demo", "--no-browser", "--port", String(PORT)], {
    cwd: ROOT,
    env: {
      ...process.env,
      PYTHONPATH: "src",
      XDG_CONFIG_HOME: join(home, "config"),
      XDG_DATA_HOME: join(home, "data"),
      LANG: lang,
      LANGUAGE: "",
      LC_ALL: "",
    },
    stdio: "ignore",
  });
  return server;
}

// Stops a server and waits until it has really exited (and released the port).
function stopServer(server) {
  return new Promise((resolve) => {
    if (server.exitCode !== null) return resolve();
    server.once("exit", resolve);
    server.kill();
  });
}

async function waitForServer() {
  for (let i = 0; i < 50; i++) {
    try {
      if ((await fetch(`${BASE}/healthz`)).ok) return;
    } catch {
      /* not yet */
    }
    await new Promise((resolve) => setTimeout(resolve, 200));
  }
  throw new Error("the demo server did not start");
}

function api(token) {
  return async (method, path, body) => {
    const response = await fetch(`${BASE}${path}`, {
      method,
      headers: { Authorization: `Bearer ${token}`, ...(body ? { "Content-Type": "application/json" } : {}) },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!response.ok) throw new Error(`${method} ${path}: ${response.status} ${await response.text()}`);
    return response.json();
  };
}

// ------------------------------------------------------------- example data

const solid = (color) => ({ type: "solid", stops: [{ color, position: 0 }], angle: 0, random: false });
const gradient = (colors, angle = 180) => ({
  type: "gradient",
  stops: colors.map((color, i) => ({ color, position: Number((i / (colors.length - 1)).toFixed(3)) })),
  angle,
  random: false,
});

async function seed(call, names) {
  const state = await call("GET", "/api/state");
  const defaults = Object.fromEntries(state.catalog.map((entry) => [entry.type, entry.default_config]));
  const effect = (type, changes = {}) => ({ ...structuredClone(defaults[type]), id: undefined, ...changes });
  const keys = (codes) => state.keys.filter((k) => codes.includes(k.keyCode)).map((k) => [k.column, k.row]);

  const first = state.presets[0];
  await call("POST", "/api/presets", { ...first, name: names.aurora, effects: [effect("wave")] });
  const neon = await call("POST", "/api/presets", {
    name: names.neon,
    effects: [
      effect("explosion", {
        color: {
          ...solid("#ffffff"),
          type: "two_solid",
          stops: [
            { color: "#ff2bd6", position: 0 },
            { color: "#25e7ff", position: 1 },
          ],
        },
      }),
      effect("breathing", { color: solid("#8a2bff"), speed: 3000 }),
    ],
    macros: [
      {
        id: "build-and-run",
        name: names.macro,
        play_mode: "once",
        events: [
          { kind: "key", key: 224, down: true, delay_ms: 20 },
          { kind: "key", key: 5, down: true, delay_ms: 30 },
          { kind: "key", key: 5, down: false, delay_ms: 20 },
          { kind: "key", key: 224, down: false, delay_ms: 400 },
          { kind: "key", key: 62, down: true, delay_ms: 30 },
          { kind: "key", key: 62, down: false, delay_ms: 0 },
        ],
      },
    ],
    assignments: {
      57: { type: "keyboard", key: 224 },
      66: { type: "macro", macro_id: "build-and-run" },
      67: { type: "open", open_kind: "website", target: "https://github.com/DanielFreitasDev/ngenuity-for-linux" },
      69: { type: "multimedia", function: "volume_up" },
      68: { type: "multimedia", function: "volume_down" },
    },
  });
  await call("POST", "/api/presets", {
    name: names.fps,
    effects: [
      effect("solid", { color: solid("#ff1f3d"), keys: keys([26, 4, 22, 7, 41, 44, 225]) }),
      effect("solid", { color: solid("#202a44") }),
    ],
    game_mode: true,
    disable_alt_tab: true,
    game_links: ["cs2", "eldenring.exe"],
  });
  await call("POST", "/api/presets", {
    name: names.sunset,
    effects: [effect("cycle", { color: gradient(["#ff5f6d", "#ffc371", "#ff9a00", "#ff2d55"]) })],
  });
  const blocks = await call("POST", "/api/presets", { name: names.blocks, effects: [effect("blocks")] });
  await call("POST", "/api/mode/pc", { preset_id: first.id });
  return { first: first.id, neon: neon.id, blocks: blocks.id };
}

// ------------------------------------------------------------------ capture

async function settled(page) {
  await page.waitForFunction(() =>
    document
      .getAnimations()
      .every((a) => a.playState !== "running" || a.effect?.getComputedTiming().iterations === Infinity),
  );
  await page.waitForTimeout(400);
}

async function shoot(page, file) {
  await settled(page);
  const png = join(OUT, `${file}.png`);
  await page.screenshot({ path: png });
  // WebP keeps the README light; the PNG stays only where a PNG is required (software centers).
  execFileSync("magick", [png, "-quality", "90", "-define", "webp:method=6", join(OUT, `${file}.webp`)]);
  if (!["lights-dark", "keys-dark"].includes(file)) rmSync(png);
}

// The same Lights tab on a fresh install, without the HyperX assets: for the README's comparison.
async function captureFreshInstall(browser) {
  const home = mkdtempSync(join(tmpdir(), "ngl-shots-"));
  const server = startServer(home, "en_US.UTF-8", { assets: null });
  try {
    await waitForServer();
    const token = readFileSync(join(home, "config", "ngenuity-for-linux", "session-token"), "utf8").trim();
    await seed(api(token), { ...ENGLISH_NAMES, macro: "Build" });
    const { context, page } = await signedInPage(browser, token);
    await page.addInitScript(() => localStorage.setItem("hx-prefs", JSON.stringify({ lookInviteDismissed: true })));
    await open(page, "device/lights");
    await shoot(page, "lights-dark-fresh");
    await context.close();
  } finally {
    await stopServer(server);
    rmSync(home, { recursive: true, force: true });
  }
}

async function signedInPage(browser, token, { theme = "dark", device = null } = {}) {
  const context = await browser.newContext({
    ...(device ? devices[device] : { viewport: DESKTOP, deviceScaleFactor: 2 }),
    colorScheme: theme,
  });
  await context.addInitScript(
    ([pref, session]) => {
      localStorage.setItem("hx-theme", pref);
      localStorage.setItem("ngl-session", session);
    },
    [theme, token],
  );
  const page = await context.newPage();
  return { context, page };
}

async function open(page, route) {
  await page.goto(`${BASE}/#/${route}`);
  await page.locator("body.ready").waitFor({ state: "attached" });
}

async function captureLanguage(browser, lang, suffix, labels, names) {
  const home = mkdtempSync(join(tmpdir(), "ngl-shots-"));
  const server = startServer(home, lang);
  try {
    await waitForServer();
    const token = readFileSync(join(home, "config", "ngenuity-for-linux", "session-token"), "utf8").trim();
    const ids = await seed(api(token), names);

    const { context, page } = await signedInPage(browser, token);
    await open(page, "home");
    await shoot(page, `home-dark${suffix}`);
    await open(page, "device/lights");
    await shoot(page, `lights-dark${suffix}`);

    // Effect editor with the library open.
    await page
      .locator("#device-panel")
      .getByRole("button", { name: labels.optionsFor(names.neon) })
      .click();
    await page.getByRole("menuitem", { name: labels.edit }).click();
    await page.getByRole("button", { name: labels.addEffect }).first().click();
    await shoot(page, `editor-dark${suffix}`);

    await api(token)("POST", "/api/mode/pc", { preset_id: ids.neon });
    await open(page, "device/keys");
    await page.locator('#device-panel [data-code], .kb-stage [data-code="57"]').first().waitFor();
    await page.locator('.kb-stage [data-code="57"]').click();
    await shoot(page, `keys-dark${suffix}`);
    await page.getByRole("tab", { name: labels.macro }).click();
    await shoot(page, `macros-dark${suffix}`);
    await open(page, "device/settings");
    await shoot(page, `memory-dark${suffix}`);

    await open(page, "home");
    await page.locator(".sb-bottom").getByRole("button", { name: labels.settings, exact: true }).click();
    await page
      .getByRole("dialog")
      .getByRole("button", { name: new RegExp(`^${labels.language}:`) })
      .click();
    await shoot(page, `settings-dark${suffix}`);
    await context.close();

    const light = await signedInPage(browser, token, { theme: "light" });
    await api(token)("POST", "/api/mode/pc", { preset_id: ids.first });
    await open(light.page, "device/lights");
    await shoot(light.page, `lights-light${suffix}`);
    await light.context.close();

    const phone = await signedInPage(browser, token, { device: "Pixel 7" });
    await open(phone.page, "home");
    await shoot(phone.page, `phone-home${suffix}`);
    await open(phone.page, "device/lights");
    await shoot(phone.page, `phone-lights${suffix}`);
    await phone.context.close();

    if (!suffix) {
      await recordAnimation(browser, token);
      await recordFallingBlocks(browser, token, ids.blocks);
    }
  } finally {
    await stopServer(server);
    rmSync(home, { recursive: true, force: true });
  }
}

// A few seconds of the live preview (the wave), as an animated WebP.
async function recordAnimation(browser, token) {
  const dir = mkdtempSync(join(tmpdir(), "ngl-video-"));
  const context = await browser.newContext({
    viewport: { width: 1280, height: 720 },
    colorScheme: "dark",
    recordVideo: { dir, size: { width: 1280, height: 720 } },
  });
  await context.addInitScript((session) => localStorage.setItem("ngl-session", session), token);
  const page = await context.newPage();
  await open(page, "device/lights");
  await settled(page);
  await page.waitForTimeout(6500);
  await context.close();
  const video = join(
    dir,
    readdirSync(dir).find((name) => name.endsWith(".webm")),
  );
  execFileSync("ffmpeg", [
    "-y",
    "-loglevel",
    "error",
    "-ss",
    "2",
    "-t",
    "4",
    "-i",
    video,
    "-vf",
    "fps=15,scale=960:-1:flags=lanczos",
    "-c:v",
    "libwebp_anim",
    "-loop",
    "0",
    "-quality",
    "80",
    "-compression_level",
    "6",
    join(OUT, "live-preview.webp"),
  ]);
  rmSync(dir, { recursive: true, force: true });
}

// When a round of Falling Blocks ends in the video (s): its last step lights no key, so the photo of
// the keyboard has the least color there. ffmpeg's signalstats measures the saturation of each frame.
function roundEnd(video, crop, from, to) {
  const log = execFileSync(
    "ffmpeg",
    ["-hide_banner", "-i", video, "-vf", `crop=${crop},signalstats,metadata=print:file=-`, "-f", "null", "-"],
    { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] },
  );
  let time = null;
  let best = [Infinity, null];
  for (const line of log.split("\n")) {
    const at = line.match(/pts_time:([\d.]+)/);
    if (at) time = Number(at[1]);
    const sat = line.match(/lavfi\.signalstats\.SATAVG=([\d.]+)/);
    if (sat && time >= from && time <= to && Number(sat[1]) < best[0]) best = [Number(sat[1]), time];
  }
  if (best[1] === null) throw new Error("no end of a Falling Blocks round in the video");
  return best[1];
}

// One round of Falling Blocks (9.6 s), cropped to the keyboard, as an animated WebP that loops
// seamlessly: from the empty last step of one round to that of the next.
async function recordFallingBlocks(browser, token, presetId) {
  await api(token)("POST", "/api/mode/pc", { preset_id: presetId });
  const dir = mkdtempSync(join(tmpdir(), "ngl-video-"));
  const context = await browser.newContext({
    viewport: { width: 1280, height: 720 },
    colorScheme: "dark",
    recordVideo: { dir, size: { width: 1280, height: 720 } },
  });
  await context.addInitScript((session) => localStorage.setItem("ngl-session", session), token);
  const page = await context.newPage();
  await open(page, "device/lights");
  await settled(page);
  const box = await page.locator(".kb-frame").first().boundingBox();
  await page.waitForTimeout(22000);
  await context.close();
  const video = join(
    dir,
    readdirSync(dir).find((name) => name.endsWith(".webm")),
  );
  const crop = [box.width, box.height, box.x, box.y].map((v) => Math.round(v / 2) * 2).join(":");
  // Between the ends of two rounds, as the video measures them (its clock drifts a little).
  const first = roundEnd(video, crop, 2, 12);
  const second = roundEnd(video, crop, first + 8, first + 11);
  execFileSync("ffmpeg", [
    "-y",
    "-loglevel",
    "error",
    "-ss",
    (first + 0.05).toFixed(2),
    "-t",
    (second - first).toFixed(2),
    "-i",
    video,
    "-vf",
    `crop=${crop},fps=10,scale=960:-1:flags=lanczos`,
    "-c:v",
    "libwebp_anim",
    "-loop",
    "0",
    "-quality",
    "75",
    "-compression_level",
    "6",
    join(OUT, "falling-blocks.webp"),
  ]);
  rmSync(dir, { recursive: true, force: true });
}

// `node scripts/screenshots.mjs falling-blocks` records only that animation.
async function captureFallingBlocksOnly(browser) {
  const home = mkdtempSync(join(tmpdir(), "ngl-shots-"));
  const server = startServer(home, "en_US.UTF-8");
  try {
    await waitForServer();
    const token = readFileSync(join(home, "config", "ngenuity-for-linux", "session-token"), "utf8").trim();
    const ids = await seed(api(token), ENGLISH_NAMES);
    await recordFallingBlocks(browser, token, ids.blocks);
  } finally {
    await stopServer(server);
    rmSync(home, { recursive: true, force: true });
  }
}

if (!ASSETS) console.warn("NGL_ASSETS is not set: the images will show the look of a fresh install.");
const ENGLISH_NAMES = {
  aurora: "Aurora",
  neon: "Neon Pulse",
  fps: "FPS",
  sunset: "Sunset",
  macro: "Build and run",
  blocks: "Falling Blocks",
};
const browser = await chromium.launch();
try {
  if (process.argv[2] === "falling-blocks") {
    await captureFallingBlocksOnly(browser);
    process.exit(0);
  }
  await captureFreshInstall(browser);
  await captureLanguage(
    browser,
    "en_US.UTF-8",
    "",
    {
      optionsFor: (name) => `Options for ${name}`,
      edit: "Edit",
      addEffect: "Add effect",
      macro: "Macro",
      settings: "Settings",
      language: "Language",
    },
    ENGLISH_NAMES,
  );
  await captureLanguage(
    browser,
    "pt_BR.UTF-8",
    "-pt-BR",
    {
      optionsFor: (name) => `Opções de ${name}`,
      edit: "Editar",
      addEffect: "Adicionar efeito",
      macro: "Macro",
      settings: "Configurações",
      language: "Idioma",
    },
    { aurora: "Aurora", neon: "Neon", fps: "FPS", sunset: "Pôr do sol", macro: "Compilar e rodar", blocks: "Blocos" },
  );
} finally {
  await browser.close();
}
console.log(`images written to ${OUT}`);
