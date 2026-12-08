---
name: axe measures colors while elements fade in
description: Accessibility scans right after a page renders report false contrast failures; wait for entrance animations
type: project
category: gotcha
date: 2026-12-08
---

Pages and panels fade in. Scanned during the fade, axe blends the half-transparent text with the
background and reports contrast failures that a user never sees.

**Problem/Context:** the e2e accessibility scan failed at random on the keyboard legends.
**Why it matters:** flaky failures hide the real ones; the first reaction was to change colors that
were already fine.
**How to apply:** `e2e/fixtures.js` `settled()` waits until every finite animation has finished before
scanning (looping animations are ignored). The keyboard legends also really are made legible: their
color is mixed toward white or black until it reaches 4.6:1 against the keycap tinted by its glow.
**Evidence:** axe reported fg/bg from an earlier animation frame while the element's computed color
had already changed; after `settled()`, the scan passed in every browser across repeated runs.
