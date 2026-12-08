import { test, expect, open, sidebar } from "./fixtures.js";

test("create, rename, duplicate and delete a preset in the Presets window", async ({ page }) => {
  const name = `E2E ${Date.now()}`;
  await open(page, "home");
  const nav = await sidebar(page);
  await nav.getByTitle(/Presets: wallpaper/).click();
  const win = page.getByRole("dialog", { name: "Presets" });
  await expect(win).toBeVisible();

  await win.getByRole("button", { name: "New preset" }).click();
  const nameBox = win.getByRole("textbox", { name: "Preset name" });
  await expect(nameBox).toHaveValue(/^Preset \d+$/);
  await nameBox.fill(name);
  await nameBox.press("Tab");
  await expect(win.getByRole("button", { name, exact: true })).toBeVisible();

  await win.getByRole("button", { name: `Options for ${name}` }).click();
  await page.getByRole("menuitem", { name: "Duplicate" }).click();
  await expect(win.getByRole("button", { name: `${name} (copy)`, exact: true })).toBeVisible();

  for (const target of [`${name} (copy)`, name]) {
    await win.getByRole("button", { name: `Options for ${target}` }).click();
    await page.getByRole("menuitem", { name: "Delete" }).click();
    await page.getByRole("dialog", { name: "Delete preset" }).getByRole("button", { name: "Delete" }).click();
    await expect(win.getByRole("button", { name: target, exact: true })).toHaveCount(0);
  }
});

test("a new preset from the Lights tab opens the editor", async ({ page }) => {
  await open(page, "device/lights");
  await page.getByRole("button", { name: "New preset" }).click();
  const dialog = page.getByRole("dialog", { name: "New preset" });
  const name = `E2E editor ${Date.now()}`;
  await dialog.getByRole("textbox").fill(name);
  await dialog.getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("heading", { name: "Effect library" })).toBeVisible();
});

test("Falling Blocks can be added from the effect library", async ({ page }) => {
  await open(page, "device/lights");
  await page.getByRole("button", { name: "New preset" }).click();
  const dialog = page.getByRole("dialog", { name: "New preset" });
  await dialog.getByRole("textbox").fill(`E2E blocks ${Date.now()}`);
  await dialog.getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("heading", { name: "Effect library" })).toBeVisible();
  await page.locator(".item-grid").getByText("Falling Blocks", { exact: true }).click();
  await page.getByRole("button", { name: "Add effect" }).last().click();
  const layers = page.getByRole("list", { name: "Effect layers (the first one is on top)" });
  await expect(layers.getByText("Falling Blocks", { exact: true })).toBeVisible();
});
