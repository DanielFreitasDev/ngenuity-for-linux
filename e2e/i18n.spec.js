import { test, expect, open, openSettings, setLanguage, signIn, PT_PORT } from "./fixtures.js";

test.afterEach(async ({ request }) => {
  await setLanguage(request, "system");
});

test("the language can be changed in Settings", async ({ page }) => {
  await open(page, "home");
  await openSettings(page);
  const dialog = page.getByRole("dialog", { name: "Settings" });
  await dialog.getByRole("button", { name: /^Language:/ }).click();
  await page.getByRole("option", { name: "Português (Brasil)" }).click();
  // The open window and the page are redrawn in the new language.
  await expect(page.getByRole("dialog", { name: "Configurações" })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("lang", "pt-BR");
  await page
    .getByRole("dialog")
    .getByRole("button", { name: /^Idioma:/ })
    .click();
  await page.getByRole("option", { name: "Español" }).click();
  await expect(page.getByRole("dialog", { name: "Configuración" })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("lang", "es");
  await page.keyboard.press("Escape");
  await expect(page).toHaveTitle("Página de inicio · NGENUITY for Linux");
});

test("each language names the space key in its own words", async ({ page, request }) => {
  for (const [language, word] of [
    ["en", "Space"],
    ["pt-BR", "Espaço"],
    ["es", "Espacio"],
  ]) {
    await setLanguage(request, language);
    await open(page, "device/keys");
    await expect(page.locator(`[aria-label="${word}"]`).first()).toBeAttached();
  }
});

test("“System” follows the language of the desktop session", async ({ browser }) => {
  const context = await browser.newContext();
  await signIn(context, PT_PORT);
  const page = await context.newPage();
  await page.goto(`http://127.0.0.1:${PT_PORT}/#/home`);
  await expect(page.locator("body.ready")).toBeAttached();
  await expect(page.locator("html")).toHaveAttribute("lang", "pt-BR");
  await expect(page).toHaveTitle("Página inicial · NGENUITY for Linux");
  await context.close();
});
