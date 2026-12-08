// Shared test setup: a signed-in page (session cookie, as the sign-in link would give) that
// fails the test on any console error, uncaught exception or missing translation.
import { test as base, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import { join } from "node:path";

export const EN_PORT = 18790; // desktop session in English
export const PT_PORT = 18791; // desktop session in Brazilian Portuguese

export function sessionToken(port) {
  const home = process.env[`E2E_HOME_${port}`];
  return readFileSync(join(home, "config", "ngenuity-for-linux", "session-token"), "utf8").trim();
}

// A signed-in browser keeps the session token in the page's localStorage (per origin).
export async function signIn(context, port = EN_PORT) {
  await context.addInitScript(
    ([origin, token]) => {
      if (location.origin === origin) localStorage.setItem("ngl-session", token);
    },
    [`http://127.0.0.1:${port}`, sessionToken(port)],
  );
}

export const authorization = (port = EN_PORT) => ({ Authorization: `Bearer ${sessionToken(port)}` });

export async function setLanguage(request, language, port = EN_PORT) {
  const response = await request.post(`http://127.0.0.1:${port}/api/options`, {
    data: { language },
    headers: authorization(port),
  });
  expect(response.ok()).toBeTruthy();
}

export const test = base.extend({
  page: async ({ page, context }, use) => {
    await signIn(context);
    const problems = [];
    page.on("console", (message) => {
      if (message.type() === "error" || message.text().includes("Missing translation")) problems.push(message.text());
    });
    page.on("pageerror", (error) => problems.push(error.message));
    await use(page);
    expect(problems, "console errors or missing translations").toEqual([]);
  },
});

export { expect };

// Waits for the entrance animations (pages and panels fade in) to end; looping ones are ignored.
export async function settled(page) {
  await page.waitForFunction(() =>
    document
      .getAnimations()
      .every((a) => a.playState !== "running" || a.effect?.getComputedTiming().iterations === Infinity),
  );
}

// Opens the app at a route and waits until it has drawn itself.
export async function open(page, route = "home") {
  await page.goto(`/#/${route}`);
  await expect(page.locator("body.ready")).toBeAttached();
  await settled(page);
}

// The sidebar is a drawer on small screens: open it when needed.
export async function sidebar(page) {
  const menu = page.getByRole("button", { name: /open menu|abrir menu|abrir menú/i }).first();
  if (await menu.isVisible()) await menu.click();
  return page.locator("#sidebar");
}

// The program's Settings window (the gear at the bottom of the sidebar).
export async function openSettings(page) {
  const nav = await sidebar(page);
  await nav
    .locator(".sb-bottom")
    .getByRole("button", { name: /^(Settings|Configurações|Configuración)$/ })
    .click();
}
