---
name: The original look is downloaded, never committed
description: HyperX fonts, icons, wallpapers and photos stay out of git; the app downloads the official installers on request
type: project
category: decision
date: 2026-12-08
---

The repository never contains HyperX files. The original look (Alloy Origins photo, RBNo3.1 and
Inter fonts, NGENUITY icons, wallpapers) is imported from the official installers, which the program
downloads from files.hyperx.com when the user asks (home page invitation, Settings, or
`import-assets --download`).

**Problem/Context:** the owner wanted the published app to look exactly like NGENUITY, as it did with
the imported assets. Committing them was considered and rejected.
**Why it matters:** the files belong to HP and to a type foundry; a DMCA notice disables the whole
GitHub repository, and the files would stay in the git history.
**How to apply:** keep `assets.OFFICIAL_INSTALLERS` pinned (URL, size, SHA-256); when HyperX publishes
new installers, verify them and update the pins. README screenshots may show the original look, captured
with `NGL_ASSETS`, and say that it is downloaded on request.
**Evidence:** decision taken with the owner on 2026-12-08 while preparing the first release; the
official files' SHA-256 match the installers used during development.
