---
name: The mobile sidebar was under its own scrim
description: The scrim appended to body sat above .shell's stacking context, covering the drawer and eating taps
type: project
category: bug
date: 2026-12-08
---

On phones the sidebar opens as a drawer over a dark scrim. `.shell` creates a stacking context
(`position: relative; z-index: 2`), so the drawer's z-index 40 only counted inside it, and the scrim
(z-index 39, appended to `body`) covered the whole shell, drawer included.

**Problem/Context:** the drawer looked dimmed and every tap on it closed the menu.
**Why it matters:** navigation was impossible on small screens, and it did not show on a desktop.
**How to apply:** overlays that must stay under a component go in the same stacking context: the scrim
is now appended to `.shell`. Check `document.elementFromPoint` when a click "does nothing".
**Evidence:** `e2e/navigation.spec.js` on the Pixel 7 and iPhone 14 profiles; before the fix
`elementFromPoint` on the drawer's buttons returned `.sb-scrim`.
