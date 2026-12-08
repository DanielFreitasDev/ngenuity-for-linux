---
name: Playwright's Firefox crashes during axe scans
description: About 5% of the axe scans in Firefox end in "Page crashed" (content process SIGSEGV); Firefox gets two CI retries
type: project
category: gotcha
date: 2026-12-08
---

In Playwright's Firefox, about one axe scan in twenty ends with "frame.evaluate: Page crashed": the
browser log shows the content process "exited on signal 11". It hits any page of the app, during
the scan or the animation wait before it, locally and in GitHub Actions.

**Problem/Context:** `@playwright/test` 1.65.2; seen locally and in the CI of v1.0.1, where one
test crashed on both of its attempts.
**Why it matters:** a red CI from a browser crash hides real failures and blocks releases; web
content cannot cause a segmentation fault, so the page is not at fault.
**How to apply:** the Firefox project retries twice in CI (`playwright.config.js`). Do not "fix" it
by scanning with reduced motion or by awaiting `getAnimations()` once: both were tried. If a
Playwright update makes the crash go away, drop the extra retry.
**Evidence:** 4 crashes in 96 runs and 6 in 128 with the scans; 15 in 128 with reduced motion;
0 in 18 page sessions of 20 s without scans, idle or with a trivial `evaluate` every 50 ms
(2026-12-08).
