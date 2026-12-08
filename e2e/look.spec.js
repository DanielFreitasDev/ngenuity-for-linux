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

test("download progress leaves the rest of the Settings window alone", async ({ page }) => {
  await open(page, "home");
  await openSettings(page);
  const settings = page.getByRole("dialog", { name: "Settings" });
  const theme = settings.getByRole("button", { name: /^Theme:/ });
  await theme.click();
  await expect(page.getByRole("listbox")).toBeVisible();
  // Progress arrives four times a second during a download.
  await theme.evaluate((button) => {
    button.dataset.marker = "before";
    for (let i = 0; i < 4; i++) document.dispatchEvent(new Event("ngl-assets-changed"));
  });
  await expect(page.getByRole("listbox")).toBeVisible();
  await expect(theme).toHaveAttribute("data-marker", "before");
  await page.keyboard.press("Escape");
});
