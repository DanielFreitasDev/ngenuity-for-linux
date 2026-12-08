import { test, expect, open, sidebar } from "./fixtures.js";

const PAGES = [
  { route: "home", title: "Home · NGENUITY for Linux" },
  { route: "device/lights", title: "Lights · NGENUITY for Linux" },
  { route: "device/keys", title: "Keys · NGENUITY for Linux" },
  { route: "device/settings", title: "Settings · NGENUITY for Linux" },
  { route: "capture", title: "Video capture · NGENUITY for Linux" },
];

for (const { route, title } of PAGES) {
  test(`${route} opens without errors and fits the screen`, async ({ page }) => {
    await open(page, route);
    await expect(page).toHaveTitle(title);
    // No accidental horizontal scrolling at this viewport.
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow).toBeLessThanOrEqual(1);
  });
}

test("the sidebar reaches every page", async ({ page }) => {
  await open(page, "home");
  for (const [name, title] of [
    ["Lights", "Lights"],
    ["Keys", "Keys"],
    ["Video capture", "Video capture"],
    ["Home", "Home"],
  ]) {
    const nav = await sidebar(page);
    const scope = name === "Home" ? nav.locator(".sb-bottom") : nav;
    await scope.getByRole("button", { name, exact: true }).first().click();
    await expect(page).toHaveTitle(`${title} · NGENUITY for Linux`);
  }
});

test("the device tabs work with the keyboard", async ({ page, isMobile }) => {
  test.skip(isMobile, "arrow keys are a desktop interaction");
  await open(page, "device/lights");
  await page.getByRole("tab", { name: "Lights", exact: true }).focus();
  await page.keyboard.press("ArrowRight");
  await expect(page).toHaveTitle("Keys · NGENUITY for Linux");
  await expect(page.getByRole("tab", { name: "Keys", exact: true })).toBeFocused();
});

test("the interface works at 320 px", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 });
  for (const route of ["home", "device/lights", "device/keys", "capture"]) {
    await open(page, route);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow, route).toBeLessThanOrEqual(1);
  }
});
