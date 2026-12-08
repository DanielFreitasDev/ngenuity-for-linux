import { test, expect, open, openSettings } from "./fixtures.js";
import { prefsKey } from "./prefs.js";

test.afterEach(async ({ page }) => {
  await page.evaluate((key) => localStorage.removeItem(key), prefsKey);
});

test("a fresh install invites to download the original look", async ({ page }) => {
  await open(page, "home");
  const invite = page.getByRole("region", { name: "Get the original NGENUITY look" });
  await expect(invite).toBeVisible();
  await invite.getByRole("button", { name: "Get it" }).click();
  const settings = page.getByRole("dialog", { name: "Settings" });
  await expect(settings.getByRole("button", { name: /^Download the original look \(\d+ MB\)$/ })).toBeVisible();
  await page.keyboard.press("Escape");
  await invite.getByRole("button", { name: "Not now" }).click();
  await expect(page.getByRole("region", { name: "Get the original NGENUITY look" })).toHaveCount(0);
});

test("Settings offers the download while the look is not installed", async ({ page }) => {
  await open(page, "home");
  await openSettings(page);
  await expect(page.getByRole("dialog", { name: "Settings" }).getByText(/official NGENUITY installers/)).toBeVisible();
});
