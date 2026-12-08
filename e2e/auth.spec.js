import { test as base, expect } from "@playwright/test";
import { sessionToken, EN_PORT } from "./fixtures.js";

// These tests use a browser without the session cookie.
const test = base;

test("a window that is not signed in cannot use the program", async ({ page }) => {
  await page.goto("/#/home");
  await expect(page.getByRole("heading", { name: "This window is not signed in" })).toBeVisible();
});

test("the one-time sign-in link opens a signed-in window", async ({ page, request }) => {
  const minted = await request.post(`http://127.0.0.1:${EN_PORT}/api/sign-in-codes`, {
    data: {},
    headers: { Cookie: `ngl_session=${sessionToken(EN_PORT)}` },
  });
  const { code } = await minted.json();
  await page.goto(`/?code=${code}`);
  await expect(page).toHaveURL(/127\.0\.0\.1:18790\/(#\/home)?$/);
  await expect(page.locator("body.ready")).toBeAttached();
  await expect(page).toHaveTitle("Home · NGENUITY for Linux");
  // The link works only once.
  const again = await page.context().browser().newContext();
  const other = await again.newPage();
  await other.goto(`http://127.0.0.1:${EN_PORT}/?code=${code}`);
  await expect(other.getByRole("heading", { name: "This window is not signed in" })).toBeVisible();
  await again.close();
});
