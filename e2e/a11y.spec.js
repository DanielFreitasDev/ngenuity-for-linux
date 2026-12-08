import AxeBuilder from "@axe-core/playwright";
import { test, expect, open, openSettings, settled } from "./fixtures.js";

const WCAG = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];

async function scan(page) {
  const results = await new AxeBuilder({ page }).withTags(WCAG).analyze();
  return results.violations
    .filter((v) => ["serious", "critical"].includes(v.impact))
    .map((v) => {
      const nodes = v.nodes.slice(0, 3).map((n) => {
        const data = n.any[0]?.data;
        const colors = data?.fgColor ? ` ${data.fgColor} on ${data.bgColor} = ${data.contrastRatio}` : "";
        return `${n.target.join(" ")}${colors}`;
      });
      return `${v.id}: ${v.help} (${nodes.join(", ")})`;
    });
}

for (const route of ["home", "device/lights", "device/keys", "device/settings", "capture"]) {
  test(`${route} has no serious accessibility problems`, async ({ page }) => {
    await open(page, route);
    expect(await scan(page)).toEqual([]);
  });
}

test("the Settings window has no serious accessibility problems", async ({ page }) => {
  await open(page, "home");
  await openSettings(page);
  await expect(page.getByRole("dialog", { name: "Settings" })).toBeVisible();
  await settled(page);
  expect(await scan(page)).toEqual([]);
});

test("a primary button keeps legible text under the pointer", async ({ page }) => {
  await open(page, "home");
  await openSettings(page);
  const settings = page.getByRole("dialog", { name: "Settings" });
  await settings.getByRole("button", { name: /^Download the original look/ }).hover();
  await settled(page);
  expect(await scan(page)).toEqual([]);
});
