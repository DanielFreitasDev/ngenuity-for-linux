import { test as base, expect } from "@playwright/test";
import { authorization, EN_PORT } from "./fixtures.js";

// These tests use a browser that has no session yet.
const test = base;

async function mintCode(request) {
  const minted = await request.post(`http://127.0.0.1:${EN_PORT}/api/sign-in-codes`, {
    data: {},
    headers: authorization(),
  });
  return (await minted.json()).code;
}

test("a window that is not signed in cannot use the program", async ({ page }) => {
  await page.goto("/#/home");
  await expect(page.getByRole("heading", { name: "This window is not signed in" })).toBeVisible();
});

test("the one-time sign-in link opens a signed-in window", async ({ page, request }) => {
  const code = await mintCode(request);
  await page.goto(`/?code=${code}`);
  await expect(page.locator("body.ready")).toBeAttached();
  await expect(page).toHaveTitle("Home · NGENUITY for Linux");
  // The code leaves the address bar, and the browser keeps no cookie at all.
  await expect(page).not.toHaveURL(/code=/);
  expect(await page.context().cookies()).toEqual([]);
  // The link works only once.
  const again = await page.context().browser().newContext();
  const other = await again.newPage();
  await other.goto(`http://127.0.0.1:${EN_PORT}/?code=${code}`);
  await expect(other.getByRole("heading", { name: "This window is not signed in" })).toBeVisible();
  await again.close();
});

test("an imported preset must confirm the programs its keys open", async ({ page, request }) => {
  const code = await mintCode(request);
  await page.goto(`/?code=${code}`);
  await expect(page.locator("body.ready")).toBeAttached();
  const preset = {
    name: `Shared ${Date.now()}`,
    effects: [],
    assignments: { 4: { type: "open", open_kind: "command", target: "touch /tmp/should-not-run" } },
  };
  await page.locator("#file-import").setInputFiles({
    name: "shared.json",
    mimeType: "application/json",
    buffer: Buffer.from(JSON.stringify(preset)),
  });
  const dialog = page.getByRole("dialog", { name: "This preset opens programs" });
  await expect(dialog).toContainText("touch /tmp/should-not-run");
  await expect(dialog.getByRole("button", { name: "Remove them" })).toBeFocused();
  await dialog.getByRole("button", { name: "Remove them" }).click();
  await expect(dialog).toBeHidden();
  const response = await request.get(`http://127.0.0.1:${EN_PORT}/api/state`, { headers: authorization() });
  const imported = (await response.json()).presets.find((p) => p.name === preset.name);
  expect(imported.assignments).toEqual({});
  await request.delete(`http://127.0.0.1:${EN_PORT}/api/presets/${imported.id}`, { headers: authorization() });
});
