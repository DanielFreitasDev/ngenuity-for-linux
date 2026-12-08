---
name: Python 3.11 stays the minimum; older distributions use uv
description: The .deb needs Python 3.11, so Ubuntu 22.04 and Mint 21 install through uv, which brings its own Python
type: project
category: decision
date: 2026-12-08
---

The program requires Python 3.11 or newer. Distributions with an older system Python (Ubuntu 22.04,
Linux Mint 21, Pop!_OS 22.04 ship 3.10) cannot install the .deb, which depends on `python3 (>= 3.11)`;
the README sends them to `uv tool install --python 3.12 <wheel URL>`, which downloads its own Python.

**Problem/Context:** while checking the README before the first release, the .deb turned out not to
install on 22.04-based systems, still common among desktop users.
**Why it matters:** lowering the minimum to 3.10 would mean supporting a Python that reached its end of
life in October 2026 and testing it in CI; uv solves it without touching the code.
**How to apply:** keep `requires-python`, the package dependencies and the CI matrix in step. If the
minimum rises again, update the distribution list in both READMEs and on the project page, and keep the
`uv` check of `packaging/test_packages.sh` on the oldest distribution that matters.
**Evidence:** `packaging/test_packages.sh uv` installs the source archive with uv on `ubuntu:22.04` and
the demo server answers (2026-12-08); uv and pipx also install the wheel from a URL.
