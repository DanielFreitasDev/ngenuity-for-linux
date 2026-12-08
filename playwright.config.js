// Browser tests of the web interface. The program runs in demo mode (no keyboard needed),
// with throwaway configuration folders, once with an English and once with a Portuguese
// desktop session to check that "System" follows the session's language.
import { defineConfig, devices } from "@playwright/test";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const server = (port, lang) => {
  const home = process.env[`E2E_HOME_${port}`] ?? mkdtempSync(join(tmpdir(), "ngl-e2e-"));
  process.env[`E2E_HOME_${port}`] = home; // shared with the tests (they read the session token there)
  return {
    command: `python3 -m ngenuity_for_linux --demo --no-browser --port ${port}`,
    url: `http://127.0.0.1:${port}/healthz`,
    reuseExistingServer: false,
    timeout: 30_000,
    env: {
      PYTHONPATH: "src",
      XDG_CONFIG_HOME: join(home, "config"),
      XDG_DATA_HOME: join(home, "data"),
      LANG: lang,
      LANGUAGE: "",
      LC_ALL: "",
      LC_MESSAGES: "",
    },
  };
};

export default defineConfig({
  testDir: "e2e",
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: "http://127.0.0.1:18790",
    trace: "retain-on-failure",
  },
  webServer: [server(18790, "en_US.UTF-8"), server(18791, "pt_BR.UTF-8")],
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
    {
      name: "firefox",
      use: { ...devices["Desktop Firefox"] },
      // Playwright's Firefox crashes (content process SIGSEGV) in about 5% of the axe scans of these
      // pages, locally and in CI; the home page ran crash-free for minutes without them. A crash says nothing
      // about the page, and a real failure fails every attempt; retried tests show up as flaky.
      retries: process.env.CI ? 2 : 0,
    },
    { name: "webkit", use: { ...devices["Desktop Safari"] } },
    { name: "mobile-chrome", use: { ...devices["Pixel 7"] } },
    { name: "mobile-safari", use: { ...devices["iPhone 14"] } },
  ],
});
