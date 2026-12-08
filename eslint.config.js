import js from "@eslint/js";
import globals from "globals";

export default [
  {
    ignores: ["node_modules/", "dist/", "build/", ".venv/", "playwright-report/", "test-results/"],
  },
  js.configs.recommended,
  {
    files: ["src/ngenuity_for_linux/web/**/*.js"],
    languageOptions: {
      ecmaVersion: 2024,
      sourceType: "module",
      globals: { ...globals.browser },
    },
  },
  {
    files: ["src/ngenuity_for_linux/web/theme-boot.js"],
    languageOptions: { sourceType: "script" },
  },
  {
    files: ["e2e/**/*.js", "scripts/**/*.{js,mjs}", "site/**/*.js", "*.config.js"],
    languageOptions: {
      ecmaVersion: 2024,
      sourceType: "module",
      globals: { ...globals.node, ...globals.browser },
    },
  },
];
